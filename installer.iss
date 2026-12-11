; Installateur de Bridge-Open-Claude (Inno Setup 6). Compile par build.ps1 :
;   ISCC.exe /DVersion=x.y.z installer.iss   ->  dist\BridgeOpenClaude-Setup-x.y.z.exe

#ifndef Version
  #define Version "0.0.0"
#endif
#define NomApp "Bridge-Open-Claude"
#define ExeServeur "bridge-open-claude.exe"
#define ExeConfig "bridge-open-claude-config.exe"

[Setup]
AppId={{6C1B7E52-3F0A-4D8E-9B47-2A5D1C8E0F31}
AppName={#NomApp}
AppVersion={#Version}
AppVerName={#NomApp} {#Version}
AppPublisher={#NomApp}
VersionInfoVersion={#Version}
; installation par utilisateur, sans droits administrateur, chemin stable pour opencode.json
PrivilegesRequired=lowest
DefaultDirName={localappdata}\Programs\BridgeOpenClaude
DisableDirPage=auto
DisableProgramGroupPage=yes
OutputDir=dist
OutputBaseFilename=BridgeOpenClaude-Setup-{#Version}
SetupIconFile=pont_claude\assets\app.ico
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayName={#NomApp}
UninstallDisplayIcon={app}\{#ExeConfig}
; le pont peut etre en cours d'utilisation par OpenCode : le Restart Manager le ferme
CloseApplications=force
RestartApplications=no

[Languages]
Name: "fr"; MessagesFile: "compiler:Languages\French.isl"

[Files]
; bridge.toml et l'historique des taches ne sont PAS livres : la fenetre de configuration
; cree bridge.toml pour CETTE machine.
Source: "dist\bridge-open-claude\*"; DestDir: "{app}"; Excludes: "bridge.toml,taches_claude\*"; \
    Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{autoprograms}\{#NomApp}\Configurer {#NomApp}"; Filename: "{app}\{#ExeConfig}"
Name: "{autoprograms}\{#NomApp}\Guide d'utilisation"; Filename: "{app}\docs\guide-utilisateur.html"
Name: "{autoprograms}\{#NomApp}\Dépannage"; Filename: "{app}\docs\depannage.html"
Name: "{autoprograms}\{#NomApp}\Réglages"; Filename: "{app}\docs\reglages.html"
Name: "{autoprograms}\{#NomApp}\Désinstaller {#NomApp}"; Filename: "{uninstallexe}"

[Run]
Filename: "{app}\{#ExeConfig}"; Description: "Configurer le pont maintenant (recommandé)"; \
    Flags: postinstall nowait skipifsilent

[Code]
var
  SupprimerDonnees: Boolean;

function InitializeUninstall(): Boolean;
begin
  SupprimerDonnees := False;
  if not UninstallSilent then
    SupprimerDonnees := MsgBox(
      'Le pont va être retiré de la configuration d''OpenCode et des fichiers AGENTS.md.' + #13#10#13#10 +
      'Supprimer aussi l''historique des tâches Claude et les réglages (bridge.toml) ?' + #13#10 +
      '(Non = les garder pour une réinstallation)',
      mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES;
  Result := True;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Code: Integer;
  Params: String;
begin
  if CurUninstallStep = usUninstall then
  begin
    // 1. retirer le pont d'OpenCode et les regles AGENTS.md (avant de supprimer l'exe)
    Params := '--desinstaller --silencieux';
    if SupprimerDonnees then
      Params := Params + ' --supprimer-donnees';
    Exec(ExpandConstant('{app}\{#ExeServeur}'), Params, ExpandConstant('{app}'),
         SW_HIDE, ewWaitUntilTerminated, Code);
    // 2. arreter les copies encore lancees (OpenCode, taches en cours) qui bloqueraient la suppression
    Exec(ExpandConstant('{sys}\taskkill.exe'), '/IM {#ExeServeur} /F /T', '', SW_HIDE,
         ewWaitUntilTerminated, Code);
  end;
  if (CurUninstallStep = usPostUninstall) and SupprimerDonnees then
    DelTree(ExpandConstant('{app}'), True, True, True);
end;
