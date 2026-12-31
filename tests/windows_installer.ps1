# Exercise real installers only on a disposable Actions runner with an empty user profile.
#requires -Version 7.4
param([Parameter(Mandatory)][ValidateSet('Install', 'Uninstall')] [string]$Phase)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:RUNNER_ENVIRONMENT -ne 'github-hosted') {
    throw 'Run only on a GitHub-hosted Windows runner.'
}
Set-Location (Join-Path $PSScriptRoot '..')
$target = "$env:LOCALAPPDATA\Programs\Duyum"
$history = "$env:LOCALAPPDATA\Duyum"
$registry = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\EmirhanDoke.Duyum_is1'
$startLink = Join-Path ([Environment]::GetFolderPath('Programs')) 'Duyum.lnk'
$desktopLink = Join-Path ([Environment]::GetFolderPath('DesktopDirectory')) 'Duyum.lnk'
$versionFile = 'work\dist\Duyum\_internal\VERSION'
$version = (Get-Content $versionFile -Raw).Trim()
$fixture = "$history\ffffffffffffffffffffffffffffffff.json"
$model = "$env:HF_HOME\hub\duyum-test.fixture"

function Invoke-DuyumSetup([string]$File, [string[]]$Options) {
    $flags = @('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/SP-') + $Options
    $proc = Start-Process -FilePath $File -ArgumentList $flags -PassThru -Wait
    if ($proc.ExitCode -ne 0) { throw "$File exited with $($proc.ExitCode)" }
}

if ($Phase -eq 'Install') {
    foreach ($path in $target, $history, $registry, $startLink, $desktopLink, $model) {
        if (Test-Path -LiteralPath $path) { throw "Unexpected existing installation or data at $path" }
    }
    # Compile a prior version from the same binaries before upgrading to the real setup.
    try {
        Set-Content $versionFile -Value '0.0.0' -NoNewline
        & .\build-setup.ps1 -Prepared
    } finally {
        Set-Content $versionFile -Value $version -NoNewline
    }
    Invoke-DuyumSetup 'work\dist\Duyum-0.0.0-Windows-x64-Setup.exe' @('/LANG=en')
    if ((Get-ItemProperty $registry).DisplayVersion -ne '0.0.0') { throw 'Missing initial registration' }
    if (-not (Test-Path $startLink) -or (Test-Path $desktopLink)) { throw 'Unexpected initial shortcuts' }

    New-Item -ItemType Directory -Force $history, (Split-Path $model) | Out-Null
    Set-Content $fixture -Value '{"rows":[]}' -NoNewline
    Set-Content "$history\.engine" -Value 'tinyasr' -NoNewline
    Set-Content $model -Value 'preserve' -NoNewline

    $setup = "work\dist\Duyum-$version-Windows-x64-Setup.exe"
    if ((Get-FileHash $setup).Hash -ne ((Get-Content "$setup.sha256") -split ' ')[0]) { throw 'Invalid installer hash' }
    Invoke-DuyumSetup $setup @('/LANG=tr','/TASKS=desktopicon')
    if ((Get-ItemProperty $registry).DisplayVersion -ne $version) { throw 'Upgrade did not replace registration' }
    if ((Get-Content "$target\_internal\VERSION" -Raw).Trim() -ne $version) { throw 'Incorrect installed version' }
    foreach ($path in $startLink, $desktopLink, "$target\Duyum.exe", "$target\_internal\pythonnet\runtime\Python.Runtime.dll") {
        if (-not (Test-Path -LiteralPath $path)) { throw "Missing installed file: $path" }
    }
    if (@(Get-ChildItem "$target\unins*.exe").Count -ne 1) { throw 'Expected a single uninstaller' }
} else {
    Invoke-DuyumSetup "$target\unins000.exe" @()
    foreach ($path in "$target\Duyum.exe", $registry, $startLink, $desktopLink) {
        if (Test-Path -LiteralPath $path) { throw "Leftover installation: $path" }
    }
}
if ((Get-Content $fixture -Raw) -ne '{"rows":[]}' -or (Get-Content "$history\.engine" -Raw) -ne 'tinyasr' -or
    (Get-Content $model -Raw) -ne 'preserve') { throw 'User data was modified' }
