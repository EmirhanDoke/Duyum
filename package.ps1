#requires -Version 7.4
param([switch]$Prepared)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Set-Location $PSScriptRoot
if (-not $Prepared) { & .\install.ps1 -NoLaunch }
& .\.venv\Scripts\python.exe -m PyInstaller --noconfirm --distpath work\dist --workpath work\freeze-win platforms\windows\Duyum.spec
Write-Host 'Portable application: work\dist\Duyum\Duyum.exe'
