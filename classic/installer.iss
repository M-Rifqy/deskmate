; Installer Deskmate (Inno Setup 6). Dibuild otomatis oleh build.ps1.
#define AppName "Deskmate"
; Versi diambil dari deskmate/__init__.py oleh build.ps1 (/DAppVersion=...)
#ifndef AppVersion
  #define AppVersion "2.2.1"
#endif
#define AppExe "Deskmate.exe"

[Setup]
AppId={{7F850BD1-DAB9-464D-AFC3-B012286205E9}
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
SetupIconFile=build\icon.ico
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
Source: "dist\{#AppName}\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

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
