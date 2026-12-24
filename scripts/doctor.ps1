. "$PSScriptRoot\common.ps1"
Get-CimInstance Win32_OperatingSystem|Format-List Caption,Version,FreePhysicalMemory
Get-CimInstance Win32_Processor|Format-List Name,NumberOfLogicalProcessors
Get-PSDrive -PSProvider FileSystem
node -v; npm.cmd -v; git --version
nvidia-smi --query-gpu=name,driver_version,compute_cap,memory.free,memory.total --format=csv
foreach($port in $env:TWIN_API_PORT,$env:TWIN_WEB_PORT,$env:TWIN_OLLAMA_PORT){Write-Host "$port listening $(Test-Listener $port)"}
& $python -m pip check; Confirm-Exit
& $python -c "from app.db import engine; from app.retrieval import embed; print(engine.connect().exec_driver_sql('select version_num from alembic_version').scalar(),len(embed('health')))"; Confirm-Exit
Get-LocalModels
