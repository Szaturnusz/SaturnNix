#ifndef MyAppVersion
#define MyAppVersion "4.1.0"
#endif
[Setup]
AppId={{AA84C14E-0A35-4092-9687-2FCAAE2B0D93}
AppName=SaturnNix Audio Studio
AppVersion={#MyAppVersion}
AppPublisher=Szaturnusz
DefaultDirName={localappdata}\Programs\SaturnNix
DefaultGroupName=SaturnNix Audio Studio
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=dist
OutputBaseFilename=SaturnNix-Setup-{#MyAppVersion}
SetupIconFile=app_icon.ico
UninstallDisplayIcon={app}\SaturnNix.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "hungarian"; MessagesFile: "compiler:Languages\Hungarian.isl"
[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
[Files]
Source: "dist\SaturnNix\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\SaturnNix Audio Studio"; Filename: "{app}\SaturnNix.exe"
Name: "{autodesktop}\SaturnNix Audio Studio"; Filename: "{app}\SaturnNix.exe"; Tasks: desktopicon
[Run]
Filename: "{app}\SaturnNix.exe"; Description: "{cm:LaunchProgram,SaturnNix Audio Studio}"; Flags: nowait postinstall skipifsilent unchecked
[CustomMessages]
english.PrereqNote=SaturnNix requires FFmpeg and FFprobe on PATH, plus VLC Media Player. Please install these separately if missing.
hungarian.PrereqNote=A SaturnNix működéséhez szükséges az FFmpeg és FFprobe a PATH változóban, valamint a VLC Media Player. Ha hiányoznak, telepítsd őket külön.
[Code]
function InitializeSetup(): Boolean;
begin
  if not WizardSilent then MsgBox(ExpandConstant('{cm:PrereqNote}'), mbInformation, MB_OK);
  Result := True;
end;
