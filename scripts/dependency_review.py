"""Match installed public package versions to published PyPI advisories."""

import json
import re
from concurrent.futures import ThreadPoolExecutor
from importlib.metadata import distributions
from pathlib import Path
from urllib.request import urlopen


def check(item):
    package, version = item
    if not re.fullmatch(r"[a-zA-Z0-9_.-]+", package + version):
        return {"error": "unsupported package name"}
    try:
        with urlopen(
            f"https://pypi.org/pypi/{package}/{version}/json", timeout=15
        ) as response:
            record = json.load(response)
        return {
            "version": version,
            "advisories": [
                {"id": x["id"], "fixed": x.get("fixed_in", [])}
                for x in record["vulnerabilities"]
                if not x.get("withdrawn")
            ],
        }
    except (OSError, ValueError, KeyError) as exc:
        return {"version": version, "error": type(exc).__name__}


if __name__ == "__main__":
    packages = sorted({(pkg.name, pkg.version) for pkg in distributions()})
    with ThreadPoolExecutor(5) as workers:
        report = dict(zip([x[0] for x in packages], workers.map(check, packages)))
    Path(".data").mkdir(exist_ok=True)
    Path(".data/pypi-review.json").write_text(json.dumps(report, indent=2))
    issues = {k: v for k, v in report.items() if v.get("advisories") or v.get("error")}
    print(len(packages), "packages,", len(issues), "require review")
    for k, v in issues.items():
        print(k, v)
    if issues:
        raise SystemExit(1)
