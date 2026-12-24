import hashlib
import secrets
import time
from collections import deque
from threading import BoundedSemaphore, Lock

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from app.db import (
    Audit,
    Clone,
    Member,
    Org,
    Token,
    User,
    commit,
    database,
    find,
    save,
    select,
)

api = APIRouter(prefix="/api/v1")
DB = Depends(database)
hasher = PasswordHasher()
attempts = deque()
attempt_guard = Lock()
hash_slots = BoundedSemaphore(2)
dummy_hash = hasher.hash(secrets.token_hex(32))
COOKIE_PATH = "/api/v1"


def password_check(value, stored=None, *, create=False):
    now = time.monotonic()
    with attempt_guard:
        while attempts and attempts[0] < now - 60:
            attempts.popleft()
        if len(attempts) >= 30:
            raise HTTPException(429, "Try again in one minute")
        attempts.append(now)
    if not hash_slots.acquire(blocking=False):
        raise HTTPException(429, "Authentication busy. Try again shortly.")
    try:
        if create:
            return hasher.hash(value)
        return hasher.verify(stored or dummy_hash, value) and stored is not None
    except VerificationError:
        return False
    finally:
        hash_slots.release()


class Login(BaseModel):
    name: str = Field(pattern=r"^[a-zA-Z0-9_.@+-]{3,80}$")
    password: str = Field(min_length=10, max_length=256)


class Named(BaseModel):
    name: str = Field(min_length=1, max_length=80, pattern=r"\S")


class Invite(Named):
    access: str = Field(pattern="^(viewer|editor)$")


def digest(t):
    return hashlib.sha256(t.encode()).hexdigest()


def current(request: Request, db=DB):
    t = db.scalar(
        select(Token).filter_by(digest=digest(request.cookies.get("twin", "")))
    )
    if not t or time.time() - t.created > 604800:
        raise HTTPException(401, "Sign in required")
    return db.get(User, t.user)


AUTH = Depends(current)


def authorize(db, u, org, write=False):
    m = find(db, Member, user=u.id, org=org)
    if write and m.access == "viewer":
        raise HTTPException(403, "Editor access required")
    return m


def scope(cid: str, request: Request, u=AUTH, db=DB):
    c = db.scalar(
        select(Clone)
        .join(Member, Clone.org == Member.org)
        .where(Clone.id == cid, Member.user == u.id)
    )
    if not c:
        raise HTTPException(404, "Clone unavailable")
    authorize(
        db,
        u,
        c.org,
        request.method != "GET"
        and not request.url.path.endswith(("/search/documents", "/search/memories")),
    )
    return c


C = Depends(scope)


def log(db, u, org, action, target):
    db.add(Audit(user=u.id, org=org, action=action, target=target))
    commit(db)


def workspace(db, u, name):
    org = save(db, Org(name=name))
    db.add(Member(user=u.id, org=org.id, access="owner"))
    commit(db)
    return org.view()


@api.post("/auth/register")
@api.post("/auth/login")
def sign(body: Login, request: Request, response: Response, db=DB):
    name = body.name.lower()
    u = db.scalar(select(User).filter_by(name=name))
    if request.url.path.endswith("register"):
        if u:
            raise HTTPException(409, "Name taken")
        u = save(
            db, User(name=name, password=password_check(body.password, create=True))
        )
        workspace(db, u, "Personal workspace")
    else:
        if not password_check(body.password, u.password if u else None):
            raise HTTPException(401, "Invalid credentials")
    old = db.scalar(
        select(Token).filter_by(digest=digest(request.cookies.get("twin", "")))
    )
    if old:
        db.delete(old)
    raw = secrets.token_urlsafe(40)
    db.add(Token(user=u.id, digest=digest(raw)))
    commit(db)
    response.delete_cookie("twin", path="/")
    response.set_cookie(
        "twin", raw, path=COOKIE_PATH, httponly=True, samesite="strict", max_age=604800
    )
    return u.view()


@api.get("/auth/me")
def me(u=AUTH):
    return u.view()


@api.get("/auth/sessions")
def sessions(request: Request, u=AUTH, db=DB):
    return [
        dict(t.view(), current=t.digest == digest(request.cookies["twin"]))
        for t in db.scalars(
            select(Token)
            .filter_by(user=u.id)
            .where(Token.created > time.time() - 604800)
        )
    ]


@api.delete("/auth/sessions/{sid}")
def revoke(sid: str, u=AUTH, db=DB):
    db.delete(find(db, Token, id=sid, user=u.id))
    commit(db)


@api.post("/auth/logout")
def logout(request: Request, response: Response, u=AUTH, db=DB):
    db.delete(find(db, Token, user=u.id, digest=digest(request.cookies["twin"])))
    commit(db)
    response.delete_cookie("twin")
    response.delete_cookie("twin", path=COOKIE_PATH)


@api.get("/organizations")
def organizations(u=AUTH, db=DB):
    return [
        dict(o.view(), access=m.access)
        for o, m in db.execute(
            select(Org, Member).join(Member).where(Member.user == u.id)
        )
    ]


@api.post("/organizations")
def create_org(b: Named, u=AUTH, db=DB):
    return workspace(db, u, b.name)


@api.get("/organizations/{org}/members")
def members(org: str, u=AUTH, db=DB):
    authorize(db, u, org)
    return [
        dict(m.view(), name=x.name)
        for m, x in db.execute(select(Member, User).join(User).where(Member.org == org))
    ]


@api.put("/organizations/{org}/members")
def invite(org: str, b: Invite, u=AUTH, db=DB):
    if authorize(db, u, org).access != "owner":
        raise HTTPException(403, "Owner only")
    x = find(db, User, name=b.name.lower())
    if x.id == u.id:
        raise HTTPException(400, "Cannot change owner")
    m = db.scalar(select(Member).filter_by(org=org, user=x.id)) or Member(
        org=org, user=x.id
    )
    m.access = b.access
    db.add(m)
    log(db, u, org, "membership", x.id)


@api.delete("/organizations/{org}/members/{mid}")
def remove(org: str, mid: str, u=AUTH, db=DB):
    if authorize(db, u, org).access != "owner":
        raise HTTPException(403, "Owner only")
    m = find(db, Member, id=mid, org=org)
    if m.user == u.id:
        raise HTTPException(400, "Cannot remove owner")
    db.delete(m)
    log(db, u, org, "revoke", mid)


class Erase(BaseModel):
    password: str = Field(min_length=10, max_length=256)
    confirmation: str


@api.post("/auth/erase")
def erase_account(b: Erase, response: Response, u=AUTH, db=DB):
    from sqlalchemy import delete

    from app.retrieval import embed, lexical_index

    if b.confirmation != u.name:
        raise HTTPException(400, "Enter your username to confirm")
    if not password_check(b.password, u.password):
        raise HTTPException(403, "Invalid password")
    owned = list(db.scalars(select(Member.org).filter_by(user=u.id, access="owner")))
    if db.scalar(select(Member).where(Member.org.in_(owned), Member.user != u.id)):
        raise HTTPException(
            409, "Remove other members from owned workspaces before erasing the account"
        )
    if db.scalar(select(Clone).where(Clone.owner == u.id, Clone.org.not_in(owned))):
        raise HTTPException(
            409, "Resolve your clones in shared workspaces before erasing the account"
        )
    db.execute(delete(Org).where(Org.id.in_(owned)))
    db.delete(u)
    commit(db)
    lexical_index.cache_clear()
    embed.cache_clear()
    response.delete_cookie("twin")
    response.delete_cookie("twin", path=COOKIE_PATH)
    return {"erased": True}
