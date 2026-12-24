. "$PSScriptRoot\common.ps1"
if(!(Test-Path $python) -or !(Test-Path frontend/node_modules/vite/bin/vite.js) -or !(Test-Path .data/bge/model_quantized.onnx)){throw 'Run scripts\setup.ps1 first.'}
if(!(Get-LocalModels)){throw 'Start Ollama with an installed local model.'}
foreach($port in $env:TWIN_API_PORT,$env:TWIN_WEB_PORT){if(Test-Listener $port){throw "Port $port already in use."}}
function Start-TwinService($name,$exe,$arguments,$dir,$url){
 $proc=Start-Process -FilePath $exe -WorkingDirectory $dir -ArgumentList $arguments -WindowStyle Hidden -RedirectStandardError "$store\$name.err.log" -RedirectStandardOutput "$store\$name.out.log" -PassThru
 @{id=$proc.Id;start=$proc.StartTime.ToUniversalTime().Ticks.ToString();path=(Resolve-Path $exe).Path}|ConvertTo-Json|Set-Content "$store\$name.process.json"
 for($i=0;$i -lt 75;$i++){
  if($proc.HasExited){break}
  try{if((Invoke-WebRequest $url -UseBasicParsing -TimeoutSec 2).StatusCode -eq 200){return}}catch{}
  Start-Sleep -Milliseconds 400
 }
 throw "Failed to start $name. Inspect .data\$name.err.log."
}
try{
 Start-TwinService 'api' $python 'run_local.py' $root "$api/api/v1/health"
 Start-TwinService 'web' (Get-Command node.exe).Source 'node_modules/vite/bin/vite.js' "$root\frontend" "$web/"
 Write-Host "Forma $web | API $api | Docs $api/docs"
}catch{& "$PSScriptRoot\stop.ps1";throw}
