"""Isolated Windows child. Reads only stdin and returns bounded UTF-8 JSON."""

import json
import sys
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import win32api
import win32job


def restrict():
    job = win32job.CreateJobObject(None, "")
    info = win32job.QueryInformationJobObject(
        job, win32job.JobObjectExtendedLimitInformation
    )
    info["BasicLimitInformation"]["LimitFlags"] = (
        win32job.JOB_OBJECT_LIMIT_PROCESS_MEMORY
        | win32job.JOB_OBJECT_LIMIT_ACTIVE_PROCESS
    )
    info["BasicLimitInformation"]["ActiveProcessLimit"] = 1
    info["ProcessMemoryLimit"] = 512 * 1024 * 1024
    win32job.SetInformationJobObject(
        job, win32job.JobObjectExtendedLimitInformation, info
    )
    win32job.AssignProcessToJobObject(job, win32api.GetCurrentProcess())
    return job


def extract(name, raw):
    if not raw or len(raw) > 8 * 1024**2:
        raise ValueError
    ext = Path(name).suffix.lower()
    try:
        if ext in (".xlsx", ".docx"):
            with ZipFile(BytesIO(raw)) as z:
                if (
                    len(z.infolist()) > 1500
                    or sum(i.file_size for i in z.infolist()) > 24000000
                ):
                    raise ValueError
        if ext == ".pdf":
            from pypdf import PdfReader

            pdf = PdfReader(BytesIO(raw))
            if len(pdf.pages) > 150:
                raise ValueError
            pages = [p.extract_text() for p in pdf.pages]
        elif ext == ".docx":
            import docx

            doc = docx.Document(BytesIO(raw))
            pages = [
                "\n".join(
                    [p.text for p in doc.paragraphs]
                    + [
                        " | ".join(c.text for c in r.cells)
                        for t in doc.tables
                        for r in t.rows
                    ]
                )
            ]
        elif ext == ".xlsx":
            from openpyxl import load_workbook

            book = load_workbook(
                BytesIO(raw), read_only=True, data_only=True, keep_links=False
            )
            pages = []
            for sheet in book:
                if (sheet.max_row or 0) * (sheet.max_column or 0) > 150000:
                    raise ValueError
                pages.append(
                    sheet.title
                    + "\n"
                    + "\n".join(
                        " | ".join(str(x) for x in row if x is not None)
                        for row in sheet.values
                    )
                )
        elif ext in (".txt", ".md", ".csv", ".json", ".jsonl"):
            s = raw.decode("utf-8-sig")
            if "\0" in s:
                raise ValueError
            if ext == ".json":
                json.loads(s)
            pages = [s]
        else:
            raise ValueError
        if not 0 < sum(len(x.strip()) for x in pages) <= 250000:
            raise ValueError
        return pages
    except Exception:
        raise ValueError from None


if __name__ == "__main__":
    limit = restrict()
    raw = sys.stdin.buffer.read(8388609)
    pages = extract("input" + sys.argv[1], raw)
    sys.stdout.buffer.write(json.dumps(pages).encode())
