; Compile with build-setup.ps1. AppId and installation scope must stay stable across releases.
#ifndef DuyumVersion
  #error Missing DuyumVersion
#endif

[Setup]
AppId=EmirhanDoke.Duyum
AppName=Duyum
AppVersion={#DuyumVersion}
AppPublisher=EmirhanDoke
AppPublisherURL=https://github.com/EmirhanDoke/Duyum
AppSupportURL=https://github.com/EmirhanDoke/Duyum/issues
AppUpdatesURL=https://github.com/EmirhanDoke/Duyum/releases
VersionInfoVersion={#DuyumVersion}.0
VersionInfoDescription=Duyum Windows x64 Setup
PrivilegesRequired=lowest
ArchitecturesAllowed=x64os
ArchitecturesInstallIn64BitMode=x64os
MinVersion=10.0
DefaultDirName={localappdata}\Programs\Duyum
DisableDirPage=yes
DisableProgramGroupPage=yes
UninstallDisplayIcon={app}\Duyum.exe
UninstallDisplayName=Duyum
SetupIconFile=..\..\work\Duyum.ico
OutputDir=..\..\work\dist
OutputBaseFilename=Duyum-{#DuyumVersion}-Windows-x64-Setup
WizardStyle=modern
Compression=lzma2/normal
SolidCompression=yes
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "tr"; MessagesFile: "compiler:Languages\Turkish.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\..\work\dist\Duyum\Duyum.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\work\dist\Duyum\_internal\*"; DestDir: "{app}\_internal"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{userprograms}\Duyum"; Filename: "{app}\Duyum.exe"; WorkingDir: "{app}"
Name: "{userdesktop}\Duyum"; Filename: "{app}\Duyum.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\Duyum.exe"; Description: "{cm:LaunchProgram,Duyum}"; WorkingDir: "{app}"; Flags: nowait postinstall skipifsilent
