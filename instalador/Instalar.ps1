<#
    Instala CCB para el usuario actual, sin permisos de administrador y sin descargar nada:
      - copia ccb.exe y Restaurar_CCB.html en %LOCALAPPDATA%\Programs\CCB
      - añade esa carpeta al PATH del usuario (para usar «ccb» en cualquier consola)
      - añade al menú del botón derecho «Comprimir con CCB» (carpetas y archivos)
        y «Extraer aquí con CCB», «Ver contenido» y «Verificar» (copias .ccb y .ccbx)
      - crea accesos en el menú Inicio
    Si no hay un ccb.exe ya compilado, lo compila con el compilador que trae Windows (Compilar.ps1).
    Uso: doble clic en Instalar.cmd, o  powershell -ExecutionPolicy Bypass -File Instalar.ps1 [-Silencioso]
#>
param([switch]$Silencioso, [string]$Destino = (Join-Path $env:LOCALAPPDATA 'Programs\CCB'))
$ErrorActionPreference = 'Stop'
$aqui = Split-Path -Parent $MyInvocation.MyCommand.Path
$raiz = Split-Path -Parent $aqui

function Buscar([string]$nombre) {
    foreach ($d in @($aqui, (Join-Path $raiz 'dist'), $raiz, (Join-Path $raiz 'web'))) {
        $f = Join-Path $d $nombre
        if (Test-Path -LiteralPath $f) { return $f }
    }
    return $null
}

# 1. Programa: el que viene en el paquete o, si no hay, se compila
$exe = Buscar 'ccb.exe'
if (-not $exe) {
    $compilar = Join-Path $raiz 'Compilar.ps1'
    if (-not (Test-Path -LiteralPath $compilar)) { throw 'No se encontró ccb.exe ni Compilar.ps1 para compilarlo.' }
    Write-Host 'Compilando ccb.exe con el compilador de Windows...'
    & powershell -NoProfile -ExecutionPolicy Bypass -File $compilar
    if ($LASTEXITCODE -ne 0) { throw 'La compilación falló.' }
    $exe = Join-Path $raiz 'dist\ccb.exe'
}
$html = Buscar 'Restaurar_CCB.html'

# 2. Copiar archivos
New-Item -ItemType Directory -Force -Path $Destino | Out-Null
Copy-Item -LiteralPath $exe -Destination (Join-Path $Destino 'ccb.exe') -Force
if ($html) { Copy-Item -LiteralPath $html -Destination (Join-Path $Destino 'Restaurar_CCB.html') -Force }
foreach ($doc in @('LICENSE', 'AUTORES.md', 'README.md', 'docs\GUIA_DE_USO.md')) {
    $f = Buscar (Split-Path -Leaf $doc); if (-not $f) { $f = Join-Path $raiz $doc }
    if (Test-Path -LiteralPath $f) { Copy-Item -LiteralPath $f -Destination $Destino -Force }
}
Copy-Item -LiteralPath (Join-Path $aqui 'Desinstalar.ps1') -Destination $Destino -Force
$ccb = Join-Path $Destino 'ccb.exe'

# 3. PATH del usuario
$path = [Environment]::GetEnvironmentVariable('Path', 'User')
$partes = @(); if ($path) { $partes = $path.Split(';') | Where-Object { $_ } }
if ($partes -notcontains $Destino) {
    [Environment]::SetEnvironmentVariable('Path', (($partes + $Destino) -join ';'), 'User')
}

# 4. Menú del botón derecho (HKCU, no necesita administrador)
function Orden([string]$clave, [string]$texto, [string]$orden) {
    $k = "HKCU:\Software\Classes\$clave"
    New-Item -Path $k -Force | Out-Null
    Set-ItemProperty -LiteralPath $k -Name '(default)' -Value $texto
    Set-ItemProperty -LiteralPath $k -Name 'Icon' -Value "`"$ccb`""
    New-Item -Path "$k\command" -Force | Out-Null
    Set-ItemProperty -LiteralPath "$k\command" -Name '(default)' -Value $orden
}
$c = "`"$ccb`""
Orden 'Directory\shell\CCB.Comprimir' 'Comprimir con CCB' "$c comprimir `"%1`" --pausa"
Orden '*\shell\CCB.Comprimir' 'Comprimir con CCB' "$c comprimir `"%1`" --pausa"
foreach ($ext in @('.ccb', '.ccbx')) {
    New-Item -Path "HKCU:\Software\Classes\$ext" -Force | Out-Null
    Set-ItemProperty -LiteralPath "HKCU:\Software\Classes\$ext" -Name '(default)' -Value 'CCB.Copia'
}
New-Item -Path 'HKCU:\Software\Classes\CCB.Copia' -Force | Out-Null
Set-ItemProperty -LiteralPath 'HKCU:\Software\Classes\CCB.Copia' -Name '(default)' -Value 'Copia de seguridad CCB'
New-Item -Path 'HKCU:\Software\Classes\CCB.Copia\shell' -Force | Out-Null
Set-ItemProperty -LiteralPath 'HKCU:\Software\Classes\CCB.Copia\shell' -Name '(default)' -Value 'extraer'
Orden 'CCB.Copia\shell\extraer' 'Extraer aquí con CCB' "$c extraer `"%1`" --pausa"
Orden 'CCB.Copia\shell\listar' 'Ver contenido (CCB)' "$c listar `"%1`" --pausa"
Orden 'CCB.Copia\shell\verificar' 'Verificar copia (CCB)' "$c verificar `"%1`" --pausa"

# 5. Menú Inicio
$menu = Join-Path ([Environment]::GetFolderPath('Programs')) 'CCB'
New-Item -ItemType Directory -Force -Path $menu | Out-Null
$sh = New-Object -ComObject WScript.Shell
if ($html) {
    $l = $sh.CreateShortcut((Join-Path $menu 'Restaurar copia CCB (navegador).lnk'))
    $l.TargetPath = Join-Path $Destino 'Restaurar_CCB.html'; $l.Save()
}
$l = $sh.CreateShortcut((Join-Path $menu 'Consola de CCB.lnk'))
$l.TargetPath = "$env:WINDIR\System32\cmd.exe"; $l.Arguments = '/k ccb'; $l.WorkingDirectory = $env:USERPROFILE; $l.Save()
$l = $sh.CreateShortcut((Join-Path $menu 'Desinstalar CCB.lnk'))
$l.TargetPath = "$env:WINDIR\System32\WindowsPowerShell\v1.0\powershell.exe"
$l.Arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$(Join-Path $Destino 'Desinstalar.ps1')`""; $l.Save()

Write-Host ''
Write-Host "CCB instalado en $Destino" -ForegroundColor Green
Write-Host ' - Botón derecho sobre una carpeta o archivo: «Comprimir con CCB».'
Write-Host ' - Doble clic o botón derecho sobre una copia .ccbx o .ccb: «Extraer aquí con CCB».'
Write-Host ' - En una consola nueva: ccb comprimir, ccb extraer, ccb listar, ccb verificar.'
Write-Host ' - En Windows 11 las opciones están en «Mostrar más opciones» del menú del botón derecho.'
if (-not $Silencioso) { Read-Host 'Pulsa Intro para cerrar' | Out-Null }
