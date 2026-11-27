#ifndef AppVersion
  #define AppVersion "2.27.0-alpha.1"
#endif
#ifndef AppSource
  #define AppSource "..\dist\ReliefStudio"
#endif
[Setup]
AppId={{F0A29E50-71DD-4D8A-B6CF-CE644C054AC0}
AppName=Relief Studio Community
AppVersion={#AppVersion}
VersionInfoVersion=2.27.0.1
SetupIconFile=..\assets\relief-studio.ico
AppPublisher=Will Radford
LicenseFile=..\LICENSE
AppSupportURL=mailto:radford.will@gmail.com
DefaultDirName={localappdata}\Programs\Relief Studio Live
DefaultGroupName=Relief Studio Community
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.22000
ChangesAssociations=yes
UninstallDisplayIcon={app}\ReliefStudio.exe
OutputDir=..\release
OutputBaseFilename=ReliefStudio-{#AppVersion}-Windows11-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
[Tasks]
Name: fileassoc; Description: "Open .relief project files with Relief Studio Community"; Flags: unchecked
Name: desktopicon; Description: "Create a desktop shortcut"; Flags: unchecked
[Files]
Source: "{#AppSource}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs; Excludes: "preferences.json,startup-error.txt,smoke-test.txt"
[Icons]
Name: "{group}\Relief Studio Community"; Filename: "{app}\ReliefStudio.exe"
Name: "{autodesktop}\Relief Studio Community"; Filename: "{app}\ReliefStudio.exe"; Tasks: desktopicon
[Registry]
Root: HKCU; Subkey: "Software\Classes\ReliefStudio.Live.Project"; ValueType: string; ValueData: "Relief Studio project"; Tasks: fileassoc
Root: HKCU; Subkey: "Software\Classes\ReliefStudio.Live.Project\DefaultIcon"; ValueType: string; ValueData: """{app}\ReliefStudio.exe"",0"; Tasks: fileassoc
Root: HKCU; Subkey: "Software\Classes\ReliefStudio.Live.Project\shell\open\command"; ValueType: string; ValueData: """{app}\ReliefStudio.exe"" ""%1"""; Tasks: fileassoc
Root: HKCU; Subkey: "Software\Classes\.relief\OpenWithProgids"; ValueType: string; ValueName: "ReliefStudio.Live.Project"; ValueData: ""; Tasks: fileassoc
Root: HKCU; Subkey: "Software\Classes\.relief"; ValueType: string; ValueData: "ReliefStudio.Live.Project"; Flags: createvalueifdoesntexist; Tasks: fileassoc
[Run]
Filename: "{app}\ReliefStudio.exe"; Description: "Launch Relief Studio"; Flags: nowait postinstall skipifsilent
[Code]
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Command, DefaultApp: String;
begin
  if CurUninstallStep = usUninstall then begin
    { Also cleans registration added later using File > Settings.
      Leave a registration pointing to a different copy of the app alone. }
    if RegQueryStringValue(HKCU, 'Software\Classes\ReliefStudio.Live.Project\shell\open\command', '', Command) then
      if CompareText(Command, ExpandConstant('"{app}\ReliefStudio.exe" "%1"')) = 0 then begin
        RegDeleteKeyIncludingSubkeys(HKCU, 'Software\Classes\ReliefStudio.Live.Project');
        RegDeleteValue(HKCU, 'Software\Classes\.relief\OpenWithProgids', 'ReliefStudio.Live.Project');
        if RegQueryStringValue(HKCU, 'Software\Classes\.relief', '', DefaultApp) then
          if DefaultApp = 'ReliefStudio.Live.Project' then
            RegDeleteValue(HKCU, 'Software\Classes\.relief', '');
      end;
  end;
end;
