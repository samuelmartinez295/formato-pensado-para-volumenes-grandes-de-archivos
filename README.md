# Formato CCB (experimental)(vibecodeado con claude code)
**(pls realizar pruebas pensado para compresion de copias de seguridad, peliculas y demas archivos de volumenes grandes )**

**CCB** (Copia por fragmentos) es un formato de copia de seguridad que:

- **corta los archivos en fragmentos según su contenido** y guarda una sola vez los fragmentos repetidos, aunque estén en archivos distintos, renombrados o desplazados;
- **comprime según el tipo de archivo**: cada fragmento lleva una cabecera fija de 16 bytes con el tipo (16 bits), y las fotos, el vídeo o los `.zip` se guardan sin recomprimir;
- **se reparte en partes independientes** (`.001.ccb`, `.002.ccb`…). Si una se daña o se pierde, se recupera todo lo demás. Gracias a la **receta** del índice, un daño dentro de una parte solo afecta a los archivos cuyos datos estaban en la zona dañada;
- **agrupa los archivos pequeños** en paquetes sólidos de hasta 256 KiB, que se comprimen juntos (versión 2 del formato);
- **se restaura con un navegador**, sin instalar nada y sin conexión, con `Restaurar_CCB.html`.

> Estado: **experimental (versiones 1 y 2)**. Funciona y tiene pruebas automáticas, pero no tiene otras implementaciones ni años de uso. No lo uses como única copia de datos importantes.

**Autoría:** idea original y diseño de Samuel ([samuelmartinez295](https://github.com/samuelmartinez295)), desarrollado con *vibe coding* junto a Claude, de Anthropic. Ver [AUTORES.md](AUTORES.md).

## Instalar

Tan sencillo como WinRAR. **[Instrucciones paso a paso](INSTALAR.md)**.

- **Windows:** descarga `CCB-Instalador-X.Y.Z.exe` de [Releases](../../releases/latest), dale doble clic y pulsa **Siguiente**. Sin permisos de administrador. Después: botón derecho sobre una carpeta → **Comprimir con CCB**; doble clic en la copia `.ccbx` → se extrae al lado.
- **Linux y macOS:** descarga `ccb-<sistema>.tar.gz` de [Releases](../../releases/latest) y ejecuta `sh ccb/instalar.sh`.
- **Sin descargar nada (Windows):** descarga el código y dale doble clic a `instalador\Instalar.cmd`; compila e instala con lo que trae Windows.

## Documentación

| Documento | Para qué |
|---|---|
| [INSTALAR.md](INSTALAR.md) | Instalar en Windows, Linux o macOS, paso a paso |
| [docs/GUIA_DE_USO.md](docs/GUIA_DE_USO.md) | Instalar, crear, comprobar y restaurar copias, con todas las opciones |
| [docs/ARQUITECTURA.md](docs/ARQUITECTURA.md) | Cómo está organizado el código y cómo fluyen los datos |
| [docs/ESPECIFICACION.md](docs/ESPECIFICACION.md) | Especificación formal del formato |
| [docs/CCB_ESPECIFICACION_Y_LOGICA.txt](docs/CCB_ESPECIFICACION_Y_LOGICA.txt) | Especificación y lógica completas en texto plano |
| [docs/ANALISIS_COMPARATIVA.md](docs/ANALISIS_COMPARATIVA.md) | Medidas frente a otros formatos y mejoras |
| [docs/README.md](docs/README.md) | Índice de toda la documentación y orden de lectura |
| [CHANGELOG.md](CHANGELOG.md) · [CONTRIBUIR.md](CONTRIBUIR.md) | Cambios y cómo colaborar |

## Comparativa

| Conjunto | CCB | tar.zst -19 | tar.xz -6 | ZIP |
|---|---:|---:|---:|---:|
| Carpeta con copias y versiones (110 MB) | **34,9 MB** | 85,5 MB | 85,1 MB | 88,0 MB |
| Archivos únicos (45 MB) | 33,8 MB | 33,0 MB | **32,7 MB** | 33,8 MB |
| `C:\Program Files\Git` (445 MB) | 126,0 MB | 91,7 MB | **89,6 MB** | 178,5 MB |
| .NET Framework 4 (212 MB) | 75,7 MB | 57,6 MB | **52,8 MB** | 75,9 MB |

CCB gana claramente cuando hay archivos repetidos o versiones, aunque estén desplazadas. Sin repeticiones queda al nivel de ZIP y por detrás de zstd y xz. Al extraer muchos archivos pequeños es más lento que `tar`.

Medidas automáticas en Linux frente a 10 formatos (incluido `tar.zst --long`, que con copias y versiones ocupa un 14 % menos que CCB pero tarda 23 veces más), con integridad y recuperación tras daños: [docs/ANALISIS_COMPARATIVA.md](docs/ANALISIS_COMPARATIVA.md).

Detalle: [docs/COMPARATIVA.md](docs/COMPARATIVA.md) (características frente a tar+zstd, xz, ZIP, 7z, WIM, restic, Borg, Kopia y ZPAQ) y [pruebas/RESULTADOS.md](pruebas/RESULTADOS.md) (medidas).

## Contenido

| Ruta | Qué es |
|---|---|
| [docs/ESPECIFICACION.md](docs/ESPECIFICACION.md) | Especificación completa del formato (versiones 1 y 2) |
| [docs/CCB_ESPECIFICACION_Y_LOGICA.txt](docs/CCB_ESPECIFICACION_Y_LOGICA.txt) | Especificación y lógica completas en texto plano: estructuras byte a byte, algoritmos y el porqué de cada decisión |
| [docs/COMPARATIVA.md](docs/COMPARATIVA.md) | Comparativa con otros formatos y mejoras previstas |
| [src/Ccb.cs](src/Ccb.cs) | `ccb.exe`: crear, extraer, verificar y listar (C# 5, .NET Framework 4.5+) |
| [web/Restaurar_CCB.html](web/Restaurar_CCB.html) | Restaurador para el navegador, en un solo archivo y sin conexión |
| [Compilar.ps1](Compilar.ps1) | Compila `dist\ccb.exe` con el compilador que trae Windows |
| [src/ccb.csproj](src/ccb.csproj) | Compila `ccb` para Linux, macOS o Windows con el SDK de .NET 8+ |
| [pruebas/Probar.ps1](pruebas/Probar.ps1) | Pruebas automáticas (ida y vuelta, daños, rutas peligrosas…) |
| [pruebas/Comparar.ps1](pruebas/Comparar.ps1) | Mide CCB frente a los formatos de `tar.exe` |
| [pruebas/comparativa/](pruebas/comparativa/README.md) | Comparativa automática multiplataforma (Python): 13 formatos, integridad, memoria y recuperación tras daños, con pruebas e informe |
| [.github/workflows/pruebas.yml](.github/workflows/pruebas.yml) | CI: pruebas en Windows y Linux y comparativa en cada cambio |
| [instalador/](instalador/) | Instalador de Windows (Inno Setup), `Instalar.cmd` sin descargas e `instalar.sh` para Linux y macOS |
| [.github/workflows/publicar.yml](.github/workflows/publicar.yml) | Compila y prueba los instaladores y, con una etiqueta `vX.Y.Z`, los publica en Releases |

## Compilar y probar

Solo hace falta Windows 10 u 11. No se descarga nada.

```powershell
powershell -ExecutionPolicy Bypass -File .\Compilar.ps1
powershell -ExecutionPolicy Bypass -File .\pruebas\Probar.ps1
powershell -ExecutionPolicy Bypass -File .\pruebas\Comparar.ps1
```

En Linux o macOS (o en Windows con el SDK de .NET 8+ y Python 3.10+):

```bash
dotnet build src/ccb.csproj -c Release -o dist
python -m unittest discover -s pruebas/comparativa -v
python pruebas/comparativa/comparar.py --rapido     # o sin --rapido para la comparativa completa
```

## Uso

```powershell
# Lo más sencillo: comprimir una carpeta (crea Fotos.ccbx y Fotos.001.ccb al lado) y extraerla al lado
ccb comprimir D:\Fotos
ccb extraer D:\Fotos.ccbx

# Crear una copia de dos carpetas (partes de 4000 MB por defecto)
dist\ccb.exe crear D:\Copias\Trabajo --excluir *.tmp -C C:\Users\Yo Documentos -C C:\Users\Yo Imágenes

# Ver el contenido, comprobarla y restaurarla (vale cualquier parte o el índice .ccbx)
dist\ccb.exe listar D:\Copias\Trabajo.ccbx
dist\ccb.exe verificar D:\Copias\Trabajo.ccbx
dist\ccb.exe extraer D:\Copias\Trabajo.ccbx D:\Restaurado --no-sobrescribir

# Restaurar solo algunos archivos
dist\ccb.exe extraer D:\Copias\Trabajo.ccbx D:\Restaurado --solo "Documentos/*.xlsx"
```

Opciones de `crear`: `--nivel rapido|normal|maximo`, `--parte MB` (por defecto 4000, mínimo 8; `0` = una sola parte sin límite), `--sin-solido` (no agrupar archivos pequeños en paquetes; la copia queda en versión 1), `--hilos N`, `--desde "aaaa-MM-dd HH:mm:ss"` (solo archivos modificados después, para copias incrementales) y `--excluir patrón`, que se puede repetir.

La salida es una línea por evento (`A` archivo guardado, `D` carpeta, `X` restaurado, `PARTE`, `AVISO`, `ERROR` y `RESUMEN`), pensada para que otro programa pueda leerla. Código de salida: 0 correcto, 2 terminado con avisos, 1 error.

### Restaurar desde el navegador

1. Abre `Restaurar_CCB.html` en Edge o Chrome. Funciona desde el disco, sin servidor.
2. Arrastra las partes `.ccb` y el índice `.ccbx`. El orden y los nombres dan igual: cada parte lleva su número dentro.
3. Elige los archivos y pulsa **Restaurar en una carpeta…**.

La página tiene bloqueada cualquier conexión de red (política de seguridad `default-src 'none'`), así que los archivos no salen del equipo. Firefox y Safari no pueden escribir en una carpeta: en ellos los archivos se descargan uno a uno. Desde el navegador no se conservan las fechas de modificación.

## Limitaciones

- Solo comprime con Deflate. Con archivos únicos, zstd y xz ocupan menos.
- Los repetidos se buscan dentro de cada copia, no entre copias distintas.
- No cifra.
- Con muchos archivos pequeños ocupa menos que ZIP, pero 2–3,5 veces más que `tar.xz`, y extraerlos es más lento que con `tar`. Con archivos grandes, la extracción en paralelo llega a unos 270 MB/s (zstd: 400 MB/s).
- Las partes son de 4000 MB por defecto, así que cada una cabe en un USB con FAT32. Con `--parte 0` se escribe una sola parte sin límite. Ver [copias de más de 10 GB](docs/ANALISIS_COMPARATIVA.md#copias-de-más-de-10-gb).
- `ccb.exe` compilado con `Compilar.ps1` es para Windows; con `dotnet build src/ccb.csproj` funciona también en Linux y macOS (sin conservar los atributos de Windows). El restaurador del navegador funciona en cualquier sistema.

## Licencia

[MIT](LICENSE): puedes usar, copiar, modificar y distribuir CCB libremente, también con fines comerciales, siempre que conserves el aviso de copyright y autoría del archivo `LICENSE`. Si lo usas en otro proyecto, menciona que la idea original es de Samuel (samuelmartinez295) y que se desarrolló con Claude ([AUTORES.md](AUTORES.md)).
