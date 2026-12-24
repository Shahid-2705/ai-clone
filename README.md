# Forma · AI Clone Studio

A Windows application for creating consented AI simulations. Run it on a trusted laptop. It uses local Ollama, a CPU embedding model and a SQLite database. All generation is advisory. There are no external action tools.

## Start on this laptop

Open PowerShell in the ai_clone folder. Start Ollama if it is not already running. Use `ollama serve` in a separate terminal if needed.

```powershell
.\scripts\start.ps1
```

Open [Forma](http://127.0.0.1:5173) or [interactive API documentation](http://127.0.0.1:8000/docs). Use one hostname consistently because sessions are host-bound. Stop the project using `.\scripts\stop.ps1`. Ollama remains available.

## Fresh installation

Use Windows 11, Python 3.13 x64, Node 22.18 or compatible, npm and native Ollama. Run `ollama list` first. The default model is llama3.1:8b. If missing, use `ollama pull llama3.1:8b` or select another installed local instruct model in Settings.

```powershell
.\scripts\setup.ps1
.\scripts\doctor.ps1
.\scripts\start.ps1
```

Setup creates .venv and .data, installs dependencies, verifies the BGE assets, and applies Alembic migrations. Internet access is needed for initial downloads. No Docker, WSL, cloud key or separate CUDA toolkit is required. The app itself uses a bundled local font. The API serves Swagger UI from the installed frontend package at /docs and the offline schema at /openapi.json.

Set TWIN_WEB_PORT, TWIN_API_PORT and TWIN_OLLAMA_PORT in the PowerShell environment before starting to override 5173, 8000 and 11434. Ollama must already be listening on the selected loopback port. Set TWIN_DATA for a separate database directory. The project .env holds application metadata. Model and generation preferences are stored per clone.

## User guide

1. Choose **Create your twin**, register a local username and password of at least ten characters, then enter a name, a few short traits and consent. Only model someone else with their permission. Keep a record of your password. There is no email recovery.
2. Add a source in **Knowledge base**. Upload a text-bearing file or create a note. Uploads show queue, extraction and embedding status. Only the newest remaining version of each filename is searched. Preview and check it, then ask a specific question in **AI chat**. Compare numbered excerpts against the source. A source chip indicates context supplied to the model, not independent proof.
3. Use **Memory explorer** for explicit information and **Learning center** to approve or reject proposed preferences. Corrections entered with thumbs down stay pending. Approving shares the memory with the workspace. Apply an approved correction as communication style only if it should affect every role. Profile and memory history allow restoration. Select approved records of the same permanent category in Memory explorer to merge them. Review the combined text before confirming. Originals remain available as rejected versions. Expired working records and their histories are swept at startup and every five minutes.
4. Set role-specific permissions and instructions under **Roles**. Changing chat role starts a separate thread. Select JSON for structured answers. Stop aborts the streaming request. Regenerate appends another exchange.
5. Enter an objective in **Decision simulator**. Optionally ask for draft choices, inspect their risks and enter your own ratings. Higher scores are preferable on every criterion. Adjust weights to compare scenarios. Cost and benefit must use the same units. Set optional budget, hours and risk ceilings. Infeasible options are flagged and excluded from the recommendation. Review the sensitivity table for changes under an extra ten weight units per criterion. Verify written constraints manually and record outcomes.
6. Use **Settings** to export a clone, revoke sessions, switch models, create workspaces and grant access to registered users. Editors can update shared records. Viewers can read and export shared data. Chats and feedback are user-specific. Deleting a clone deletes its associated records for everyone. Existing exports and copies in earlier conversations are separate. To erase a login and owned workspaces use Settings, Erase my account and confirm with your username and password. Resolve shared workspace dependencies first.
7. Use **Analytics** to inspect measured usage, runtime resources and local evaluation results.

## Validation

```powershell
.\scripts\test.ps1
$env:LIVE_MODEL='1'
.\.venv\Scripts\python.exe -m pytest -q -s
.\.venv\Scripts\python.exe -m scripts.evaluate
.\.venv\Scripts\python.exe -m scripts.profile_eval
```

With the project stopped and Chrome installed, run `.\scripts\browser-test.ps1`. It launches a separate synthetic database, tests the UI and restarts the app to check persistence. Screenshots and synthetic databases remain under .data for inspection. For an isolated setup rehearsal run scripts/rehearse.ps1 in a separate PowerShell process. It installs another environment and model copy under .data using ports 15173 and 18000. The behavior evaluation checks exact output markers and exits with an error on a regression. See Analytics for the latest local evaluation summaries.

Read [architecture and limitations](docs/architecture.md), [evaluation and performance](docs/evaluation.md) and [roadmap](TASKS.md).

See the [local security review](docs/security-review.md), [stress and evaluation results](docs/validation.md) and [blinded comparison guide](docs/fidelity.md) for the follow-up checks and remaining limits.
