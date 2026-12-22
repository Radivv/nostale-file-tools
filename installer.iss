; Windows installer for NosTale File Tools (Inno Setup 6). Built by the windows-exe workflow.
; Installs for the current user only (no administrator rights needed), with shortcuts and an uninstaller.
#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
AppId={{6F1D8C55-6A8E-4E86-9C1E-2E0F6C2B7A11}
AppName=NosTale File Tools
AppVersion={#AppVersion}
AppPublisher=Radivv
AppPublisherURL=https://github.com/Radivv/nostale-file-tools
DefaultDirName={localappdata}\Programs\NosTale File Tools
DefaultGroupName=NosTale File Tools
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
OutputDir=dist
OutputBaseFilename=NosTaleFileTools-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ChangesAssociations=yes
UninstallDisplayIcon={app}\NosTaleFileTools.exe
LicenseFile=LICENSE

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "polish"; MessagesFile: "compiler:Languages\Polish.isl"
Name: "german"; MessagesFile: "compiler:Languages\German.isl"
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "dist\NosTaleFileTools.exe"; DestDir: "{app}"; Flags: ignoreversion

[Registry]
; a mod pack opens with a double-click
Root: HKCU; Subkey: "Software\Classes\.ntmod"; ValueType: string; ValueData: "NosTaleFileTools.Pack"; Flags: uninsdeletevalue
Root: HKCU; Subkey: "Software\Classes\NosTaleFileTools.Pack"; ValueType: string; ValueData: "NosTale mod pack"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\NosTaleFileTools.Pack\DefaultIcon"; ValueType: string; ValueData: "{app}\NosTaleFileTools.exe,0"
Root: HKCU; Subkey: "Software\Classes\NosTaleFileTools.Pack\shell\open\command"; ValueType: string; ValueData: """{app}\NosTaleFileTools.exe"" ""%1"""

[Icons]
Name: "{group}\NosTale File Tools"; Filename: "{app}\NosTaleFileTools.exe"
Name: "{group}\{cm:UninstallProgram,NosTale File Tools}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\NosTale File Tools"; Filename: "{app}\NosTaleFileTools.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\NosTaleFileTools.exe"; Description: "{cm:LaunchProgram,NosTale File Tools}"; Flags: nowait postinstall skipifsilent
