. "$PSScriptRoot\common.ps1"
if((Test-Path "$store\api.process.json") -or (Test-Path "$store\web.process.json")){throw 'Stop the running project before using the isolated browser suite.'}
$previous=$env:TWIN_DATA
$env:TWIN_DATA=Join-Path $store ('browser-'+[guid]::NewGuid())
try {
 & "$PSScriptRoot\start.ps1"
 Push-Location frontend
 try {& .\node_modules\.bin\playwright.cmd test --workers=1 --reporter=list; Confirm-Exit} finally {Pop-Location}
 & "$PSScriptRoot\stop.ps1"
 & "$PSScriptRoot\start.ps1"
 & $python -c "from app.db import Session,Memory,select; db=Session(); assert db.scalar(select(Memory).filter_by(text='I prefer compact tables',status='approved')); print('Approved memory persisted after service restart')"
 Confirm-Exit
}finally{
 & "$PSScriptRoot\stop.ps1"
 $env:TWIN_DATA=$previous
}
