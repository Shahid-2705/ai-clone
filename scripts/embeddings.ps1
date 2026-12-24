$ErrorActionPreference='Stop'
$dir=Join-Path $PSScriptRoot '../.data/bge'
New-Item -ItemType Directory -Force $dir | Out-Null
foreach($file in 'tokenizer.json','onnx/model_quantized.onnx'){
 $dest=Join-Path $dir (Split-Path $file -Leaf)
 if(!(Test-Path $dest)){
  curl.exe -fLsS --retry 2 "https://huggingface.co/Xenova/bge-small-en-v1.5/resolve/main/$file" -o "$dest.part"
  if($LASTEXITCODE){throw 'BGE download failed'}
  Move-Item -LiteralPath "$dest.part" -Destination $dest
 }
 $expected=if($file -eq 'tokenizer.json'){'D241A60D5E8F04CC1B2B3E9EF7A4921B27BF526D9F6050AB90F9267A1F9E5C66'}else{'6C9C6101A956D62DFB5E7190C538226C0C5BB9CB27B651234B6DF063EE7DBFE4'}
 if((Get-FileHash -LiteralPath $dest).Hash -ne $expected){throw "Unexpected file hash for $file. Verify the model revision before proceeding."}
}
