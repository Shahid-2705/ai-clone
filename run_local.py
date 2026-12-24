"""Run a single local API instance with SQLite WAL."""

import os
from pathlib import Path

import uvicorn


if __name__ == "__main__":
    os.chdir(Path(__file__).resolve().parent)
    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=int(os.getenv("TWIN_API_PORT", "8000")),
        access_log=False,
    )
