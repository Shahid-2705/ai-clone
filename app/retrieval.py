import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
from fastapi import APIRouter, HTTPException, UploadFile
from rank_bm25 import BM25Plus
from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import aliased

from app.access import AUTH, DB, C, authorize, log
from app.db import Chunk, Clone, Document, Memory, Session, User, find, uid

router = APIRouter(prefix="/api/v1/clones/{cid}")


@lru_cache(maxsize=1)
def encoder():
    import onnxruntime as ort
    from tokenizers import Tokenizer

    folder = Path(__file__).resolve().parents[1] / ".data/bge"
    tok = Tokenizer.from_file(str(folder / "tokenizer.json"))
    tok = tok.compile()
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    return tok, ort.InferenceSession(
        str(folder / "model_quantized.onnx"), opts, providers=["CPUExecutionProvider"]
    )


@lru_cache(maxsize=256)
def embed(text):
    tok, model = encoder()
    enc = tok.encode(text)
    args = {
        "input_ids": enc.ids,
        "attention_mask": enc.attention_mask,
        "token_type_ids": enc.type_ids,
    }
    vec = model.run(
        None,
        {
            x.name: np.array([args[x.name][:512]], dtype=np.int64)
            for x in model.get_inputs()
        },
    )[0][0, 0]
    return (vec / max(np.linalg.norm(vec), 1e-8)).tolist()


def words(s):
    stop = {
        "the",
        "a",
        "to",
        "and",
        "is",
        "of",
        "in",
        "it",
        "my",
        "do",
        "for",
        "what",
        "how",
        "when",
        "does",
        "are",
        "me",
        "i",
    }
    return [w for w in re.findall(r"\w+", s.lower()) if w not in stop] or ["<empty>"]


@lru_cache(maxsize=8)
def lexical_index(clone, kind, content):
    return BM25Plus([words(s) for s in content], delta=0)


def rank(db, c, q, kind, k=5):
    now = time.time()
    memory = kind == "memories"
    other = aliased(Document)
    newest = (
        select(func.max(other.version))
        .where(other.clone == c.id, other.name == Document.name)
        .correlate(Document)
        .scalar_subquery()
    )
    rows = (
        list(
            db.scalars(
                select(Memory).where(
                    Memory.clone == c.id,
                    Memory.status == "approved",
                    or_(Memory.expires.is_(None), Memory.expires > now),
                )
            )
        )
        if memory
        else list(
            db.scalars(
                select(Chunk)
                .join(Document)
                .where(Document.clone == c.id, Document.version == newest)
            )
        )
    )
    if not rows:
        return []
    lexical = lexical_index(c.id, kind, tuple(x.text for x in rows)).get_scores(
        words(q)
    )
    sims = np.array([x.vector for x in rows]) @ embed(q)
    scores = np.zeros(len(rows))
    for vals in (lexical, sims):
        for i, j in enumerate(np.argsort(-vals)):
            if vals[j] > 0:
                scores[j] += 1 / (10 + i)
    for j, x in enumerate(rows):
        if sims[j] < 0.56 and not lexical[j]:
            scores[j] = 0
        if memory:
            scores[j] *= (
                1
                + c.config["importance"] * x.importance
                + c.config["recency"] / (1 + (now - x.created) / 86400)
            )
    out = []
    for j in np.argsort(-scores):
        if scores[j] <= 0 or len(out) >= k:
            break
        x = rows[j]
        if memory:
            out.append(
                dict(
                    id=x.id,
                    name=x.kind + " · " + x.source,
                    text=x.text,
                    confidence=x.confidence,
                )
            )
        else:
            doc = db.get(Document, x.document)
            out.append(
                dict(
                    id=doc.id,
                    name=doc.name,
                    page=x.page,
                    version=doc.version,
                    text=x.text,
                )
            )
    return out


def extract(name, raw):
    ext = Path(name).suffix.lower()
    if ext not in {".docx", ".xlsx", ".pdf", ".txt", ".md", ".csv", ".json", ".jsonl"}:
        raise HTTPException(422, "Unsupported document type")
    if not raw or len(raw) > 8388608:
        raise HTTPException(413, "Choose a nonempty file up to 8 MiB")
    try:
        with tempfile.TemporaryDirectory() as folder:
            proc = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    str(Path(__file__).with_name("parser_worker.py")),
                    ext,
                ],
                input=raw,
                cwd=folder,
                timeout=25,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW,
                check=True,
                env={
                    k: v
                    for k, v in os.environ.items()
                    if k.upper() in ("SYSTEMROOT", "WINDIR", "PATH", "TEMP", "TMP")
                },
            )
            return json.loads(proc.stdout)
    except (ValueError, subprocess.SubprocessError):
        raise HTTPException(
            422, "Unreadable document or parser resource limit exceeded"
        )


def index(db, c, d):
    chunks = []
    size = c.config["chunk"]
    overlap = c.config["overlap"]
    for i, p in enumerate(d.pages, 1):
        start = 0
        while start < len(p):
            end = start + size
            if end < len(p):
                br = max(
                    p.rfind("\n", start + size // 2, end),
                    p.rfind(". ", start + size // 2, end),
                )
                if br > start + overlap:
                    end = br + 1
            text = p[start:end].strip()
            if text:
                chunks.append(
                    Chunk(document=d.id, page=i, text=text, vector=embed(text))
                )
            if end >= len(p):
                break
            start = end - overlap

    db.execute(delete(Chunk).where(Chunk.document == d.id))
    db.add_all(chunks)


pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="index")
jobs = {}
mutex = threading.Lock()


def process(cid, user, name, raw, h, job):
    job["stage"] = "Extracting"
    pages = extract(name, raw)
    with Session() as db:
        c = find(db, Clone, id=cid)
        u = find(db, User, id=user)
        authorize(db, u, c.org, True)
        prev = db.scalar(
            select(func.max(Document.version)).filter_by(clone=cid, name=name)
        )
        doc = Document(
            id=uid(), clone=cid, name=name, pages=pages, hash=h, version=(prev or 0) + 1
        )
        job["stage"] = "Embedding"
        index(db, c, doc)
        # The membership can change while the worker embeds a long document.
        with Session() as check:
            authorize(check, u, c.org, True)
        # Persist document before child rows and publish the whole version atomically.
        db.add(doc)
        db.flush([doc])
        log(db, u, c.org, "index", doc.id)
        return {"id": doc.id}


def run_job(key, cid, user, name, raw, h, job):
    try:
        job.update(process(cid, user, name, raw, h, job), stage="Ready")
    except HTTPException as exc:
        job.update(error=exc.detail, code=exc.status_code, stage="Failed")
    except Exception:
        job.update(error="Indexing failed", code=503, stage="Failed")
    finally:
        job["finished"] = time.time()


@router.post("/documents")
def upload(file: UploadFile, background: bool = False, c=C, u=AUTH, db=DB):
    name = Path(file.filename or "").name[:150]
    raw = file.file.read(8388609)
    if not raw or len(raw) > 8388608:
        raise HTTPException(413, "Choose a nonempty file up to 8 MiB")
    h = hashlib.sha256(raw).hexdigest()
    if db.scalar(select(Document).filter_by(clone=c.id, hash=h)):
        raise HTTPException(409, "Already indexed")
    with mutex:
        for old in [
            x
            for x, j in jobs.items()
            if j.get("finished", time.time()) < time.time() - 600
        ]:
            del jobs[old]
        if sum("finished" not in j for j in jobs.values()) >= 4:
            raise HTTPException(429, "Indexing queue full")
        key = uid()
        job = jobs[key] = {"clone": c.id, "user": u.id, "stage": "Queued"}
        work = pool.submit(run_job, key, c.id, u.id, name, raw, h, job)
    if background:
        return {"job": key}
    work.result()
    if "error" in job:
        raise HTTPException(job["code"], job["error"])
    return {"id": job["id"]}


@router.get("/jobs/{key}")
def progress(key: str, c=C, u=AUTH):
    job = jobs.get(key)
    if not job or job["clone"] != c.id or job["user"] != u.id:
        raise HTTPException(404, "Job unavailable")
    return dict(job)


@router.get("/documents/{did}")
def preview(did: str, c=C, db=DB):
    return find(db, Document, clone=c.id, id=did).view()


@router.post("/documents/{did}/index")
def reindex(did: str, c=C, u=AUTH, db=DB):
    index(db, c, find(db, Document, clone=c.id, id=did))
    log(db, u, c.org, "reindex", did)


@router.post("/search/{kind}")
def search(kind: str, body: dict[str, str], c=C, db=DB):
    if (
        kind not in ("memories", "documents")
        or not 0 < len(body.get("query", "")) <= 1000
    ):
        raise HTTPException(422, "Invalid search")
    return rank(db, c, body["query"], kind)
