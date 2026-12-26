#define MyAppName "Prayer Focus"
#define MyAppVersion "1.1.4"
#define MyAppPublisher "Prayer Focus"
#define MyAppExeName "PrayerFocus.exe"

[Setup]
SetupIconFile=..\assets\prayer_focus.ico
AppId={{8B68D2A1-1B2E-4A9D-9E8F-6A8C2B8F1144}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\Prayer Focus
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=installer-output
OutputBaseFilename=PrayerFocus-Setup
Compression=lzma
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64
UninstallDisplayIcon={app}\{#MyAppExeName}
PrivilegesRequired=admin
SetupLogging=yes

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
Source: "..\dist\PrayerFocus.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Prayer Focus"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\Prayer Focus"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch Prayer Focus"; Flags: postinstall nowait skipifsilent
