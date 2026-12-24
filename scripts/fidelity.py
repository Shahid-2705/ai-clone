"""Paired local evaluations with independent ratings. No network beyond local Ollama."""

import argparse
import json
import os
import re
import secrets
import statistics
import tempfile
from html import escape
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError


class Case(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    prompt: str = Field(min_length=8, max_length=1400)
    reference: str = Field(min_length=2, max_length=2000)
    choice: Literal["A", "B"] | None = None


class Dataset(BaseModel):
    model_config = ConfigDict(extra="forbid")
    consent: Literal[True]
    origin: Literal["synthetic", "consented"]
    profile: dict[str, str] = Field(min_length=1, max_length=12)
    cases: list[Case] = Field(min_length=3, max_length=40)


def question(case):
    # Only these bytes from a held-out case are sent to either model.
    suffix = (
        " Start with exactly A or B for your choice, then give your reply."
        if case.choice
        else ""
    )
    return case.prompt + suffix


def choices(answer):
    match = re.match(r"[\s*]*(A|B)(?=[.,:*)\s-]|$)", answer, re.I)
    return match[1].upper() if match else None


def simulate(dataset):
    from fastapi.testclient import TestClient

    from app.db import engine
    from app.main import app

    try:
        with TestClient(app, base_url="http://127.0.0.1/api/v1/") as a:

            def post(path, body):
                result = a.post(path, json=body)
                if not result.is_success:
                    raise RuntimeError(
                        f"Evaluation request failed, HTTP {result.status_code}"
                    )
                return result.json()

            post(
                "auth/register", dict(name="evaluation", password=secrets.token_hex(24))
            )
            org = a.get("organizations").json()[0]["id"]
            twins = {}
            for marker, profile in [
                ("baseline", {}),
                ("personalized", dataset.profile),
            ]:
                clone = post(
                    f"organizations/{org}/clones",
                    dict(
                        name="Participant",
                        profile=profile,
                        consent=True,
                        config={"temperature": 0, "output": 192},
                    ),
                )
                path = "clones/" + clone["id"] + "/"
                role = next(
                    r["id"]
                    for r in a.get(path + "list/roles").json()
                    if r["name"] == "Personal"
                )
                twins[marker] = (path, role)
            pairs = []
            for i, case in enumerate(dataset.cases, 1):
                answers = {}
                order = list(twins)
                secrets.SystemRandom().shuffle(order)
                for marker in order:
                    path, role = twins[marker]
                    tid = post(
                        path + "conversations", dict(role=role, title="Held-out case")
                    )["id"]
                    response = a.post(
                        path + "conversations/" + tid + "/stream",
                        json=dict(text=question(case)),
                    )
                    packets = [
                        json.loads(line[6:])
                        for line in response.text.splitlines()
                        if line.startswith("data: ")
                    ]
                    if not packets or not packets[-1].get("done"):
                        raise RuntimeError(
                            "Generation incomplete. Check the local model and resource guards."
                        )
                    answers[marker] = "".join(p.get("token", "") for p in packets)
                pairs.append(answers)
                print("Completed pair", i, flush=True)
            return pairs
    finally:
        engine.dispose()


def report(dataset, pairs, dest):
    if len(pairs) != len(dataset.cases):
        raise ValueError("Missing comparisons")
    dest.mkdir(parents=True, exist_ok=False)
    key = []
    sections = []
    stats = {}
    for name in ["baseline", "personalized"]:
        matches = [
            choices(ans[name]) == case.choice
            for case, ans in zip(dataset.cases, pairs)
            if case.choice
        ]
        differences = [
            abs(len(case.reference.split()) - len(ans[name].split()))
            for case, ans in zip(dataset.cases, pairs)
        ]
        stats[name] = dict(
            decisions=len(matches),
            agreements=sum(matches),
            median_absolute_word_count_difference=statistics.median(differences),
        )
    for n, (case, ans) in enumerate(zip(dataset.cases, pairs), 1):
        left = secrets.choice(["baseline", "personalized"])
        right = "baseline" if left == "personalized" else "personalized"
        key.append(left)
        sections.append(
            f"<article><h2>Case {n}</h2><p>{escape(case.prompt)}</p><h3>Reference</h3><p>{escape(case.reference)}</p><div><section><h3>Left</h3><p>{escape(ans[left])}</p></section><section><h3>Right</h3><p>{escape(ans[right])}</p></section></div>"
        )
        for facet in ("Voice", "Priorities", "Judgment"):
            sections.append(
                f'<label>{facet} <select name="{n}-{facet}" required><option value="">Choose</option><option>Left</option><option>Right</option><option>Tie</option><option>Neither</option></select></label>'
            )
        sections.append("</article>")
    batch = secrets.token_hex(12)
    page = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; form-action 'none'; base-uri 'none'"><title>Forma · Blind review</title><style>body{margin:auto;max-width:960px;font:16px/1.6 system-ui;background:#101827;color:#edf5ff;padding:5vw}article,section{background:#172439;border:1px solid #32455a;border-radius:14px;padding:20px;margin-bottom:20px}div{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px}h3{color:#78e6cf}p{white-space:pre-wrap;overflow-wrap:anywhere}label{display:inline-block;margin:8px}select,button{padding:10px;border-radius:8px}</style>
    <h1>Which simulation fits the reference?</h1><p>Judge phrasing and tone under Voice, the goals and trade-offs under Priorities, and the choice and reasoning under Judgment. Mark Tie for equally good matches or Neither if both miss. The order changes independently for every pair. Your selections stay local.</p><form>"""
    page += f'<input type="hidden" name="batch" value="{batch}">' + "".join(sections)
    page += """<button>Save ratings</button></form><script>document.querySelector("form").onsubmit=e=>{e.preventDefault();const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(Object.fromEntries(new FormData(e.target)))],{type:'application/json'}));a.download='ratings.json';a.click()}</script></html>"""
    (dest / "review.html").write_text(page, encoding="utf8")
    (dest / "private-key.json").write_text(json.dumps(dict(batch=batch, left=key)))
    summary = dict(origin=dataset.origin, pairs=len(pairs), metrics=stats)
    (dest / "summary.json").write_text(json.dumps(summary, indent=2))
    return summary


def grade(dest, ratings):
    key = json.loads((dest / "private-key.json").read_text())
    if ratings.get("batch") != key["batch"]:
        raise ValueError("Wrong evaluation batch")
    totals = {}
    for facet in ("Voice", "Priorities", "Judgment"):
        count = {"baseline": 0, "personalized": 0, "Tie": 0, "Neither": 0}
        for n, left in enumerate(key["left"], 1):
            right = "baseline" if left == "personalized" else "personalized"
            choice = ratings.get(f"{n}-{facet}")
            if choice not in ("Left", "Right", "Tie", "Neither"):
                raise ValueError("Incomplete ratings")
            count[{"Left": left, "Right": right}.get(choice, choice)] += 1
        totals[facet] = count
    return totals


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument(
        "--score", type=Path, help="Batch directory for a completed ratings file"
    )
    args = parser.parse_args()
    if args.score:
        print(
            json.dumps(
                grade(
                    args.score, json.loads(args.input.read_text(encoding="utf-8-sig"))
                ),
                indent=2,
            )
        )
        return
    try:
        dataset = Dataset.model_validate_json(
            args.input.read_text(encoding="utf-8-sig")
        )
    except ValidationError:
        raise SystemExit(
            "Invalid dataset or missing consent. See docs/fidelity.md."
        ) from None
    if any(
        c.reference in c.prompt
        or any(c.reference in v for v in dataset.profile.values())
        for c in dataset.cases
    ):
        raise SystemExit("Remove reference answers from prompts and profile.")
    dest = Path(".data") / ("review-" + secrets.token_hex(6))
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["TWIN_DATA"] = tmp
        answers = simulate(dataset)
    print(report(dataset, answers, dest))
    print(dest / "review.html")


if __name__ == "__main__":
    main()
