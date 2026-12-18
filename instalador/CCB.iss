; Instalador de CCB para Windows (Inno Setup 6). Lo compila .github/workflows/publicar.yml:
;   iscc /DVersion=1.2.3 /DOrigen=..\dist instalador\CCB.iss
; Instala para el usuario actual (sin administrador), como WinRAR: menú del botón derecho,
; doble clic en las copias .ccbx/.ccb para extraerlas, PATH y accesos en el menú Inicio.
; Idea original y diseño: Samuel (samuelmartinez295), desarrollado con Claude (Anthropic). Licencia MIT.

#ifndef Version
  #define Version "0.0.0"
#endif
#ifndef Origen
  #define Origen "..\dist"
#endif

[Setup]
AppId={{6F4B3C2A-8D1E-4C7B-9A5F-2E0C1D3B4A59}
AppName=CCB
AppVersion={#Version}
AppVerName=CCB {#Version}
AppPublisher=Samuel (samuelmartinez295)
AppPublisherURL=https://github.com/samuelmartinez295/formato-pensado-para-volumenes-grandes-de-archivos
AppCopyright=Idea original de Samuel (samuelmartinez295), desarrollado con Claude. Licencia MIT.
DefaultDirName={autopf}\CCB
DefaultGroupName=CCB
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ChangesEnvironment=yes
ChangesAssociations=yes
LicenseFile=..\LICENSE
OutputDir=..\salida
OutputBaseFilename=CCB-Instalador-{#Version}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayName=CCB (copias por fragmentos)

[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "menu"; Description: "Añadir «Comprimir con CCB» y «Extraer aquí con CCB» al menú del botón derecho"
Name: "asociar"; Description: "Abrir las copias .ccbx y .ccb con CCB (doble clic = extraer aquí)"
Name: "path"; Description: "Poder usar la orden «ccb» en cualquier consola (añadir al PATH)"

[Files]
Source: "{#Origen}\ccb.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\web\Restaurar_CCB.html"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"
Source: "..\AUTORES.md"; DestDir: "{app}"
Source: "..\README.md"; DestDir: "{app}"
Source: "..\docs\GUIA_DE_USO.md"; DestDir: "{app}"
Source: "..\docs\CCB_ESPECIFICACION_Y_LOGICA.txt"; DestDir: "{app}"

[Icons]
Name: "{group}\Restaurar copia CCB (navegador)"; Filename: "{app}\Restaurar_CCB.html"
Name: "{group}\Consola de CCB"; Filename: "{cmd}"; Parameters: "/k ccb"; WorkingDir: "{%USERPROFILE}"
Name: "{group}\Guía de uso"; Filename: "{app}\GUIA_DE_USO.md"
Name: "{group}\Desinstalar CCB"; Filename: "{uninstallexe}"

[Registry]
; Menú del botón derecho sobre carpetas y archivos
Root: HKA; Subkey: "Software\Classes\Directory\shell\CCB.Comprimir"; ValueType: string; ValueData: "Comprimir con CCB"; Flags: uninsdeletekey; Tasks: menu
Root: HKA; Subkey: "Software\Classes\Directory\shell\CCB.Comprimir"; ValueType: string; ValueName: "Icon"; ValueData: """{app}\ccb.exe"""; Tasks: menu
Root: HKA; Subkey: "Software\Classes\Directory\shell\CCB.Comprimir\command"; ValueType: string; ValueData: """{app}\ccb.exe"" comprimir ""%1"" --pausa"; Tasks: menu
Root: HKA; Subkey: "Software\Classes\*\shell\CCB.Comprimir"; ValueType: string; ValueData: "Comprimir con CCB"; Flags: uninsdeletekey; Tasks: menu
Root: HKA; Subkey: "Software\Classes\*\shell\CCB.Comprimir"; ValueType: string; ValueName: "Icon"; ValueData: """{app}\ccb.exe"""; Tasks: menu
Root: HKA; Subkey: "Software\Classes\*\shell\CCB.Comprimir\command"; ValueType: string; ValueData: """{app}\ccb.exe"" comprimir ""%1"" --pausa"; Tasks: menu
; Copias .ccbx y .ccb
Root: HKA; Subkey: "Software\Classes\.ccbx"; ValueType: string; ValueData: "CCB.Copia"; Flags: uninsdeletevalue; Tasks: asociar
Root: HKA; Subkey: "Software\Classes\.ccb"; ValueType: string; ValueData: "CCB.Copia"; Flags: uninsdeletevalue; Tasks: asociar
Root: HKA; Subkey: "Software\Classes\CCB.Copia"; ValueType: string; ValueData: "Copia de seguridad CCB"; Flags: uninsdeletekey; Tasks: asociar
Root: HKA; Subkey: "Software\Classes\CCB.Copia\DefaultIcon"; ValueType: string; ValueData: """{app}\ccb.exe"",0"; Tasks: asociar
Root: HKA; Subkey: "Software\Classes\CCB.Copia\shell"; ValueType: string; ValueData: "extraer"; Tasks: asociar
Root: HKA; Subkey: "Software\Classes\CCB.Copia\shell\extraer"; ValueType: string; ValueData: "Extraer aquí con CCB"; Tasks: asociar
Root: HKA; Subkey: "Software\Classes\CCB.Copia\shell\extraer\command"; ValueType: string; ValueData: """{app}\ccb.exe"" extraer ""%1"" --pausa"; Tasks: asociar
Root: HKA; Subkey: "Software\Classes\CCB.Copia\shell\listar"; ValueType: string; ValueData: "Ver contenido (CCB)"; Tasks: asociar
Root: HKA; Subkey: "Software\Classes\CCB.Copia\shell\listar\command"; ValueType: string; ValueData: """{app}\ccb.exe"" listar ""%1"" --pausa"; Tasks: asociar
Root: HKA; Subkey: "Software\Classes\CCB.Copia\shell\verificar"; ValueType: string; ValueData: "Verificar copia (CCB)"; Tasks: asociar
Root: HKA; Subkey: "Software\Classes\CCB.Copia\shell\verificar\command"; ValueType: string; ValueData: """{app}\ccb.exe"" verificar ""%1"" --pausa"; Tasks: asociar

[Run]
Filename: "{app}\Restaurar_CCB.html"; Description: "Abrir el restaurador en el navegador"; Flags: postinstall shellexec skipifsilent unchecked

[Code]
// PATH: se añade {app} al instalar y se quita al desinstalar (HKCU, o HKLM si se instaló para todos)
function RaizEntorno(): Integer;
begin
  if IsAdminInstallMode then Result := HKEY_LOCAL_MACHINE else Result := HKEY_CURRENT_USER;
end;

function ClaveEntorno(): String;
begin
  if IsAdminInstallMode then Result := 'SYSTEM\CurrentControlSet\Control\Session Manager\Environment' else Result := 'Environment';
end;

procedure AnadirAlPath(Dir: String);
var Path: String;
begin
  if not RegQueryStringValue(RaizEntorno(), ClaveEntorno(), 'Path', Path) then Path := '';
  if Pos(';' + Uppercase(Dir) + ';', ';' + Uppercase(Path) + ';') > 0 then exit;
  if (Path <> '') and (Copy(Path, Length(Path), 1) <> ';') then Path := Path + ';';
  RegWriteExpandStringValue(RaizEntorno(), ClaveEntorno(), 'Path', Path + Dir);
end;

procedure QuitarDelPath(Dir: String);
var Path: String; P: Integer;
begin
  if not RegQueryStringValue(RaizEntorno(), ClaveEntorno(), 'Path', Path) then exit;
  Path := ';' + Path + ';';
  P := Pos(';' + Uppercase(Dir) + ';', Uppercase(Path));
  if P = 0 then exit;
  Delete(Path, P, Length(Dir) + 1);
  Path := Copy(Path, 2, Length(Path) - 2);
  RegWriteExpandStringValue(RaizEntorno(), ClaveEntorno(), 'Path', Path);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if (CurStep = ssPostInstall) and WizardIsTaskSelected('path') then AnadirAlPath(ExpandConstant('{app}'));
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then QuitarDelPath(ExpandConstant('{app}'));
end;
