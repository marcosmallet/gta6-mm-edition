param([string]$Workspace)
$ErrorActionPreference="Stop"
Set-Location "$PSScriptRoot\.."
function Invoke-Checked { & rtk @args; if ($LASTEXITCODE) { throw "Erro em $args" } }
Write-Output "$([Environment]::OSVersion) $env:PROCESSOR_ARCHITECTURE"
if ($env:PROCESSOR_ARCHITECTURE -ne 'AMD64') { throw 'Requer Windows x64' }
Get-PSDrive -PSProvider FileSystem
Invoke-Checked python --version
Invoke-Checked node -v
if (!(Test-Path .venv\Scripts\python.exe)) { Invoke-Checked python -m venv .venv }
Invoke-Checked proxy .venv\Scripts\python.exe -m pip install -r requirements.txt
Invoke-Checked npm ci --no-audit --no-fund
Invoke-Checked npm run build
& "$PSScriptRoot\update-tools.ps1"
$env:MM_SETUP=$Workspace
Invoke-Checked proxy .venv\Scripts\python.exe -m backend.init
