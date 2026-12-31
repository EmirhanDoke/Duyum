#requires -Version 7.4
# Build from source by default. -Prepared wraps the portable app made by package.ps1.
param([switch]$Prepared)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Set-Location $PSScriptRoot
if (-not $IsWindows -or [Runtime.InteropServices.RuntimeInformation]::ProcessArchitecture -ne 'X64') {
    throw 'Run this script in Windows x64 PowerShell.'
}

$compiler = (Get-Command ISCC.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1).Source
if (-not $compiler) {
    $compiler = foreach ($base in @($env:ProgramFiles, ${env:ProgramFiles(x86)}, "$env:LOCALAPPDATA\Programs")) {
        foreach ($major in 7, 6) {
            $candidate = Join-Path $base "Inno Setup $major\ISCC.exe"
            if (Test-Path -LiteralPath $candidate -PathType Leaf) { $candidate }
        }
    }
    $compiler = $compiler | Select-Object -First 1
}
if (-not $compiler) { throw 'Install Inno Setup 6.5+ with Turkish language support or add ISCC.exe to PATH.' }

if (-not $Prepared) { & .\package.ps1 }
$app = Join-Path $PSScriptRoot 'work\dist\Duyum'
foreach ($file in 'Duyum.exe', '_internal\VERSION', '_internal\pythonnet\runtime\Python.Runtime.dll',
         '_internal\ui\dist\index.html', '_internal\tinyasr.dll', '_internal\DuyumCapture.exe') {
    if (-not (Test-Path -LiteralPath (Join-Path $app $file) -PathType Leaf)) {
        throw "Incomplete application. Missing $file. Run .\package.ps1 again."
    }
}
$version = (Get-Content -LiteralPath "$app\_internal\VERSION" -Raw).Trim()
if ($version -notmatch '^\d+\.\d+\.\d+$') { throw "Invalid application version: $version" }
& .\.venv\Scripts\python.exe -c "from PIL import Image; Image.open('docs/duyum.png').save('work/Duyum.ico', sizes=[(n,n) for n in (16,24,32,48,64,128,256)])"
& $compiler /Qp "/DDuyumVersion=$version" .\platforms\windows\Duyum.iss
$name = "Duyum-$version-Windows-x64-Setup.exe"
$output = Join-Path $PSScriptRoot "work\dist\$name"
$hash = (Get-FileHash -LiteralPath $output -Algorithm SHA256).Hash.ToLowerInvariant()
Set-Content -LiteralPath "$output.sha256" -Value "$hash  $name" -Encoding ascii
Write-Host "Installer: $output"
