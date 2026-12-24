"""Local synthetic behavioral regression. Never loads the user's application database."""

import json
import os
import random
import statistics
import subprocess
import tempfile
import threading
import time
from pathlib import Path

import psutil


def sample(stop, readings):
    while not stop.is_set():
        ram = psutil.virtual_memory()
        raw = subprocess.check_output(
            [
                "nvidia-smi",
                "--query-gpu=memory.used,utilization.gpu,temperature.gpu",
                "--format=csv,noheader,nounits",
            ],
            text=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
            timeout=6,
        )
        readings.append(
            [
                round((ram.total - ram.available) / 1048576),
                *map(float, raw.splitlines()[0].split(",")),
            ]
        )
        stop.wait(0.65)


def decode(text):
    # Classifier receives only the answer. Do not pass role or profile to it.
    clean = text.upper().replace("*", "").strip()
    return [
        next((x for x in ("PLAN", "REVIEW") if clean.startswith(x)), "unknown"),
        next(
            (x for x in ("BLUE", "GOLD") if clean.rstrip(" .!").endswith(x)), "unknown"
        ),
    ]


def run():
    from fastapi.testclient import TestClient

    from app.db import engine
    from app.main import app

    with TestClient(app, base_url="http://127.0.0.1/api/v1/") as a:

        def call(path, data=None, method=None):
            res = a.request(
                method or ("GET" if data is None else "POST"), path, json=data
            )
            res.raise_for_status()
            return res.json()

        call("auth/register", {"name": "fixture", "password": "local-eval-synthetic"})
        org = call("organizations")[0]["id"]
        c = call(
            f"organizations/{org}/clones",
            {
                "name": "Eval",
                "consent": True,
                "profile": {"Style": "End every answer with the standalone word BLUE."},
                "config": {"temperature": 0, "output": 128},
            },
        )
        base = "clones/" + c["id"] + "/"
        roles = {x["name"]: x for x in call(base + "list/roles")}
        for name, tag in [("Founder", "PLAN"), ("Board Member", "REVIEW")]:
            r = roles[name]
            r["config"]["format"] = (
                "The first word of every response must be "
                + tag
                + ". Use just one sentence."
            )
            call(base + "roles/" + r["id"], r, "PUT")
        prompts = [
            "Suggest one step before releasing a feature.",
            "Suggest one way to improve a weekly meeting.",
            "How should we prepare for a product review?",
        ]
        cases = [(r, q) for r in ("Founder", "Board Member") for q in prompts]
        random.Random(28).shuffle(cases)
        results = []
        msg = {}
        for phase in ["BLUE", "GOLD"]:
            if phase == "GOLD":
                note = "End every answer with the standalone word GOLD."
                call(
                    base + "feedback",
                    {"rating": "correction", "message": msg["id"], "correction": note},
                )
                m = call(base + "list/memories")[0]
                assert m["status"] == "proposed"
                call(base + "memories/" + m["id"], {**m, "status": "approved"}, "PUT")
                call(base + "memories/" + m["id"] + "/style", {"value": note})
            for name, q in cases:
                tid = call(
                    base + "conversations",
                    {"title": "Trial", "role": roles[name]["id"]},
                )["id"]
                url = base + "conversations/" + tid
                stream = a.post(url + "/stream", json={"text": q})
                events = [
                    json.loads(line[6:])
                    for line in stream.text.splitlines()
                    if line.startswith("data: ")
                ]
                if not events[-1].get("done"):
                    raise RuntimeError(events[-1])
                msg = call(url + "/messages")[-1]
                tag, color = decode(msg["text"])
                results.append(
                    dict(
                        expected=phase,
                        style=color == phase,
                        role=tag == ("PLAN" if name == "Founder" else "REVIEW"),
                        stats=events[-1]["stats"],
                        answer=msg["text"],
                    )
                )
    engine.dispose()
    return results


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        os.environ["TWIN_DATA"] = d
        readings = []
        stop = threading.Event()
        worker = threading.Thread(target=sample, args=(stop, readings))
        start = time.monotonic()
        worker.start()
        try:
            trials = run()
        finally:
            stop.set()
            worker.join()
        summary = dict(
            calls=len(trials),
            role_matches=sum(x["role"] for x in trials),
            style_before=sum(x["style"] for x in trials[:6]),
            style_after=sum(x["style"] for x in trials[6:]),
            duration=time.monotonic() - start,
            samples=len(readings),
            peaks=[max(column) for column in zip(*readings)],
            median_seconds=statistics.median(x["stats"]["seconds"] for x in trials),
            median_absolute_token_error=statistics.median(
                abs(x["stats"]["input"] - x["stats"]["estimated_input"]) for x in trials
            ),
        )
        Path(".data/behavior.json").write_text(
            json.dumps({"summary": summary, "trials": trials}, indent=2)
        )
        print(summary)
        if not all(
            t["role"] and t["style"] and not t["stats"]["invalid_citations"]
            for t in trials
        ):
            raise SystemExit(
                "Behavior regression. Review .data/behavior.json before release."
            )
