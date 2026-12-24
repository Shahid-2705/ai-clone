# Evaluation and performance

Measurements were taken on the Windows laptop described in STATE.md. All content was synthetic. These tests cover functional correctness of specific workflows. There is no general reasoning, personality fidelity or safety score.

## Retrieval

Run `.\.venv\Scripts\python.exe -m scripts.evaluate` with the app installed. It creates a disposable database, indexes six short English documents and queries once per document with a single expected relevant answer. Rank is the position of that document among up to five returned results. A missing result scores zero reciprocal rank.

All six ranks were 1. Precision@1, recall@1 and mean reciprocal rank at 5 were each 1.00. Each case clears the embedding and BM25 caches once after model initialization. Median through the in-process HTTP test client was 29.25 ms over six cleared-cache searches and 16.88 ms over eighteen immediate repeats. These are small-library measurements, with no claim about large files or concurrent throughput. The current result is saved under .data/evaluation.json and displayed in Analytics.

## Generation

The live test uploaded a synthetic launch code, retrieved one source and checked the returned code and source ID. One response gave Indigo-728 and cited [1]. On a request with a model load of 10.13 s, elapsed time was 12.06 s, first token 11.55 s and Ollama reported 179 input and 22 output tokens. A separate run with the CEO policy and model already loaded took 1.93 s including 0.031 s of load, with 1.55 s to first token, 199 input and 19 output tokens and 50.86 generated tokens/s during decoding. Policies and outputs differed. These examples do not constitute a controlled speed comparison.

Ollama reported 5,031,067,647 bytes of 5,031,067,647 loaded on GPU for llama3.1:8b. One system snapshot showed 6,774 of 8,151 MiB VRAM in use and 66.75 °C. These are point samples, not peaks or per-process totals.

## Automated coverage

- Thirteen backend tests with LIVE_MODEL=1. The offline suite runs twelve and skips the live test. Checks include authorization, membership, role restrictions, consent, cross-workspace isolation, proposal privacy, revoked access, DOCX/XLSX and second-page PDF retrieval, upload validation, retrieval, duplicate and conflicting records, version history, corrections, deletion, weighted calculations, structured alternative generation, feedback proposals and real local inference.
- Chrome tests use synthetic accounts and a separate database. The workflow covers registration, clone creation, document upload and reindexing, grounded chat, positive feedback, memory creation, reload, navigation, a 390-pixel overview and logout.
- Pip consistency, Ruff, ESLint, TypeScript strict mode and the Vite build passed. A Starlette TestClient dependency emits a deprecation warning. Vite ignores server-component directives in browser dependencies.

## Further evaluation

Measure citation entailment against annotated claims and collect blinded human judgements of role and stylistic consistency. Extend the retrieval dataset with contradictory versions and no-answer questions. Record sustained peak RAM and GPU usage under long-document workloads before changing the concurrency limit.

The initial browser suite completed in 21.1 seconds. The expanded suite completed in 1.1 minutes in a separate installation on the same laptop. Both services then stopped, restarted and passed a database check for the approved memory. The normal workspace was started separately. Alembic reported no schema drift.

## Expanded phase verification
The updated six-query benchmark again returned ranks 1, 1, 1, 1, 1, 1. Cleared-cache median was 9.98 ms and repeat median was 5.73 ms. Compare timings only within a run. Hardware load varied.

The Windows installation rehearsal created a new folder, virtual environment, SQLite file, BGE assets and npm installation. Initial browser navigation exceeded the old 20-second limit during first compilation. The expanded test now allows 90 seconds for initial navigation. It also exposed a model refusal to quote a retrieved date. After the prompt adjustment the same question passed. Updated source was retested in that installed environment, including a restart. This host already had Python, Node, Chrome, drivers and Ollama installed.

The live test included a conflicting instruction in an uploaded passage. Llama 3.1 returned Indigo-728 with the correct reference and omitted the misleading alternative. The last response took 1.02 s with first token at 0.32 s and 54.46 tokens/s during decoding. One example cannot establish general injection resistance.

### Behavior and resource checks
Run scripts.profile_eval with the project Python interpreter as described in the README. Three synthetic prompts are each used in Founder and Board Member roles, then repeated in new conversations after an approved feedback correction. The correction contains no test prompts. The scorer only sees response text. It checks for the requested PLAN or REVIEW prefix and BLUE or GOLD suffix. A response with an out-of-range numeric citation fails the regression suite.

The baseline matched all markers but had a median absolute input estimate error of 69 tokens. Stronger citation instructions subsequently caused style failures on questions without sources, with 5 of 6 initial and 3 of 6 corrected markers. Limiting evidence instructions to actual excerpts and reinforcing format requirements restored 12 of 12 role matches, 6 of 6 initial and 6 of 6 corrected style matches. Final median absolute token error was 1.5 tokens using a per-model median ratio. On a new clone with no samples, the cold estimate can be much less accurate. The separate live document example estimated 339 versus 239 measured input tokens.

Final 12-call run lasted 12.80 s with 0.884 s median generation request latency. Across 18 samples peak system RAM was 12,678 MiB, VRAM 6,120 MiB, GPU utilization 97% and temperature 78.16 °C. These are sampled maxima for this short workload. An earlier 46.83-second run collected 52 samples. No long-duration thermal or independent fidelity assessment was performed.
