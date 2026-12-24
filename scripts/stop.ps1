. "$PSScriptRoot\common.ps1"
foreach($service in 'web','api'){
 $file=Join-Path $store "$service.process.json"
 if(!(Test-Path $file)){continue}
 $info=Get-Content $file -Raw|ConvertFrom-Json
 $proc=Get-Process -Id $info.id -ErrorAction SilentlyContinue
 if($proc -and $proc.Path -eq $info.path -and $proc.StartTime.ToUniversalTime().Ticks.ToString() -eq $info.start){
  if($service -eq 'api'){
   $child=Get-CimInstance Win32_Process -Filter "ParentProcessId=$($proc.Id)"|Where-Object {$_.CommandLine -like "*$python*run_local.py*"}
   foreach($worker in $child){Stop-Process -Id $worker.ProcessId -ErrorAction SilentlyContinue}
  }
  if(!$proc.HasExited){Stop-Process -InputObject $proc -ErrorAction Stop}
  if(!$proc.WaitForExit(5000)){throw "Timed out while stopping $service"}
 }elseif($proc){throw "Process identity differs. Leaving $service running."}
 Remove-Item -LiteralPath $file
}
