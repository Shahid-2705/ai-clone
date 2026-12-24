# Historical starter reference

These instructions describe the original unauthenticated API. Its routes are no longer mounted. Use the repository README for the current version. Old Qdrant data is retained separately.

## Quick start on Windows with embedded Qdrant

After setup in section 1, start Ollama and check that `ollama list` includes
`llama3.1:8b`. Then run this command from the project folder.

```powershell
.\.venv\Scripts\python.exe run_local.py
```

Open [API docs](http://127.0.0.1:8000/docs) to try the endpoints.
This launcher stores memory in `.data/qdrant` separately from any Qdrant
server. Run only one instance per storage directory. To change models,
set `$env:OLLAMA_MODEL` in PowerShell before starting the launcher.
The launcher defaults take precedence over the model in `.env`.
For a separate Qdrant server, follow sections 3 and 4 instead.

## 1) Setup (Windows PowerShell)

```powershell
cd ai_clone
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 2) Setup (Linux/macOS bash)

```bash
cd ai_clone
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 3) Start dependencies

### Qdrant

```bash
docker run -p 6333:6333 qdrant/qdrant
```

### Ollama

Install Ollama locally, then pull one supported quantized model:

```bash
ollama pull llama3:8b-instruct-q4_K_M
# OR
ollama pull mistral:7b-instruct-q4_K_M
```

If using Mistral, update `.env`:

```env
OLLAMA_MODEL=mistral:7b-instruct-q4_K_M
```

## 4) Run API

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## 5) Endpoints

- `POST /chat`
- `POST /memory/add`
- `GET /memory/search`
- `GET /health`

## 6) Example calls

Add memory:

```bash
curl -X POST "http://localhost:8000/memory/add" \
  -H "Content-Type: application/json" \
  -d '{
    "namespace":"co_42::memory",
    "text":"User prefers EBITDA-focused summaries and short bullet points.",
    "metadata":{"source":"manual_note"}
  }'
```

Search memory:

```bash
curl "http://localhost:8000/memory/search?namespace=co_42::memory&query=How%20should%20I%20format%20financial%20summaries%3F&limit=5"
```

Chat:

```bash
curl -X POST "http://localhost:8000/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id":"42",
    "role":"Investor",
    "message":"Give me a view on this SaaS business, concise and numbers-first."
  }'
```
