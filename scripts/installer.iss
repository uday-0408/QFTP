; Inno Setup Script for QR Transfer

[Setup]
AppName=QR Transfer
AppVersion=1.0.0
DefaultDirName={autopf}\QR Transfer
DefaultGroupName=QR Transfer
OutputDir=..\dist
OutputBaseFilename=QRTransfer_Installer
Compression=lzma
SolidCompression=yes

[Files]
Source: "..\dist\QRTransfer\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\QR Transfer"; Filename: "{app}\QRTransfer.exe"
Name: "{autodesktop}\QR Transfer"; Filename: "{app}\QRTransfer.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Run]
Filename: "{app}\QRTransfer.exe"; Description: "{cm:LaunchProgram,QR Transfer}"; Flags: nowait postinstall skipifsilent
