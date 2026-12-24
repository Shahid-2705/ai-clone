# Local follow-up checks

All 19 backend tests passed with live local inference. Chrome passed the isolated workflow, including cookie scope, observed HTTP request origins, consent, document retrieval, streaming, corrections, mobile navigation and logout. A second startup verified approved memory persisted. Ruff, dependency consistency, ESLint, TypeScript and Vite build checks passed. The normal workspace was restored and checked separately via the health proxy and offline API docs.

## Inference stress test

On AC power, the RTX 5060 Laptop GPU reported 8,151 MiB VRAM. The harness sends alternating synthetic prompts of about 202 and 2,412 tokens to local Ollama with llama3.1:8b, one request at a time and a 4,096-token context. It checks that the model remains GPU-backed after each complete call. Temperature, memory and utilization are sampled across the system. Other activity, including a local build during the last run, affects these values. Short spikes may be missed. Rates below are median Ollama decode rates for completed calls and exclude pauses and prompt processing.

| Workload | Result | Elapsed | Calls | Output tokens | Peak °C | Peak VRAM MiB | Peak RAM MiB | Tokens/s |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Continuous, 384 tokens | Temperature stop | 50.4 s | 5 | 1,920 | 82.09 | 6,235 | 12,619 | 46.19 |
| 384 tokens with cooling from 76 °C | Temperature stop | 229.5 s | 16 | 6,144 | 82.09 | 6,269 | 13,603 | 36.87 |
| Paced, 192 tokens | Completed | 600.5 s | 38 | 7,296 | 80.09 | 6,422 | 14,715 | 45.81 |

The final trial spent 410.46 seconds cooling. Its overall rate including pauses was 12.15 output tokens/s. The first and last quarter median decode rates were 46.79 and 44.06 tokens/s. Across 312 samples the highest GPU utilization was 98% and the lowest available system RAM was 1,271 MiB. This leaves limited headroom for concurrent applications.

The second trial's first and last quarter median decode speeds were 42.96 and 32.90 tokens/s. A later cooldown trigger still allowed a long response to reach the stop threshold. The final harness limits output to 192 tokens per call, rests at least eight seconds between calls and waits for a reading at or below 72 °C before resuming. The timer includes cooling.

The 82 °C cutoff, 900 MiB available RAM reserve, 420 MiB free VRAM reserve and 45-second cooling timeout are project test limits. The harness also stops on detected AC loss. No hardware settings were changed. No deliberate memory exhaustion, full-system burn-in, overnight test or second host was involved. Continuous high-load stability remains unverified.

## Operating changes

Chat checks temperature before generation, waits from 73 °C until 72 °C or below and limits the wait. During streaming the server checks temperature periodically as tokens arrive. A reading at or above 82 °C cancels the request without saving a partial response. Long or hot calls trigger an eight-second rest. Temperature checks depend on nvidia-smi availability. Normal chats retain the configured output limit, so long replies can still encounter the guard.

## Reproduction

Close other inference clients, keep the machine on AC and leave local Ollama running. From the project directory run the paced workload only.

```powershell
.\.venv\Scripts\python.exe -m scripts.soak --seconds 600
```

Each run creates a .data/soak-* directory with samples.jsonl, calls.jsonl and summary.json. Create a file named STOP inside the active run directory to stop before the next request. The three original directory suffixes are 20261223-080802, 20261223-080939 and 20261223-081405. Analytics shows recent summaries. See [security controls](security-review.md) for scope and [profile comparison](fidelity.md) for the evaluation protocol.

## Profile evaluation

The local model answered paired prompts with the Personal role, temperature 0 and a 192-token output limit. Each comparison used new conversations and an empty-profile baseline. The reference replies and expected decisions were withheld from model calls. Two fictional profiles cover different priorities. No personal records were used.

The original privacy and risk profile matched 3/6 decisions against a 4/6 baseline. The model sometimes acknowledged a downside and picked the option that conflicted with the profile. The updated instructions require comparing the options against relevant preferences, checking the label against the actual feature, and tying the reason to that feature. A second profile tested leisure and purchasing decisions. Its first run informed the final wording, so both sets are development results.

| Final paired run | Empty profile | Configured profile | Median absolute word-count gap, empty / configured | Local review suffix |
|---|---:|---:|---:|---|
| Privacy and risk | 4/6 | 6/6 | 29.5 / 23 | 154901964504 |
| Leisure and purchasing | 1/6 | 5/6 | 17.5 / 11 | e88abf5779a5 |
| Same leisure scenarios, options reversed | 6/6 | 6/6 | 22 / 11.5 | e3184e29af17 |

Reversing the option order preserved the configured profile's underlying choice in five of six scenarios. The empty profile preserved one of six. These repeated scenarios are not independent samples. Only the reversed prompts were new at final evaluation. The configured profile showed no gain over baseline in that order. Results are small-sample diagnostics and may vary across runs.

Some correct choices still included irrelevant assumptions, such as inferring remote attendance from a volunteer pilot. One incorrect answer attributed repairability to the disposable item. The model often wrote longer replies than the fictional participant. Verify recommendations against the actual options. A correct letter does not establish sound reasoning or a faithful voice.

A separate regression passed 12/12 role markers, 6/6 original style markers and 6/6 corrected markers after explicit approval. These tests exercise instruction following. No blinded human ratings or personal agreement estimates are available. For a personal evaluation follow the [consent and scoring instructions](fidelity.md) with fresh examples.
