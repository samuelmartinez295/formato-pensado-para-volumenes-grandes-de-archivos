<#
    Compara CCB con los formatos que trae Windows (tar.exe: zstd, xz, gzip y zip) en tamaño,
    tiempo de compresión y tiempo de extracción. Escribe la tabla en pruebas\RESULTADOS.md.

    Uso: .\pruebas\Comparar.ps1 [-Reales 'C:\Program Files\Git', ...]
    Las carpetas reales solo se leen. Los datos sintéticos se generan siempre igual (semilla fija).
#>
param(
    [string[]]$Reales = @('C:\Program Files\Git', 'C:\Windows\Microsoft.NET\Framework64\v4.0.30319'),
    [string]$Trabajo = (Join-Path $env:TEMP ('ccb-comparar-' + [guid]::NewGuid().ToString('N').Substring(0, 8)))
)
$ErrorActionPreference = 'Stop'
$raiz = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$ccb = Join-Path $raiz 'dist\ccb.exe'
$tar = Join-Path $env:SystemRoot 'System32\tar.exe'
if (-not (Test-Path -LiteralPath $ccb)) { throw 'Falta dist\ccb.exe: ejecuta antes .\Compilar.ps1' }
$hilos = [Environment]::ProcessorCount

# ---------------------------------------------------------------- datos sintéticos
function New-Sintetico([string]$Dir, [bool]$ConVersiones) {
    $rnd = New-Object Random 2026
    New-Item -ItemType Directory -Force "$Dir\Documentos", "$Dir\Fotos", "$Dir\Registros" | Out-Null
    $sb = New-Object Text.StringBuilder
    for ($i = 0; $i -lt 120000; $i++) { [void]$sb.AppendLine("$i;cliente $($i % 7919);importe $($i * 37 % 100003),$($i % 100) EUR;estado $(@('pagado','pendiente','devuelto')[$i % 3])") }
    $csv = $sb.ToString()
    [IO.File]::WriteAllText("$Dir\Documentos\facturas.csv", $csv, [Text.Encoding]::UTF8)
    $sb.Clear() | Out-Null
    for ($i = 0; $i -lt 90000; $i++) { [void]$sb.AppendLine("2026-12-$('{0:D2}' -f (1 + $i % 28)) 10:$('{0:D2}' -f ($i % 60)):00 INFO servicio[$($i % 13)] petición $i atendida en $($i * 13 % 997) ms") }
    [IO.File]::WriteAllText("$Dir\Registros\servicio.log", $sb.ToString(), [Text.Encoding]::UTF8)
    $bin = New-Object byte[] (20MB); $rnd.NextBytes($bin); [IO.File]::WriteAllBytes("$Dir\Documentos\base.bin", $bin)
    for ($k = 1; $k -le 4; $k++) { $j = New-Object byte[] (3MB); $rnd.NextBytes($j); [IO.File]::WriteAllBytes("$Dir\Fotos\IMG_$k.jpg", $j) }
    if ($ConVersiones) {
        # Lo típico de una carpeta real: copias de seguridad manuales, versiones y fotos repetidas
        Copy-Item "$Dir\Documentos" "$Dir\Documentos (copia)" -Recurse
        [IO.File]::WriteAllText("$Dir\Documentos\facturas_v2.csv", "cabecera nueva;columna extra`r`n" + $csv, [Text.Encoding]::UTF8)
        [IO.File]::WriteAllBytes("$Dir\Documentos\base_v2.bin", [byte[]]((New-Object byte[] 4096) + $bin))
        New-Item -ItemType Directory -Force "$Dir\Móvil" | Out-Null
        Copy-Item "$Dir\Fotos\*" "$Dir\Móvil"
    }
}

$conjuntos = New-Object System.Collections.ArrayList
$s1 = Join-Path $Trabajo 'datos\unicos'; New-Sintetico $s1 $false
[void]$conjuntos.Add(@{ Nombre = 'Sintético: archivos únicos'; Ruta = $s1; Desc = 'CSV y registro de texto, binario aleatorio y fotos (sin repeticiones)' })
$s2 = Join-Path $Trabajo 'datos\versiones'; New-Sintetico $s2 $true
[void]$conjuntos.Add(@{ Nombre = 'Sintético: con copias y versiones'; Ruta = $s2; Desc = 'lo anterior + una copia de la carpeta, versiones con cambios al principio y fotos repetidas' })
foreach ($r in $Reales) { if (Test-Path -LiteralPath $r) { [void]$conjuntos.Add(@{ Nombre = "Real: $r"; Ruta = $r; Desc = 'carpeta del sistema, solo lectura' }) } }

# ---------------------------------------------------------------- formatos
$formatos = @(
    @{ Nombre = 'CCB normal';  Ext = '';          Ccb = 'normal' }
    @{ Nombre = 'CCB rápido';  Ext = '';          Ccb = 'rapido' }
    @{ Nombre = 'tar.zst -3';  Ext = '.tar.zst';  Tar = @('--zstd', '--options', "zstd:compression-level=3,zstd:threads=$hilos") }
    @{ Nombre = 'tar.zst -9';  Ext = '.tar.zst';  Tar = @('--zstd', '--options', "zstd:compression-level=9,zstd:threads=$hilos") }
    @{ Nombre = 'tar.zst -19'; Ext = '.tar.zst';  Tar = @('--zstd', '--options', "zstd:compression-level=19,zstd:threads=$hilos") }
    @{ Nombre = 'tar.xz -6';   Ext = '.tar.xz';   Tar = @('-J', '--options', "xz:compression-level=6,xz:threads=$hilos") }
    @{ Nombre = 'tar.gz -6';   Ext = '.tar.gz';   Tar = @('-z', '--options', 'gzip:compression-level=6') }
    @{ Nombre = 'zip -6';      Ext = '.zip';      Tar = @('--format', 'zip', '--options', 'zip:compression-level=6') }
)

function Argumentos([string[]]$a) { ($a | ForEach-Object { if ($_ -match '[\s"]') { '"' + ($_ -replace '"', '\"') + '"' } else { $_ } }) -join ' ' }
function Ejecutar([string]$Exe, [string[]]$A) {
    # Proceso directo: Start-Process -Wait solo comprueba una vez por segundo y redondea los tiempos
    $si = New-Object Diagnostics.ProcessStartInfo $Exe, (Argumentos $A)
    $si.UseShellExecute = $false; $si.CreateNoWindow = $true
    $si.RedirectStandardOutput = $true; $si.RedirectStandardError = $true
    $sw = [Diagnostics.Stopwatch]::StartNew()
    $p = [Diagnostics.Process]::Start($si)
    $err = $p.StandardError.ReadToEndAsync()
    $null = $p.StandardOutput.ReadToEnd()
    $p.WaitForExit(); $sw.Stop(); $null = $err.Result
    @{ Rc = $p.ExitCode; Seg = $sw.Elapsed.TotalSeconds }
}
function Fmt([double]$b) { if ($b -ge 1GB) { '{0:N2} GB' -f ($b / 1GB) } elseif ($b -ge 1MB) { '{0:N1} MB' -f ($b / 1MB) } else { '{0:N0} KB' -f ($b / 1KB) } }

$filas = New-Object System.Collections.ArrayList
foreach ($c in $conjuntos) {
    $m = Get-ChildItem -LiteralPath $c.Ruta -Recurse -File -Force -ErrorAction SilentlyContinue | Measure-Object Length -Sum
    $c.Bytes = [int64]$m.Sum; $c.Archivos = $m.Count
    Write-Host "== $($c.Nombre): $($c.Archivos) archivos, $(Fmt $c.Bytes)"
    $padre = Split-Path -Parent $c.Ruta; $hoja = Split-Path -Leaf $c.Ruta
    foreach ($f in $formatos) {
        $sal = Join-Path $Trabajo 'salida'; $ext = Join-Path $Trabajo 'extraido'
        Remove-Item $sal, $ext -Recurse -Force -ErrorAction SilentlyContinue
        New-Item -ItemType Directory -Force $sal, $ext | Out-Null
        if ($f.Ccb) {
            $base = Join-Path $sal 'copia'
            $cr = Ejecutar $ccb @('crear', $base, '--nivel', $f.Ccb, '-C', $padre, $hoja)
            $tam = (Get-ChildItem $sal -File | Measure-Object Length -Sum).Sum
            $ex = Ejecutar $ccb @('extraer', "$base.ccbx", $ext)
        } else {
            $arch = Join-Path $sal ('copia' + $f.Ext)
            $cr = Ejecutar $tar (@('-c') + $f.Tar + @('-f', $arch, '-C', $padre, $hoja))
            $tam = if (Test-Path $arch) { (Get-Item $arch).Length } else { 0 }
            $ex = Ejecutar $tar @('-x', '-f', $arch, '-C', $ext)
        }
        $ok = $cr.Rc -in 0, 2 -and $ex.Rc -in 0, 2 -and $tam -gt 0
        $fila = [pscustomobject]@{
            Conjunto = $c.Nombre; Formato = $f.Nombre; Tamano = [int64]$tam
            Ahorro = if ($c.Bytes) { 100 - 100 * $tam / $c.Bytes } else { 0 }
            Comprimir = $cr.Seg; Extraer = $ex.Seg; Ok = $ok; Rc = "$($cr.Rc)/$($ex.Rc)"
        }
        [void]$filas.Add($fila)
        Write-Host ('   {0,-12} {1,10}  {2,6:N1} %  comprimir {3,6:N1} s  extraer {4,6:N1} s {5}' -f $f.Nombre, (Fmt $tam), $fila.Ahorro, $cr.Seg, $ex.Seg, $(if ($ok) { '' } else { "FALLO ($($fila.Rc))" }))
    }
}

# ---------------------------------------------------------------- informe
$cpu = (Get-CimInstance Win32_Processor | Select-Object -First 1).Name.Trim()
$md = New-Object Text.StringBuilder
[void]$md.AppendLine('# Resultados de la comparativa')
[void]$md.AppendLine()
[void]$md.AppendLine("Medido el $(Get-Date -Format 'yyyy-MM-dd') en $cpu ($hilos hilos), Windows $([Environment]::OSVersion.Version), con ``tar.exe`` de Windows ($((& $tar --version | Select-Object -First 1))).")
[void]$md.AppendLine('Los tiempos incluyen leer y escribir en disco; son orientativos (una sola pasada). Se genera con `pruebas\Comparar.ps1`.')
foreach ($c in $conjuntos) {
    [void]$md.AppendLine()
    [void]$md.AppendLine("## $($c.Nombre)")
    [void]$md.AppendLine()
    [void]$md.AppendLine("$($c.Archivos) archivos, $(Fmt $c.Bytes): $($c.Desc).")
    [void]$md.AppendLine()
    [void]$md.AppendLine('| Formato | Tamaño | Ahorro | Comprimir | Extraer |')
    [void]$md.AppendLine('|---|---:|---:|---:|---:|')
    $mejor = ($filas | Where-Object { $_.Conjunto -eq $c.Nombre -and $_.Ok } | Sort-Object Tamano | Select-Object -First 1).Formato
    foreach ($f in ($filas | Where-Object Conjunto -eq $c.Nombre)) {
        $n = if ($f.Formato -eq $mejor) { "**$($f.Formato)**" } else { $f.Formato }
        if (-not $f.Ok) { [void]$md.AppendLine("| $n | falló (código $($f.Rc)) | | | |"); continue }
        [void]$md.AppendLine(('| {0} | {1} | {2:N1} % | {3:N1} s | {4:N1} s |' -f $n, (Fmt $f.Tamano), $f.Ahorro, $f.Comprimir, $f.Extraer))
    }
}
$destino = Join-Path $raiz 'pruebas\RESULTADOS.md'
[IO.File]::WriteAllText($destino, $md.ToString(), (New-Object Text.UTF8Encoding $false))
Remove-Item -LiteralPath $Trabajo -Recurse -Force -ErrorAction SilentlyContinue
Write-Host "Informe: $destino"
