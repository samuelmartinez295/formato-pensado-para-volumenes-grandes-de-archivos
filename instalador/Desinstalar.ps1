<#
    Desinstala CCB del usuario actual: quita el menú del botón derecho, las asociaciones de .ccb y .ccbx,
    la carpeta del PATH, los accesos del menú Inicio y los archivos instalados. Las copias .ccb no se tocan.
#>
param([switch]$Silencioso, [string]$Destino = (Join-Path $env:LOCALAPPDATA 'Programs\CCB'))
$ErrorActionPreference = 'Continue'
foreach ($k in @('Directory\shell\CCB.Comprimir', '*\shell\CCB.Comprimir', 'CCB.Copia')) {
    Remove-Item -LiteralPath "HKCU:\Software\Classes\$k" -Recurse -Force -ErrorAction SilentlyContinue
}
foreach ($ext in @('.ccb', '.ccbx')) {
    $k = "HKCU:\Software\Classes\$ext"
    if ((Get-ItemProperty -LiteralPath $k -ErrorAction SilentlyContinue).'(default)' -eq 'CCB.Copia') { Remove-Item -LiteralPath $k -Recurse -Force }
}
$path = [Environment]::GetEnvironmentVariable('Path', 'User')
if ($path) {
    $nuevo = ($path.Split(';') | Where-Object { $_ -and $_ -ne $Destino }) -join ';'
    [Environment]::SetEnvironmentVariable('Path', $nuevo, 'User')
}
Remove-Item -LiteralPath (Join-Path ([Environment]::GetFolderPath('Programs')) 'CCB') -Recurse -Force -ErrorAction SilentlyContinue
# El propio script puede estar dentro de $Destino: se borra la carpeta al final
Get-ChildItem -LiteralPath $Destino -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item -LiteralPath $Destino -Recurse -Force -ErrorAction SilentlyContinue
Write-Host 'CCB desinstalado. Tus copias .ccb y .ccbx no se han tocado.' -ForegroundColor Green
if (-not $Silencioso) { Read-Host 'Pulsa Intro para cerrar' | Out-Null }
