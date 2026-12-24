. "$PSScriptRoot\common.ps1"
Get-Command python,node,npm.cmd,ollama | Select-Object Name,Source
if(!(Test-Path $python)){python -m venv .venv; Confirm-Exit}
& $python -c "import sys; assert sys.version_info >= (3,11)"; Confirm-Exit
node -e "if(parseInt(process.versions.node)<20)process.exit(1)"; Confirm-Exit
if(!(Test-Path .env)){Copy-Item .env.example .env}
& $python -m pip install --upgrade "pip>=26.3.1"; Confirm-Exit
& $python -m pip install -r requirements.txt; Confirm-Exit
& "$PSScriptRoot\embeddings.ps1"
npm.cmd ci --prefix frontend --no-fund --no-audit; Confirm-Exit
& $python -c "from app.db import migrate; migrate(); from app.retrieval import embed; assert len(embed('ready'))==384"; Confirm-Exit
if(!(Test-Listener $env:TWIN_OLLAMA_PORT)){throw 'Start Ollama and run setup again.'}
if('llama3.1:8b' -notin @(Get-LocalModels)){Write-Warning 'Choose an installed local model in Settings before chatting.'}
