; Optional Inno Setup script for HM-Bar (alternative to setup\HM-Bar-Setup.exe built by setup\build_exe.ps1)
[Setup]
AppId={{8D6E7B42-3A5C-4D81-9E12-5A8F74B910C2}
AppName=HM-Bar
AppVersion=1.1.0
AppPublisher=HM-Bar Contributors
AppPublisherURL=https://github.com/abdullah120230053-star/HM-Bar
DefaultDirName={localappdata}\Programs\HM-Bar
DefaultGroupName=HM-Bar
PrivilegesRequired=lowest
OutputDir=.
OutputBaseFilename=HM-Bar-Inno-Setup
SetupIconFile=..\assets\hm-bar.ico
UninstallDisplayIcon={app}\HM-Bar.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Tasks]
Name: "desktopicon"; Description: "Create a &Desktop shortcut"; GroupDescription: "Additional icons:"
Name: "autostart"; Description: "Start HM-Bar automatically with Windows"; GroupDescription: "Startup:"; Flags: unchecked

[Files]
Source: "..\dist\HM-Bar.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\dist\HM-Bar-Settings.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\assets\hm-bar.ico"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\HM-Bar"; Filename: "{app}\HM-Bar.exe"; IconFilename: "{app}\hm-bar.ico"
Name: "{group}\HM-Bar Settings"; Filename: "{app}\HM-Bar-Settings.exe"; IconFilename: "{app}\hm-bar.ico"
Name: "{group}\Uninstall HM-Bar"; Filename: "{uninstallexe}"
Name: "{autodesktop}\HM-Bar"; Filename: "{app}\HM-Bar.exe"; IconFilename: "{app}\hm-bar.ico"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "DynamicIslandPro"; ValueData: """{app}\HM-Bar.exe"""; Flags: uninsdeletevalue; Tasks: autostart

[Run]
Filename: "{app}\HM-Bar.exe"; Description: "Launch HM-Bar"; Flags: nowait postinstall skipifsilent
