import os
import time
import uuid
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy import (
    JSON,
    Column,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    create_engine,
    event,
    select,
)
from sqlalchemy.orm import declarative_base, sessionmaker

root = Path(os.getenv("TWIN_DATA", ".data")).resolve()
root.mkdir(exist_ok=True, parents=True)
engine = create_engine(
    "sqlite:///" + (root / "studio.db").as_posix(),
    connect_args={"check_same_thread": False, "timeout": 10},
)


@event.listens_for(engine, "connect")
def configure(conn, _):
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA secure_delete=ON")


Session = sessionmaker(engine, expire_on_commit=False)


def database():
    with Session() as db:
        yield db


def uid():
    return str(uuid.uuid4())


def ref(table):
    return Column(
        String,
        ForeignKey(table + ".id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )


Base = declarative_base()


class Row(Base):
    __abstract__ = True
    id = Column(String, primary_key=True, default=uid)
    created = Column(Float, default=time.time, index=True)

    def view(self):
        return {
            c.name: getattr(self, c.name)
            for c in self.__table__.columns
            if c.name not in ("password", "digest", "vector")
        }


class User(Row):
    __tablename__ = "users"
    name = Column(String, unique=True)
    password = Column(String)


class Token(Row):
    __tablename__ = "sessions"
    user = ref("users")
    digest = Column(String, unique=True)


class Org(Row):
    __tablename__ = "organizations"
    name = Column(String)


class Member(Row):
    __tablename__ = "memberships"
    user = ref("users")
    org = ref("organizations")
    access = Column(String)
    __table_args__ = (UniqueConstraint("org", "user"),)


class Clone(Row):
    __tablename__ = "clones"
    org = ref("organizations")
    owner = ref("users")
    name = Column(String)
    profile = Column(JSON)
    config = Column(JSON, default=dict)


class Item(Row):
    __abstract__ = True
    clone = ref("clones")


class Role(Item):
    __tablename__ = "roles"
    name = Column(String)
    config = Column(JSON)


class History(Item):
    __tablename__ = "versions"
    target = Column(String, index=True)
    user = ref("users")
    data = Column(JSON)


class Conversation(Item):
    __tablename__ = "conversations"
    role = ref("roles")
    user = ref("users")
    title = Column(String)


class Message(Row):
    __tablename__ = "messages"
    conversation = ref("conversations")
    speaker = Column(String)
    text = Column(Text)
    sources = Column(JSON, default=list)


class Document(Item):
    __tablename__ = "documents"
    name = Column(String)
    hash = Column(String)
    version = Column(Integer)
    pages = Column(JSON)
    __table_args__ = (UniqueConstraint("clone", "hash"),)


class Chunk(Row):
    __tablename__ = "chunks"
    document = ref("documents")
    page = Column(Integer)
    text = Column(Text)
    vector = Column(JSON)


class Memory(Item):
    __tablename__ = "memories"
    user = ref("users")
    text = Column(Text)
    kind = Column(String)
    status = Column(String)
    source = Column(String)
    importance = Column(Float)
    confidence = Column(Float)
    accessed = Column(Float)
    expires = Column(Float)
    vector = Column(JSON)
    __table_args__ = (UniqueConstraint("clone", "text"),)


class Decision(Item):
    __tablename__ = "decisions"
    title = Column(String)
    data = Column(JSON)
    outcome = Column(Text, default="")


class Feedback(Item):
    __tablename__ = "feedback"
    user = ref("users")
    message = ref("messages")
    rating = Column(String)
    correction = Column(Text)


class Usage(Item):
    __tablename__ = "usage"
    data = Column(JSON)


class Audit(Row):
    __tablename__ = "audit"
    user = ref("users")
    org = ref("organizations")
    action = Column(String)
    target = Column(String)


def find(db, table, **kw):
    obj = db.scalar(select(table).filter_by(**kw))
    if obj is None:
        raise HTTPException(404, "Record unavailable")
    return obj


def save(db, obj):
    from sqlalchemy.exc import IntegrityError

    db.add(obj)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Duplicate or stale record")
    return obj


def commit(db):
    from sqlalchemy.exc import IntegrityError

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Duplicate or stale record")


def migrate():
    from alembic import command
    from alembic.config import Config

    cfg = Config()
    cfg.set_main_option(
        "script_location", str(Path(__file__).resolve().parents[1] / "migrations")
    )
    command.upgrade(cfg, "head")


if __name__ == "__main__":
    migrate()
