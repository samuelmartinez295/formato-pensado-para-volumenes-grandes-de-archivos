<#
    Pruebas automáticas de ccb.exe: ida y vuelta idéntica, deduplicación, daños, partes perdidas,
    restauración parcial, no sobrescribir y rutas peligrosas.
    Uso: .\pruebas\Probar.ps1   (antes, .\Compilar.ps1). Devuelve 0 si todo pasa.
#>
param([string]$Trabajo = (Join-Path $env:TEMP ('ccb-pruebas-' + [guid]::NewGuid().ToString('N').Substring(0, 8))))
$ErrorActionPreference = 'Stop'
$raiz = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$ccb = Join-Path $raiz 'dist\ccb.exe'
if (-not (Test-Path -LiteralPath $ccb)) { throw 'Falta dist\ccb.exe: ejecuta antes .\Compilar.ps1' }
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$script:Fallos = 0

function Ccb { $s = @(& $ccb @args 2>&1 | ForEach-Object { "$_" }); @{ Rc = $LASTEXITCODE; Salida = $s; Resumen = [string]($s | Where-Object { $_ -like "RESUMEN *" } | Select-Object -Last 1) } }
function Comprobar([string]$Nombre, [bool]$Ok, [string]$Detalle = '') {
    if ($Ok) { Write-Host "PASA   $Nombre" -ForegroundColor Green }
    else { Write-Host "FALLA  $Nombre  $Detalle" -ForegroundColor Red; $script:Fallos++ }
}
function Huellas([string]$Dir) {
    # Ruta larga: en GitHub Actions %TEMP% es una ruta 8.3 (RUNNER~1) y FullName la devuelve larga
    $Dir = (Get-Item -LiteralPath $Dir).FullName
    Get-ChildItem -LiteralPath $Dir -Recurse -Force | ForEach-Object {
        $rel = $_.FullName.Substring($Dir.Length)
        if ($_.PSIsContainer) { "$rel/" }
        else { '{0} {1} {2} {3:yyyyMMddHHmmss}' -f $rel, (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash, ($_.Attributes -band 7), $_.LastWriteTime }
    } | Sort-Object
}

# ---------------------------------------------------------------- datos de prueba
$o = Join-Path $Trabajo 'origen\Datos'
New-Item -ItemType Directory -Force "$o\Documentos\Año 2026", "$o\Fotos", "$o\Copia de Documentos", "$o\Vacía", "$o\node_modules" | Out-Null
$rnd = New-Object Random 42
function Azar([int]$n) { $b = New-Object byte[] $n; $rnd.NextBytes($b); , $b }
$sb = New-Object Text.StringBuilder
for ($i = 0; $i -lt 150000; $i++) { [void]$sb.AppendLine("Línea $i; cliente=Peña; importe=$($i * 3 % 997),50 EUR; estado=pagado") }
[IO.File]::WriteAllText("$o\Documentos\Año 2026\facturas.csv", $sb.ToString(), [Text.Encoding]::UTF8)
$bin = Azar 20MB
[IO.File]::WriteAllBytes("$o\Documentos\cifrado.bin", $bin)
1..3 | ForEach-Object { [IO.File]::WriteAllBytes("$o\Fotos\IMG_000$_.jpg", (Azar 3MB)) }
Copy-Item "$o\Documentos\Año 2026\facturas.csv" "$o\Copia de Documentos\facturas (copia).csv"
Copy-Item "$o\Fotos\IMG_0001.jpg" "$o\Copia de Documentos\foto repetida ñandú.jpg"
[IO.File]::WriteAllBytes("$o\Copia de Documentos\cifrado_v2.bin", [byte[]]([Text.Encoding]::UTF8.GetBytes('CABECERA NUEVA') + $bin))
[IO.File]::WriteAllBytes("$o\vacío.txt", @())
[IO.File]::WriteAllText("$o\notas 📝.md", "# Notas`nHola")
[IO.File]::WriteAllText("$o\oculto.ini", 'x=1'); (Get-Item "$o\oculto.ini").Attributes = 'Hidden'
[IO.File]::WriteAllText("$o\leer.txt", 'solo lectura'); (Get-Item "$o\leer.txt").IsReadOnly = $true
[IO.File]::WriteAllText("$o\node_modules\paquete.js", 'excluido')
[IO.File]::WriteAllText("$o\temporal.tmp", 'excluido')
$copias = Join-Path $Trabajo 'copias'
$base = Join-Path $copias 'Prueba'

# ---------------------------------------------------------------- 1. ida y vuelta
$r = Ccb crear $base --parte 10 --excluir '*.tmp' --excluir node_modules -C (Join-Path $Trabajo 'origen') Datos
$resumen = ($r.Salida | Where-Object { $_ -like 'RESUMEN *' })
Comprobar 'crear: termina sin errores' ($r.Rc -eq 0) ($r.Salida -join ' | ')
Comprobar 'crear: divide en varias partes y escribe el índice' ((@(Get-ChildItem $copias -Filter *.ccb).Count -ge 3) -and (Test-Path "$base.ccbx"))
Comprobar 'crear: detecta fragmentos repetidos (incluido el archivo con texto insertado)' ($resumen -match 'duplicado=(\d+)' -and [int64]$Matches[1] -gt 25MB) $resumen
$r = Ccb verificar "$base.ccbx"
Comprobar 'verificar: copia intacta' ($r.Rc -eq 0) ($r.Salida -join ' | ')
$rest = Join-Path $Trabajo 'restaurado'
$r = Ccb extraer "$base.002.ccb" $rest
$a = Huellas (Join-Path $Trabajo 'origen') | Where-Object { $_ -notmatch 'node_modules|\.tmp ' }
$b = Huellas $rest
Comprobar 'extraer: contenido, atributos, fechas y carpetas vacías idénticos' ($r.Rc -eq 0 -and -not (Compare-Object $a $b)) ((Compare-Object $a $b | Out-String))
$r = Ccb listar "$base.001.ccb"
Comprobar 'listar: muestra los 12 archivos' ($r.Rc -eq 0 -and ($r.Resumen -match 'archivos=12'))

# ---------------------------------------------------------------- 2. restauración parcial y no sobrescribir
$uno = Join-Path $Trabajo 'parcial'
$r = Ccb extraer "$base.ccbx" $uno --solo '*.csv'
Comprobar 'extraer --solo: restaura solo los que coinciden' ($r.Rc -eq 0 -and @(Get-ChildItem $uno -Recurse -File).Count -eq 2)
$r = Ccb extraer "$base.ccbx" $uno --solo '*.csv' --no-sobrescribir
Comprobar 'extraer --no-sobrescribir: no toca los existentes' ($r.Rc -eq 0 -and ($r.Resumen -match 'restaurados=0 .*omitidos=2'))

# ---------------------------------------------------------------- 3. daños
$dan = Join-Path $Trabajo 'danada'
New-Item -ItemType Directory $dan | Out-Null
Copy-Item "$copias\*" $dan
$f = "$dan\Prueba.002.ccb"; $bytes = [IO.File]::ReadAllBytes($f); $bytes[[int]($bytes.Length / 2)] = $bytes[[int]($bytes.Length / 2)] -bxor 0xFF; [IO.File]::WriteAllBytes($f, $bytes)
$r = Ccb verificar "$dan\Prueba.001.ccb"
Comprobar 'byte alterado: se detecta y solo afecta a algunos archivos' ($r.Rc -eq 1 -and $r.Resumen -match 'correctos=(\d+)' -and [int]$Matches[1] -ge 8) ($r.Salida -join ' | ')
# --solo va directo a lo pedido: un daño en otro archivo no le afecta ni da avisos, y lo dañado se sigue detectando
$sd = Join-Path $Trabajo 'solo_danada'
$r = Ccb extraer "$dan\Prueba.ccbx" $sd --solo leer.txt
Comprobar 'extraer --solo: no lee los datos de otros archivos (dañados)' ($r.Rc -eq 0 -and [IO.File]::ReadAllText("$sd\Datos\leer.txt") -eq 'solo lectura' -and ($r.Salida -contains 'X Datos/leer.txt')) ($r.Salida -join ' | ')
$r = Ccb extraer "$dan\Prueba.ccbx" $sd --solo '*'
$t = Ccb extraer "$dan\Prueba.ccbx" (Join-Path $Trabajo 'todo_danada')
$n = [regex]::Match($t.Resumen, 'restaurados=(\d+) carpetas=(\d+) danados=(\d+)').Value
Comprobar 'extraer --solo con daños: mismo resultado que la lectura completa' ($r.Rc -eq 1 -and $n -and $r.Resumen.Contains($n) -and -not (Compare-Object (Huellas $sd | Where-Object { $_ -notmatch '\.incompleto ' }) (Huellas (Join-Path $Trabajo 'todo_danada') | Where-Object { $_ -notmatch '\.incompleto ' }))) ("$n / " + ($r.Salida -join ' | '))
Remove-Item "$dan\Prueba.003.ccb"
$rd = Join-Path $Trabajo 'rest_danada'
$r = Ccb extraer "$dan\Prueba.001.ccb" $rd
$perdidos = @($r.Salida | Where-Object { $_ -like '*perdido (estaba en una parte*' }).Count
Comprobar 'parte perdida con índice: nombra los archivos perdidos' ($r.Rc -eq 1 -and $perdidos -ge 1) ($r.Salida -join ' | ')
Comprobar 'parte perdida: el resto se restaura y lo dañado queda como .incompleto' ((Test-Path "$rd\Datos\leer.txt") -and @(Get-ChildItem $rd -Recurse -Filter *.incompleto).Count -ge 1)
Remove-Item "$dan\Prueba.ccbx"
$r = Ccb verificar "$dan\Prueba.001.ccb"
# Sin .ccbx se usa la copia de la receta de la última parte, así que se siguen sabiendo los nombres
$perdidos = @($r.Salida | Where-Object { $_ -like '*perdido (estaba en una parte*' }).Count
Comprobar 'parte perdida sin índice: la receta de la última parte nombra los perdidos' ($r.Rc -eq 1 -and ($r.Salida -match '^RECETA se usa la copia') -and $perdidos -ge 1) ($r.Salida -join ' | ')

# ---------------------------------------------------------------- 4. rutas peligrosas (copia creada a mano)
Add-Type -TypeDefinition 'public static class CrcPrueba { public static uint Calc(byte[] b) { uint c = 0xFFFFFFFF; foreach (byte x in b) { c ^= x; for (int k = 0; k < 8; k++) c = (c & 1) != 0 ? 0xEDB88320u ^ (c >> 1) : c >> 1; } return ~c; } }'
$ms = New-Object IO.MemoryStream; $w = New-Object IO.BinaryWriter($ms)
$w.Write([Text.Encoding]::ASCII.GetBytes('CCB1')); $w.Write([uint16]1); $w.Write([uint16]32); $w.Write([guid]::NewGuid().ToByteArray()); $w.Write([uint32]1); $w.Write([uint32]1)
function Registro([uint16]$Clase, [byte[]]$P) {
    $h = New-Object byte[] 16
    [BitConverter]::GetBytes($Clase).CopyTo($h, 0); [BitConverter]::GetBytes([uint32]$P.Length).CopyTo($h, 8)
    [BitConverter]::GetBytes([CrcPrueba]::Calc([byte[]]($h[0..11] + $P))).CopyTo($h, 12)
    $w.Write($h); $w.Write($P)
}
$sha = [Security.Cryptography.SHA256]::Create(); $id = 0
foreach ($ruta in '../fuera.txt', 'C:/Windows/malo.txt', 'ok/../../fuera2.txt', 'bien.txt') {
    $id++; $datos = [Text.Encoding]::UTF8.GetBytes("contenido de $ruta"); $rb = [Text.Encoding]::UTF8.GetBytes($ruta)
    $p = New-Object IO.MemoryStream; $bw = New-Object IO.BinaryWriter($p)
    $bw.Write([uint32]$id); $bw.Write([uint64]$datos.Length); $bw.Write([int64]0); $bw.Write([uint32]0); $bw.Write([uint16]$rb.Length); $bw.Write($rb)
    Registro 1 $p.ToArray()
    $p = New-Object IO.MemoryStream; $bw = New-Object IO.BinaryWriter($p)
    $bw.Write([uint32]$id); $bw.Write([uint64]0); $bw.Write([uint32]$datos.Length); $bw.Write($datos)
    Registro 2 $p.ToArray()
    Registro 4 ([byte[]]([BitConverter]::GetBytes([uint32]$id) + $sha.ComputeHash($sha.ComputeHash($datos))))
}
Registro 255 (New-Object byte[] 32)
$mal = Join-Path $Trabajo 'mal'; New-Item -ItemType Directory $mal | Out-Null
[IO.File]::WriteAllBytes("$mal\Mala.001.ccb", $ms.ToArray())
$md = Join-Path $mal 'destino'
$r = Ccb extraer "$mal\Mala.001.ccb" $md
$fuera = (Test-Path "$mal\fuera.txt") -or (Test-Path "$Trabajo\fuera.txt") -or (Test-Path "$Trabajo\fuera2.txt") -or (Test-Path 'C:\Windows\malo.txt')
Comprobar 'rutas peligrosas: se rechazan y no se escribe fuera del destino' (-not $fuera -and @($r.Salida | Where-Object { $_ -like '*ruta no válida*' }).Count -eq 3 -and (Test-Path "$md\bien.txt"))

# ---------------------------------------------------------------- 5. --solo con un índice de la revisión 1 (sin receta)
$viejo = Join-Path $Trabajo 'viejo'
New-Item -ItemType Directory $viejo | Out-Null
Copy-Item "$copias\*" $viejo
$x = [IO.File]::ReadAllBytes("$viejo\Prueba.ccbx")
$d = New-Object IO.Compression.DeflateStream((New-Object IO.MemoryStream(, [byte[]]$x[40..($x.Length - 1)])), [IO.Compression.CompressionMode]::Decompress)
$m = New-Object IO.MemoryStream; $d.CopyTo($m); $cuerpo = $m.ToArray()
$fin = 0; for ($i = 0; $i -lt [BitConverter]::ToUInt32($x, 28); $i++) { $fin += 33 + [BitConverter]::ToUInt16($cuerpo, $fin + 31) }   # tras la última entrada empieza RCT1
$m = New-Object IO.MemoryStream; $d = New-Object IO.Compression.DeflateStream($m, [IO.Compression.CompressionMode]::Compress, $true); $d.Write($cuerpo, 0, $fin); $d.Dispose(); $c = $m.ToArray()
[IO.File]::WriteAllBytes("$viejo\Prueba.ccbx", [byte[]]($x[0..31] + [BitConverter]::GetBytes([uint32]$c.Length) + [BitConverter]::GetBytes([CrcPrueba]::Calc($c)) + $c))
$rv = Join-Path $Trabajo 'rest_viejo'
$r = Ccb extraer "$viejo\Prueba.ccbx" $rv --solo '*'
Comprobar 'extraer --solo sin receta: contenido, atributos, fechas y carpetas idénticos' ($r.Rc -eq 0 -and $fin -lt $cuerpo.Length -and -not (Compare-Object $a (Huellas $rv))) ($r.Salida -join ' | ')

# ---------------------------------------------------------------- 6. --nivel maximo y tipos que no se comprimen
$nv = Join-Path $Trabajo 'niveles'
New-Item -ItemType Directory "$nv\o" | Out-Null
$texto = $sb.ToString().Substring(0, 2000000)
[IO.File]::WriteAllText("$nv\o\datos.csv", $texto); [IO.File]::WriteAllText("$nv\o\modelo.gguf", $texto)
$r = Ccb crear "$nv\n" --nivel normal -C "$nv\o" datos.csv
$m = Ccb crear "$nv\m" --nivel maximo -C "$nv\o" datos.csv
$tn = (Get-Item "$nv\n.001.ccb").Length; $tm = (Get-Item "$nv\m.001.ccb").Length
$nota = [bool]($m.Salida -like 'NOTA --nivel maximo*')
Comprobar '--nivel maximo: comprime más que normal, o avisa de que no puede' ($r.Rc -eq 0 -and $m.Rc -eq 0 -and -not ($r.Salida -like 'NOTA*') -and $(if ($nota) { [Math]::Abs($tm - $tn) -le 64 } else { $tm -lt $tn })) "normal=$tn maximo=$tm nota=$nota"
$r = Ccb crear "$nv\g" -C "$nv\o" modelo.gguf
$v = Ccb extraer "$nv\g.ccbx" "$nv\r"
Comprobar 'gguf: se guarda sin comprimir y se restaura idéntico' ($r.Rc -eq 0 -and $v.Rc -eq 0 -and (Get-Item "$nv\g.001.ccb").Length -gt 2000000 -and (Get-FileHash "$nv\r\modelo.gguf").Hash -eq (Get-FileHash "$nv\o\modelo.gguf").Hash) ($r.Salida -join ' | ')

Remove-Item -LiteralPath $Trabajo -Recurse -Force -ErrorAction SilentlyContinue
if ($script:Fallos) { Write-Host "`n$($script:Fallos) prueba(s) fallida(s)." -ForegroundColor Red; exit 1 }
Write-Host "`nTodas las pruebas pasan." -ForegroundColor Green
