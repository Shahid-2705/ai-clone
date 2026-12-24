from fastapi import HTTPException
from pydantic import BaseModel, Field, FiniteFloat

from app.access import AUTH, DB, C, api, log
from app.db import Decision, Role, find, save
from app.retrieval import rank
from app.studio import Short, base


class Option(BaseModel):
    name: Short
    scores: list[FiniteFloat] = Field(max_length=10)
    risks: Short = ""
    cost: FiniteFloat = 0
    benefit: FiniteFloat = 0
    risk: int = Field(ge=0, le=10, default=5)
    hours: FiniteFloat = Field(ge=0, le=1e9, default=0)


class Matrix(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    role: str
    constraints: Short = ""
    max_cost: FiniteFloat | None = Field(ge=0, le=1e15, default=None)
    max_hours: FiniteFloat | None = Field(ge=0, le=1e9, default=None)
    max_risk: int = Field(ge=0, le=10, default=10)
    criteria: list[Short] = Field(min_length=1, max_length=10)
    weights: list[FiniteFloat] = Field(max_length=10)
    options: list[Option] = Field(min_length=2, max_length=10)


def evaluate(b):
    w = b.weights
    if len(w) != len(b.criteria) or not all(0 <= x <= 100 for x in w) or not sum(w):
        raise HTTPException(422, "Check criterion weights")
    if any(not x.strip() for x in b.criteria) or len(
        {o.name.strip().casefold() for o in b.options}
    ) != len(b.options):
        raise HTTPException(
            422, "Give each criterion a name and each alternative a unique name"
        )
    result = []
    for a in b.options:
        if (
            not a.name.strip()
            or len(a.scores) != len(w)
            or not all(0 <= x <= 10 for x in a.scores)
            or max(abs(a.cost), abs(a.benefit)) > 1e15
        ):
            raise HTTPException(
                422, "Name each alternative and score each criterion from 0 to 10"
            )
        violations = []
        if b.max_cost is not None and a.cost > b.max_cost:
            violations.append("over budget")
        if b.max_hours is not None and a.hours > b.max_hours:
            violations.append("too many hours")
        if a.risk > b.max_risk:
            violations.append("above risk limit")
        total = sum(i * j for i, j in zip(w, a.scores))
        sensitivity = [
            round((total + 10 * value) / (sum(w) + 10), 3) for value in a.scores
        ]
        result.append(
            dict(
                name=a.name,
                violations=violations,
                risk=a.risk,
                sensitivity=sensitivity,
                score=round(sum(i * j for i, j in zip(w, a.scores)) / sum(w), 3),
                net=a.benefit - a.cost,
            )
        )
    return sorted(result, key=lambda x: (bool(x["violations"]), -x["score"]))


@api.post(base + "/decisions")
def simulate(b: Matrix, c=C, u=AUTH, db=DB):
    role = find(db, Role, id=b.role, clone=c.id)
    if not role.config["decisions"]:
        raise HTTPException(403, "Decisions disabled for this role")
    results = evaluate(b)
    sources = []
    for k, flag in [("memories", "memory"), ("documents", "knowledge")]:
        if role.config[flag]:
            sources += rank(db, c, b.title, k, 2)
    d = save(
        db,
        Decision(
            clone=c.id,
            title=b.title,
            data=dict(
                b.model_dump(),
                results=results,
                sources=[{k: v for k, v in x.items() if k != "text"} for x in sources],
            ),
        ),
    )
    log(db, u, c.org, "simulate", d.id)
    return d.view()


class Outcome(BaseModel):
    outcome: Short


@api.put(base + "/decisions/{did}")
def record(did: str, b: Outcome, c=C, u=AUTH, db=DB):
    d = find(db, Decision, id=did, clone=c.id)
    d.outcome = b.outcome
    log(db, u, c.org, "outcome", did)
