# Requires PowerShell 7, Visual Studio C++ Build Tools with Windows SDK, and Rust MSVC.
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Set-Location (Join-Path $PSScriptRoot '..\..')
if (-not $IsWindows -or [Runtime.InteropServices.RuntimeInformation]::ProcessArchitecture -ne 'X64') {
    throw 'Windows x64 PowerShell is required.'
}
New-Item -ItemType Directory -Force work | Out-Null
if (-not (Get-Command cl.exe -ErrorAction SilentlyContinue)) {
    $finder = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
    $vs = & $finder -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
    if (-not $vs) { throw 'Install Visual Studio C++ Build Tools and Windows SDK.' }
    & "$vs\Common7\Tools\Launch-VsDevShell.ps1" -Arch amd64 -HostArch amd64 -SkipAutomaticLocation
}
cl.exe /nologo /O2 /EHsc /MT /std:c++17 /utf-8 platforms\windows\FileAudio.cpp /Fowork\FileAudio.obj /Fework\DuyumCapture.exe /link mfplat.lib mfreadwrite.lib mfuuid.lib ole32.lib

$revision = 'c2e03f26442ab2e4b9e14c3919a85eede2f86d84'
$src = "work\tinyasr-$revision"
if (-not (Test-Path "$src\.git")) {
    git clone --depth 1 --filter=blob:none --no-checkout https://github.com/dkaraush/tinyasr.git $src
}
if (-not (Test-Path "$src\src\lib.rs") -or (git -C $src rev-parse HEAD) -ne $revision) {
    git -C $src sparse-checkout set --no-cone '/src/' '/include/' '/Cargo.toml' '/LICENSE' '/.gitignore'
    git -C $src fetch --depth 1 --filter=blob:none origin $revision
    git -C $src checkout --detach $revision
}
cargo rustc --offline --release --lib --features c-api --manifest-path "$src\Cargo.toml" --target x86_64-pc-windows-msvc --crate-type cdylib
Copy-Item "$src\target\x86_64-pc-windows-msvc\release\tinyasr.dll" work -Force
