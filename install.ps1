#requires -Version 7.4
param([switch]$NoLaunch)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Set-Location $PSScriptRoot
if (-not $IsWindows -or [Runtime.InteropServices.RuntimeInformation]::ProcessArchitecture -ne 'X64') {
    throw 'Windows x64 PowerShell is required.'
}
uv venv --allow-existing --managed-python --python 3.12 .venv
uv pip install --python .venv\Scripts\python.exe -r requirements-windows.lock
npm.cmd ci --prefix ui --no-audit --no-fund
npm.cmd run build --prefix ui
& .\platforms\windows\build.ps1
if (-not $NoLaunch) { & .\.venv\Scripts\python.exe app.py }
