import re
import time
from typing import Annotated, Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import delete, func, or_, select

from app.access import AUTH, DB, C, Named, api, authorize, log
from app.db import (
    Clone,
    Conversation,
    Decision,
    Document,
    Feedback,
    History,
    Memory,
    Message,
    Role,
    Usage,
    commit,
    find,
    save,
)
from app.models.schemas import Role as Preset
from app.retrieval import embed, lexical_index
from app.services.role_service import ROLE_PROMPTS

base = "/clones/{cid}"
Short = Annotated[str, Field(max_length=300)]


class Settings(BaseModel):
    model: str = Field(default="llama3.1:8b", pattern=r"^[\w./:-]{1,90}$")
    context: int = Field(default=4096, ge=2048, le=4096)
    output: int = Field(default=1024, ge=64, le=1024)
    temperature: float = Field(default=0.3, ge=0, le=1)
    importance: float = Field(default=0.15, ge=0, le=0.4)
    recency: float = Field(default=0.1, ge=0, le=0.4)
    chunk: int = Field(default=850, ge=300, le=1200)
    overlap: int = Field(default=100, ge=0, le=200)


class Persona(Named):
    profile: dict[Short, Short] = Field(default_factory=dict, max_length=18)
    config: Settings = Field(default_factory=Settings)


class Create(Persona):
    consent: Literal[True]


class Policy(BaseModel):
    objective: Short = ""
    responsibilities: Short = ""
    criteria: Short = ""
    risk: Short = ""
    style: Short = ""
    format: Short = ""
    constraints: Short = ""
    knowledge: bool = True
    memory: bool = True
    decisions: bool = True


class RoleBody(Named):
    config: Policy


defaults = {
    "Personal": "Help with daily goals and reflect personal values.",
    "Professional": "Apply domain expertise and prioritize execution.",
    "CEO": ROLE_PROMPTS[Preset.CEO],
    "Founder": "Test market demand and product assumptions.",
    "Investor": ROLE_PROMPTS[Preset.INVESTOR],
    "Board Member": "Evaluate governance and organizational risk.",
    "Advisor": ROLE_PROMPTS[Preset.ADVISOR],
    "Custom": "Follow the configured scope.",
}


def snapshot(db, u, c, obj, evidence=None):
    data = obj.view()
    if isinstance(obj, Clone):
        previous = db.scalar(
            select(History)
            .filter_by(clone=c.id, target=obj.id)
            .order_by(History.created.desc())
        )
        prev = previous.data if previous else {}
        attributes = {}
        for key, value in c.profile.items():
            old = prev.get("provenance", {}).get(key)
            if old and prev["profile"].get(key) == value:
                attributes[key] = old
                continue
            now = time.time()
            attributes[key] = dict(
                created=old["created"] if old else now,
                updated=now,
                author=u.id,
                classification="explicit",
                source="Profile editor",
                confidence=1.0,
            )
            if evidence and key == "Style":
                attributes[key].update(
                    source=evidence.source,
                    evidence=evidence.id,
                    confidence=evidence.confidence,
                    classification="approved correction",
                )
        data["provenance"] = attributes
    db.add(History(clone=c.id, target=obj.id, user=u.id, data=data))


def expire(db):
    expired = select(Memory.id).where(Memory.expires <= time.time())
    db.execute(delete(History).where(History.target.in_(expired)))
    count = db.execute(delete(Memory).where(Memory.expires <= time.time())).rowcount
    if count:
        embed.cache_clear()
        lexical_index.cache_clear()
    commit(db)


@api.get("/organizations/{org}/clones")
def clones(org: str, u=AUTH, db=DB):
    authorize(db, u, org)
    return [
        x.view()
        for x in db.scalars(
            select(Clone).filter_by(org=org).order_by(Clone.created.desc())
        )
    ]


@api.post("/organizations/{org}/clones")
def create(org: str, b: Create, u=AUTH, db=DB):
    authorize(db, u, org, True)
    c = save(db, Clone(org=org, owner=u.id, **b.model_dump(exclude={"consent"})))
    for n, o in defaults.items():
        db.add(
            Role(
                clone=c.id,
                name=n,
                config=Policy(objective=o, decisions=n != "Custom").model_dump(),
            )
        )
    snapshot(db, u, c, c)
    log(db, u, org, "consented creation", c.id)
    return c.view()


@api.get(base)
def get_clone(c=C):
    return c.view()


@api.put(base)
def update(b: Persona, c=C, u=AUTH, db=DB):
    c.name = b.name
    c.profile = b.profile
    c.config = b.config.model_dump()
    snapshot(db, u, c, c)
    log(db, u, c.org, "profile", c.id)
    return c.view()


@api.delete(base)
def erase(c=C, u=AUTH, db=DB):
    embed.cache_clear()
    lexical_index.cache_clear()
    if c.owner != u.id and authorize(db, u, c.org).access != "owner":
        raise HTTPException(403, "Owner required")
    db.delete(c)
    log(db, u, c.org, "delete", c.id)


def visible_revision(revision, user):
    return (
        revision.target == revision.clone
        or revision.data.get("user") == user.id
        or revision.data.get("status") == "approved"
    )


@api.get(base + "/versions/{target}")
def versions(target: str, c=C, db=DB, u=AUTH):
    if target != c.id and not db.scalar(
        records(db, c, u, Memory).where(Memory.id == target)
    ):
        raise HTTPException(404, "Version unavailable")
    return [
        x.view()
        for x in db.scalars(
            select(History)
            .filter_by(clone=c.id, target=target)
            .order_by(History.created.desc())
        )
        if visible_revision(x, u)
    ]


@api.post(base + "/roles")
def add_role(b: RoleBody, c=C, u=AUTH, db=DB):
    r = save(db, Role(clone=c.id, **b.model_dump()))
    log(db, u, c.org, "role", r.id)
    return r.view()


@api.put(base + "/roles/{rid}")
def edit_role(rid: str, b: RoleBody, c=C, u=AUTH, db=DB):
    r = find(db, Role, clone=c.id, id=rid)
    r.name = b.name
    r.config = b.config.model_dump()
    log(db, u, c.org, "role", r.id)
    return r.view()


class Thread(BaseModel):
    role: str
    title: str = Field(min_length=1, max_length=100)


@api.post(base + "/conversations")
def thread(b: Thread, c=C, u=AUTH, db=DB):
    find(db, Role, clone=c.id, id=b.role)
    t = save(db, Conversation(clone=c.id, user=u.id, **b.model_dump()))
    commit(db)
    return t.view()


@api.get(base + "/conversations/{tid}/messages")
def messages(tid: str, c=C, u=AUTH, db=DB, limit: int = 100, offset: int = 0):
    find(db, Conversation, clone=c.id, user=u.id, id=tid)
    return [
        x.view()
        for x in db.scalars(
            select(Message)
            .filter_by(conversation=tid)
            .order_by(Message.created.desc())
            .limit(max(1, min(limit, 300)))
            .offset(max(0, offset))
        )
    ][::-1]


class Note(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    text: str = Field(min_length=1, max_length=1200)
    kind: Literal["semantic", "episodic", "procedural", "working"] = "semantic"
    status: Literal["approved", "proposed", "rejected"] = "approved"
    importance: float = Field(ge=0, le=1, default=0.6)
    confidence: float = Field(ge=0, le=1, default=1)


def claim_key(text):
    text = " ".join(text.casefold().strip(".! ").split())
    field = re.match(r"^(my [\w -]{1,45}?) (?:is|are) (.+)", text)
    if field:
        return field.group(1)
    pref = re.match(
        r"^i (?:prefer|avoid|like|dislike|love|hate|do not like) (.+)", text
    )
    if pref:
        return "preference:" + pref.group(1).rstrip(".!")
    return None


def conflict(a, b):
    key = claim_key(a)
    if not key or key != claim_key(b):
        return False
    if key.startswith("preference:"):

        def negative(s):
            return bool(re.match(r"^i (avoid|dislike|hate|do not like) ", s.casefold()))

        return negative(a) != negative(b)
    return a.casefold() != b.casefold()


def remember(db, c, u, b, source="explicit", mid=None):
    if mid and not db.scalar(records(db, c, u, Memory).where(Memory.id == mid)):
        raise HTTPException(404, "Memory unavailable")
    if mid:
        embed.cache_clear()
        lexical_index.cache_clear()
    m = (
        find(db, Memory, clone=c.id, id=mid)
        if mid
        else Memory(clone=c.id, user=u.id, source=source)
    )
    if db.scalar(
        select(Memory).filter_by(clone=c.id, text=b.text).where(Memory.id != m.id)
    ):
        raise HTTPException(409, "Memory already exists")
    if b.status == "approved" and claim_key(b.text):
        others = db.scalars(
            select(Memory)
            .filter_by(clone=c.id, status="approved")
            .where(Memory.id != m.id)
        )
        if any(
            conflict(b.text, x.text) and (not x.expires or x.expires > time.time())
            for x in others
        ):
            raise HTTPException(
                409, "Conflicting memory. Correct or reject the previous record first."
            )
    for k, v in b.model_dump().items():
        setattr(m, k, v)
    m.expires = time.time() + 86400 if b.kind == "working" else None
    m.vector = embed(b.text)
    save(db, m)
    snapshot(db, u, c, m)
    return m


@api.post(base + "/memories")
def note(b: Note, c=C, u=AUTH, db=DB):
    m = remember(db, c, u, b)
    log(db, u, c.org, "memory", m.id)
    return m.view()


@api.put(base + "/memories/{mid}")
def edit(mid: str, b: Note, c=C, u=AUTH, db=DB):
    m = remember(db, c, u, b, mid=mid)
    log(db, u, c.org, b.status, m.id)
    return m.view()


class StyleChange(BaseModel):
    value: str = Field(min_length=1, max_length=300)


@api.post(base + "/memories/{mid}/style")
def apply_style(mid: str, b: StyleChange, c=C, u=AUTH, db=DB):
    m = find(db, Memory, id=mid, clone=c.id, status="approved")
    if m.expires:
        raise HTTPException(409, "Working memories cannot be applied permanently")
    c.profile = {**c.profile, "Style": b.value}
    snapshot(db, u, c, c, m)
    log(db, u, c.org, "approve style", mid)
    return c.view()


class Consolidation(BaseModel):
    ids: list[str] = Field(min_length=2, max_length=10)
    text: str = Field(min_length=1, max_length=1200)
    confirm: Literal[True]


@api.post(base + "/consolidate")
def consolidate(b: Consolidation, c=C, u=AUTH, db=DB):
    selected = list(
        db.scalars(
            select(Memory).where(
                Memory.clone == c.id,
                Memory.id.in_(b.ids),
                Memory.status == "approved",
                Memory.expires.is_(None),
            )
        )
    )
    if len(selected) != len(b.ids) or len({m.kind for m in selected}) != 1:
        raise HTTPException(
            422, "Choose distinct approved records of one permanent category"
        )
    for old in selected:
        old.status = "rejected"
        snapshot(db, u, c, old)
    db.flush()
    result = remember(
        db,
        c,
        u,
        Note(
            text=b.text,
            kind=selected[0].kind,
            importance=max(x.importance for x in selected),
            confidence=min(x.confidence for x in selected),
        ),
        source="reviewed merge",
    )
    log(db, u, c.org, "consolidate", result.id)
    return result.view()


class Vote(BaseModel):
    message: str
    rating: Literal["positive", "negative", "correction", "preferred", "rejected"]
    correction: str = Field(default="", max_length=1200)


@api.post(base + "/feedback")
def vote(b: Vote, c=C, u=AUTH, db=DB):
    msg = find(db, Message, id=b.message, speaker="assistant")
    find(db, Conversation, id=msg.conversation, user=u.id, clone=c.id)
    db.add(Feedback(user=u.id, clone=c.id, **b.model_dump()))
    if b.correction.strip():
        remember(
            db, c, u, Note(text=b.correction, status="proposed"), source="feedback"
        )
    log(db, u, c.org, "feedback", msg.id)


tables = {
    "roles": Role,
    "conversations": Conversation,
    "memories": Memory,
    "documents": Document,
    "decisions": Decision,
    "feedback": Feedback,
    "usage": Usage,
}


def records(db, c, u, table):
    q = select(table).filter_by(clone=c.id)
    if table in (Conversation, Feedback):
        q = q.filter_by(user=u.id)
    if table == Memory:
        q = q.where(
            or_(Memory.user == u.id, Memory.status == "approved"),
            or_(Memory.expires.is_(None), Memory.expires > time.time()),
        )
    return q.order_by(table.created.desc())


@api.get(base + "/counts")
def counts(c=C, u=AUTH, db=DB):
    return {
        k: db.scalar(
            select(func.count()).select_from(
                records(db, c, u, t)
                .order_by(None)
                .where(Memory.status == "approved")
                .subquery()
                if t == Memory
                else records(db, c, u, t).order_by(None).subquery()
            )
        )
        for k, t in tables.items()
    }


@api.get(base + "/export")
def export(c=C, u=AUTH, db=DB):
    data = {
        k: [x.view() for x in db.scalars(records(db, c, u, t))]
        for k, t in tables.items()
    }
    for t in data["conversations"]:
        t["messages"] = [
            m.view()
            for m in db.scalars(select(Message).filter_by(conversation=t["id"]))
        ]
    return dict(
        data,
        identity=c.view(),
        versions=[
            v.view()
            for v in db.scalars(
                select(History)
                .filter_by(clone=c.id)
                .where(History.target.in_([c.id] + [m["id"] for m in data["memories"]]))
            )
            if visible_revision(v, u)
        ],
    )


@api.get(base + "/list/{category}")
def listing(category: str, c=C, u=AUTH, db=DB, offset: int = 0, limit: int = 100):
    if category not in tables:
        raise HTTPException(404)
    items = [
        x.view()
        for x in db.scalars(
            records(db, c, u, tables[category])
            .offset(max(offset, 0))
            .limit(max(1, min(limit, 500)))
        )
    ]
    if category == "documents":
        for x in items:
            x["pages"] = len(x["pages"])
    return items


@api.delete(base + "/{category}/{key}")
def remove(category: str, key: str, c=C, u=AUTH, db=DB):
    if category not in tables or category == "usage":
        raise HTTPException(404)
    table = tables[category]
    x = db.scalar(records(db, c, u, table).where(table.id == key))
    if not x:
        raise HTTPException(404)
    if table == Role and db.scalar(select(Conversation).filter_by(role=key)):
        raise HTTPException(409, "Delete associated conversations first")
    if table == Role and len(list(db.scalars(records(db, c, u, Role)))) < 2:
        raise HTTPException(409, "Keep at least one role")
    db.execute(delete(History).where(History.clone == c.id, History.target == key))
    db.delete(x)
    embed.cache_clear()
    lexical_index.cache_clear()
    log(db, u, c.org, "delete " + category, key)
