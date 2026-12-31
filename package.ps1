#requires -Version 7.4
param([switch]$Prepared)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Set-Location $PSScriptRoot
if (-not $Prepared) { & .\install.ps1 -NoLaunch }
& .\.venv\Scripts\python.exe -m PyInstaller --noconfirm --distpath work\dist --workpath work\freeze-win platforms\windows\Duyum.spec
if ($env:DUYUM_VERSION) {
    if ($env:DUYUM_VERSION -notmatch '^[0-9]+\.[0-9]+\.[0-9]+$') { throw 'Invalid DUYUM_VERSION' }
    # Only update the packaged copy. The app and installer both read this file.
    Set-Content -LiteralPath 'work\dist\Duyum\_internal\VERSION' -Value $env:DUYUM_VERSION -NoNewline -Encoding ascii
}
Write-Host 'Portable application: work\dist\Duyum\Duyum.exe'
