$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Set-Location $root
$python=Join-Path $root '.venv\Scripts\python.exe'
$store=Join-Path $root '.data'
$ports=@{TWIN_API_PORT=8000;TWIN_WEB_PORT=5173;TWIN_OLLAMA_PORT=11434}
foreach($key in $ports.Keys){
 $value=[Environment]::GetEnvironmentVariable($key)
 if(!$value){$value=$ports[$key]}
 if([int]$value -lt 1 -or [int]$value -gt 65535){throw "Invalid $key"}
 [Environment]::SetEnvironmentVariable($key,[string][int]$value)
}
$api="http://127.0.0.1:$env:TWIN_API_PORT"
$web="http://127.0.0.1:$env:TWIN_WEB_PORT"
$ollama="http://127.0.0.1:$env:TWIN_OLLAMA_PORT"
function Confirm-Exit {if($LASTEXITCODE -ne 0){throw "Command failed with exit code $LASTEXITCODE"}}
function Get-LocalModels { (Invoke-RestMethod "$ollama/api/tags" -TimeoutSec 5).models.name }
function Test-Listener([int]$port){
 $socket=New-Object Net.Sockets.TcpClient
 try{return $socket.ConnectAsync('127.0.0.1',$port).Wait(500) -and $socket.Connected}catch{return $false}finally{$socket.Dispose()}
}
