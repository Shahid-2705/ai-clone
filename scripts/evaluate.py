"""Run with python -m scripts.evaluate from the project directory."""

import json
import os
import statistics
import tempfile
from pathlib import Path
from time import perf_counter, time

samples = [
    ("The blue heron pilot ships on August 12.", "When does the heron pilot ship?"),
    (
        "Team expenses require signed receipts above seventy dollars.",
        "Expense receipt threshold",
    ),
    (
        "Our support team responds within four hours.",
        "How quickly will customer service reply?",
    ),
    ("Pine trees need well-drained soil.", "What ground is best for conifers?"),
    ("The photography class meets on Sundays.", "Which day is the camera workshop?"),
    ("Review project risks at the monthly board meeting.", "Governance risk review"),
]


def evaluate():
    with tempfile.TemporaryDirectory() as directory:
        os.environ["TWIN_DATA"] = directory
        from fastapi.testclient import TestClient

        from app.db import engine
        from app.main import app
        from app.retrieval import embed, lexical_index

        with TestClient(app, base_url="http://127.0.0.1/api/v1/") as a:
            a.post(
                "auth/register",
                json={"name": "benchmark", "password": "disposable-benchmark"},
            ).raise_for_status()
            org = a.get("organizations").json()[0]["id"]
            clone = a.post(
                f"organizations/{org}/clones",
                json={"name": "Benchmark", "consent": True},
            ).json()["id"]
            base = f"clones/{clone}/"
            for i, (content, _) in enumerate(samples):
                a.post(
                    base + "documents", files={"file": (f"{i}.txt", content)}
                ).raise_for_status()
            ranks = []
            cold = []
            warm = []
            for i, (_, query) in enumerate(samples):
                embed.cache_clear()
                lexical_index.cache_clear()
                for j in range(4):
                    start = perf_counter()
                    result = a.post(base + "search/documents", json={"query": query})
                    result.raise_for_status()
                    (cold if not j else warm).append((perf_counter() - start) * 1000)
                    if j == 0:
                        ranks.append(
                            next(
                                (
                                    k
                                    for k, x in enumerate(result.json(), 1)
                                    if x["name"] == f"{i}.txt"
                                ),
                                0,
                            )
                        )
            score = sum(x == 1 for x in ranks) / len(samples)
            report = dict(
                created=time(),
                queries=len(samples),
                ranks=ranks,
                recall1=score,
                precision1=score,
                mrr5=sum(1 / x if x else 0 for x in ranks) / len(samples),
                uncached_ms=statistics.median(cold),
                cached_ms=statistics.median(warm),
            )
            Path(".data/evaluation.json").write_text(json.dumps(report))
            print(report)
        engine.dispose()


if __name__ == "__main__":
    evaluate()
