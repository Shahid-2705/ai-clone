"""Bounded loopback Ollama soak. Does not modify GPU settings or read application data."""

import argparse
import json
import os
import statistics
import subprocess
import time
from pathlib import Path

import httpx
import psutil

from app.thermal import MAX_WAIT, REST_SECONDS, STOP_C, cooling

HOST = "http://127.0.0.1:" + str(int(os.getenv("TWIN_OLLAMA_PORT", "11434")))
MODEL = "llama3.1:8b"


def sample():
    query = (
        "temperature.gpu,utilization.gpu,memory.used,memory.total,power.draw,clocks.sm"
    )
    output = subprocess.check_output(
        ["nvidia-smi", "--query-gpu=" + query, "--format=csv,noheader,nounits"],
        creationflags=subprocess.CREATE_NO_WINDOW,
        timeout=5,
        text=True,
    )
    temp, gpu, used, total, watts, clock = map(float, output.splitlines()[0].split(","))
    ram = psutil.virtual_memory()
    battery = psutil.sensors_battery()
    return dict(
        temp=temp,
        gpu=gpu,
        vram=used,
        free_vram=total - used,
        watts=watts,
        clock=clock,
        ram=round((ram.total - ram.available) / 1048576),
        available=round(ram.available / 1048576),
        cpu=psutil.cpu_percent(),
        ac=battery is None or battery.power_plugged,
    )


def stop_reason(s):
    if not s["ac"]:
        return "AC disconnected"
    if s["temp"] >= STOP_C:
        return "temperature guard"
    if s["available"] < 900:
        return "RAM reserve"
    if s["free_vram"] < 420:
        return "VRAM reserve"


def run(seconds):
    directory = Path(".data") / ("soak-" + time.strftime("%Y%m%d-%H%M%S"))
    directory.mkdir(parents=True)
    print(directory, flush=True)
    start = time.monotonic()

    def elapsed():
        return round(time.monotonic() - start, 3)

    calls = []
    cooldown = 0
    samples = []
    status = "interrupted"

    def measure():
        s = sample()
        s["elapsed"] = elapsed()
        samples.append(s)
        with (directory / "samples.jsonl").open("a") as f:
            print(json.dumps(s), file=f)
        reason = stop_reason(s)
        if reason:
            raise RuntimeError(reason)

    try:
        measure()
        with httpx.Client(base_url=HOST, trust_env=False, timeout=30) as client:
            models = client.get("/api/tags").raise_for_status().json()["models"]
            if not any(m["name"] == MODEL and not m.get("remote_host") for m in models):
                raise RuntimeError("Missing local model")
            while elapsed() < seconds:
                start_pause = elapsed()
                paused = bool(calls)
                while cooling(samples[-1]["temp"], paused) or (
                    calls and elapsed() - start_pause < REST_SECONDS
                ):
                    paused = True
                    if elapsed() - start_pause > MAX_WAIT:
                        raise RuntimeError("cooldown timeout")
                    if elapsed() >= seconds:
                        break
                    time.sleep(2)
                    measure()
                cooldown += elapsed() - start_pause
                if elapsed() >= seconds:
                    break
                if (directory / "STOP").exists():
                    raise RuntimeError("manual stop")
                i = len(calls)
                prompt = (
                    f"Batch {i}. "
                    + (
                        "Record the open question, owner, deadline and dependency for each stage of the review. "
                        * (140 if i % 2 else 10)
                    )
                    + "Write a detailed 600 word practical guide to planning a community garden. Use numbered steps."
                )
                body = dict(
                    model=MODEL,
                    messages=[dict(role="user", content=prompt)],
                    stream=True,
                    think=False,
                    keep_alive="3m",
                    options=dict(
                        num_ctx=4096, num_predict=192, temperature=0.2, seed=42
                    ),
                )
                t = elapsed()
                first = None
                with client.stream("POST", "/api/chat", json=body) as res:
                    res.raise_for_status()
                    for line in res.iter_lines():
                        if elapsed() - samples[-1]["elapsed"] > 1.6:
                            measure()
                        if elapsed() - t > 75:
                            raise RuntimeError("slow generation")
                        if not line:
                            continue
                        part = json.loads(line)
                        if "error" in part:
                            raise RuntimeError("provider failure")
                        if first is None and part.get("message", {}).get("content"):
                            first = elapsed() - t
                        if part.get("done"):
                            break
                    else:
                        raise RuntimeError("stream ended early")
                if not first or not part.get("eval_count"):
                    raise RuntimeError("empty reply")
                row = dict(
                    elapsed=elapsed(),
                    seconds=elapsed() - t,
                    first=first,
                    input=part["prompt_eval_count"],
                    output=part["eval_count"],
                    tps=part["eval_count"] * 1e9 / part["eval_duration"],
                )
                calls.append(row)
                with (directory / "calls.jsonl").open("a") as f:
                    print(json.dumps(row), file=f)
                if len(calls) % 5 == 0:
                    print(row, flush=True)
                if not any(
                    m["name"] == MODEL and m.get("size_vram", 0) > 0
                    for m in client.get("/api/ps").json()["models"]
                ):
                    raise RuntimeError("GPU offload unavailable")
                measure()
        status = "completed"
    except (
        RuntimeError,
        ValueError,
        KeyError,
        OSError,
        subprocess.SubprocessError,
        httpx.HTTPError,
    ) as exc:
        status = str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__
    finally:
        summary = dict(
            status=status,
            elapsed=elapsed(),
            target=seconds,
            model=MODEL,
            calls=len(calls),
            samples=len(samples),
            tokens=sum(c["output"] for c in calls),
        )
        summary["cooldown"] = round(cooldown, 2)
        if samples:
            summary["peaks"] = {
                k: max(s[k] for s in samples)
                for k in ("temp", "gpu", "vram", "watts", "ram", "cpu")
            }
            summary["min_available"] = min(s["available"] for s in samples)
        if calls:
            speeds = [x["tps"] for x in calls]
            n = max(1, len(speeds) // 4)
            summary.update(
                median_tps=statistics.median(speeds),
                early=statistics.median(speeds[:n]),
                late=statistics.median(speeds[-n:]),
                median_first=statistics.median(x["first"] for x in calls),
            )
        (directory / "summary.json").write_text(json.dumps(summary, indent=2))
        print(summary, flush=True)
    if status != "completed":
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seconds", type=int, default=600)
    args = parser.parse_args()
    if not 1 <= args.seconds <= 1800:
        parser.error("Choose 1 to 1800 seconds")
    run(args.seconds)
