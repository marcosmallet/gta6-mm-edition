Set-Location "$PSScriptRoot\.."
Get-PSDrive -PSProvider FileSystem
rtk python --version
rtk node -v
rtk proxy .venv\Scripts\python.exe -m pip check
rtk proxy .venv\Scripts\python.exe -c "from backend.main import diagnostics;print(diagnostics())"
