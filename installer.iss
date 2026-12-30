; Installer Deskmate (Inno Setup 6). Dibuild otomatis oleh build.ps1.
#ifndef AppName
  #define AppName "Deskmate"
#endif
#ifndef AppGuid
  #define AppGuid "7F850BD1-DAB9-464D-AFC3-B012286205E9"
#endif
; Versi diambil dari app/Program.cs oleh build.ps1 (/DAppVersion=...)
#ifndef AppVersion
  #define AppVersion "3.0.0"
#endif
#define AppExe "Deskmate.exe"

[Setup]
AppId={{{#AppGuid}}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=M-Rifqy
AppPublisherURL=https://github.com/M-Rifqy/deskmate
; Instal per-user: tidak perlu hak admin
PrivilegesRequired=lowest
DefaultDirName={localappdata}\Programs\{#AppName}
DisableProgramGroupPage=yes
DisableDirPage=yes
OutputDir=dist
OutputBaseFilename={#AppName}-Setup
SetupIconFile=app\icon.ico
UninstallDisplayIcon={app}\{#AppExe}
; Minta aplikasi ditutup dulu saat update/uninstall
AppMutex={#AppName}_SingleInstance
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"
Name: "startup"; Description: "Start with Windows"

[Files]
Source: "dist\{#AppExe}"; DestDir: "{app}"; Flags: ignoreversion

[InstallDelete]
; sisa file Python dari Deskmate 1 dan 2
Type: filesandordirs; Name: "{app}\_internal"

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; \
    ValueName: "{#AppName}"; ValueData: """{app}\{#AppExe}"""; Tasks: startup

[Run]
Filename: "{app}\{#AppExe}"; Description: "Launch {#AppName} now"; Flags: nowait postinstall skipifsilent
; update dari dalam aplikasi (/RELAUNCH=1): buka lagi Deskmate setelah dipasang diam-diam
Filename: "{app}\{#AppExe}"; Flags: nowait; Check: ShouldRelaunch

[Code]
function ShouldRelaunch: Boolean;
begin
  Result := ExpandConstant('{param:RELAUNCH|0}') = '1';
end;

// Hapus entri "jalan otomatis" saat uninstall, termasuk yang dinyalakan dari menu aplikasi
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
    RegDeleteValue(HKEY_CURRENT_USER, 'Software\Microsoft\Windows\CurrentVersion\Run', '{#AppName}');
end;
