param([switch]$NoBrowser)
$ErrorActionPreference='Stop'
Set-Location "$PSScriptRoot\.."
if (!(Test-Path dist\index.html) -or !(Test-Path .venv\Scripts\python.exe)) { & "$PSScriptRoot\setup.ps1" }
$url="http://127.0.0.1:8765"
if (!(Get-NetTCPConnection -State Listen -LocalPort 8765 -ErrorAction SilentlyContinue)) {
 $p=Start-Process -WindowStyle Hidden -FilePath "$PWD\.venv\Scripts\python.exe" -ArgumentList "-m uvicorn backend.main:app --host 127.0.0.1 --port 8765 --no-access-log" -PassThru
 for($i=0;$i -lt 40;$i++){Start-Sleep -Milliseconds 300;try {if((Invoke-RestMethod "$url/api/health").studio){break}} catch {}}
}
if(!(Invoke-RestMethod "$url/api/health").studio){throw 'Servidor indisponível'}
if (!$NoBrowser) { Start-Process $url }
