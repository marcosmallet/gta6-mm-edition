Set-Location "$PSScriptRoot\.."
rtk proxy .venv\Scripts\python.exe scripts\tools.py
if ($LASTEXITCODE) {Write-Warning 'OpenRage indisponível. Continue no modo PNG.'}
