<#
    Compila dist\ccb.exe con el compilador de C# que trae Windows (.NET Framework 4.5 o posterior).
    No descarga nada ni necesita Visual Studio.
#>
$ErrorActionPreference = 'Stop'
$raiz = Split-Path -Parent $MyInvocation.MyCommand.Path
$dist = Join-Path $raiz 'dist'
New-Item -ItemType Directory -Force -Path $dist | Out-Null

$csc = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
if (-not (Test-Path -LiteralPath $csc)) { $csc = Join-Path $env:WINDIR 'Microsoft.NET\Framework\v4.0.30319\csc.exe' }
if (-not (Test-Path -LiteralPath $csc)) { throw 'No se encontró csc.exe de .NET Framework 4.' }

$exe = Join-Path $dist 'ccb.exe'
& $csc /nologo /target:exe /platform:anycpu /optimize+ "/out:$exe" /reference:System.Core.dll (Join-Path $raiz 'src\Ccb.cs')
if ($LASTEXITCODE -ne 0) { throw "La compilación falló (código $LASTEXITCODE)." }
Copy-Item -LiteralPath (Join-Path $raiz 'web\Restaurar_CCB.html') -Destination $dist -Force
Write-Host "Listo: $exe ($([Math]::Round((Get-Item $exe).Length / 1KB)) KB) y dist\Restaurar_CCB.html"
