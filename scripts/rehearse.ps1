# Install into a separate folder. Never copy .env, databases or sessions.
$ErrorActionPreference='Stop'
$source=(Resolve-Path "$PSScriptRoot\..").Path
$dest=Join-Path $source ('.data\install-'+[guid]::NewGuid())
New-Item -ItemType Directory $dest | Out-Null
Write-Host $dest
foreach($item in 'app','migrations','scripts','tests','frontend\src','frontend\tests','frontend\index.html','frontend\package.json','frontend\package-lock.json','frontend\tsconfig.json','frontend\vite.config.js','frontend\eslint.config.js','.env.example','requirements.txt','pyproject.toml','run_local.py'){
 $path=Join-Path $dest $item
 New-Item -ItemType Directory -Force (Split-Path $path -Parent) | Out-Null
 Copy-Item -LiteralPath (Join-Path $source $item) -Destination $path -Recurse -Exclude __pycache__
}
$env:TWIN_DATA=Join-Path $dest '.data'
$env:TWIN_API_PORT='18000'
$env:TWIN_WEB_PORT='15173'
Push-Location $dest
try{
 & .\scripts\setup.ps1
 & .\scripts\test.ps1
 & .\scripts\browser-test.ps1
} finally {Pop-Location}
