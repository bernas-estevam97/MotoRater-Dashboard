; MotoRater Dashboard installer (Inno Setup 6).
; Build: open this file in Inno Setup and press Compile (Ctrl+F9), or run
;   "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer\MotoRater.iss
; Output: installer\Output\MotoRater-Setup.exe
;
; Installs per user (no admin) into %LOCALAPPDATA%\Programs\MotoRater, so Updater.bat
; and pip can write there. The installer ships only the app code; the first launch
; downloads the portable Python and the libraries (Launch_Dashboard.bat /setup).

#define AppName "MotoRater Dashboard"
#define AppVersion "1.0"
#define AppPublisher "Bernardo Estevam"

[Setup]
; Keep AppId the same in every release, so a new installer upgrades the old install.
AppId={{391898FF-14B4-4C29-8349-4D70F014CDA6}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
SourceDir=..
OutputDir=installer\Output
OutputBaseFilename=MotoRater-Setup
SetupIconFile=motorater.ico
UninstallDisplayIcon={app}\motorater.ico
PrivilegesRequired=lowest
DefaultDirName={autopf}\MotoRater
DisableProgramGroupPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
LicenseFile=LICENSE
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
; Everything in the repo except dev environments, caches, lab data and dev-only files.
Source: "*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion; \
  Excludes: ".*,venv,python_env,__pycache__,installer,docs\superpowers,*.xlsx,*.xls,*.csv,*.parquet,*.h5,*.hdf5,*.zip,*.log,motorater.png,PROJECT_STATE.md,Launch_Dashboard.command"

[Icons]
; AppUserModelID must match APP_ID in desktop.py, so the pinned taskbar icon and the window group together.
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\Launch_Desktop.bat"; WorkingDir: "{app}"; \
  IconFilename: "{app}\motorater.ico"; AppUserModelID: "MotoRater.Dashboard"
Name: "{autoprograms}\Update {#AppName}"; Filename: "{app}\Updater.bat"; WorkingDir: "{app}"; \
  IconFilename: "{app}\motorater.ico"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\Launch_Desktop.bat"; WorkingDir: "{app}"; \
  IconFilename: "{app}\motorater.ico"; AppUserModelID: "MotoRater.Dashboard"; Tasks: desktopicon

[Run]
Filename: "{app}\Launch_Desktop.bat"; WorkingDir: "{app}"; Description: "Launch {#AppName} (first start installs Python, needs internet)"; \
  Flags: postinstall nowait shellexec skipifsilent

[UninstallDelete]
; Python, libraries and update files are created after install; remove them too.
Type: filesandordirs; Name: "{app}"
