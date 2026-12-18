# Formato CCB (experimental, vibecodeado con Claude Code)

Este proyecto nació de una idea sencilla: si guardo diez versiones de la misma carpeta, o la misma película en dos sitios, ¿por qué la copia de seguridad tiene que ocupar diez veces más? CCB es mi intento de responder a eso. Es un formato de copia pensado para volúmenes grandes (copias de seguridad, películas, discos enteros) que guarda una sola vez lo que se repite y que se puede restaurar hasta desde el navegador.

Lo programé haciendo *vibe coding* con Claude, de Anthropic: yo puse la idea, los objetivos y las decisiones, y fuimos escribiendo juntos el código, las pruebas y la documentación.

> **Te pido una mano:** si tienes copias de seguridad, películas o carpetas grandes, pruébalo y cuéntame cómo te fue. Es experimental. Funciona y tiene pruebas automáticas, pero todavía no tiene años de uso, así que no lo uses como tu única copia de nada importante.

## Qué hace distinto

CCB corta cada archivo en fragmentos según su contenido y guarda una sola vez los fragmentos repetidos, aunque estén en archivos distintos, renombrados o desplazados. Por eso brilla con versiones de una misma carpeta: en mis pruebas, una carpeta de 110 MB con copias y versiones queda en 34,9 MB, cuando ZIP, xz o zstd se quedan en unos 85-88 MB.

Tampoco pierde el tiempo recomprimiendo lo que ya viene comprimido. Las fotos, los videos y los `.zip` se guardan tal cual, y los archivos pequeños se agrupan en paquetes de hasta 256 KiB para comprimirlos juntos.

La copia se reparte en partes independientes (`.001.ccb`, `.002.ccb`…) de 4000 MB, así que cada una cabe en un USB con FAT32. Si una parte se daña o se pierde, se recupera todo lo demás. Además, el índice guarda una «receta» con la ubicación de cada fragmento, y gracias a ella un daño dentro de una parte solo afecta a los archivos que tenían datos justo en esa zona.

Para restaurar no hace falta instalar nada. Basta con abrir `Restaurar_CCB.html` en el navegador, sin conexión, y arrastrar las partes.

## Instalarlo

La idea es que sea tan fácil como instalar WinRAR. Los pasos detallados están en [INSTALAR.md](INSTALAR.md).

- **Windows:** descarga `CCB-Instalador-X.Y.Z.exe` desde [Releases](../../releases/latest), ábrelo y dale a **Siguiente** hasta el final. No pide permisos de administrador. Luego, clic derecho sobre una carpeta → **Comprimir con CCB**, y doble clic sobre la copia `.ccbx` para extraerla al lado.
- **Linux y macOS:** descarga el `ccb-<sistema>.tar.gz` de tu equipo desde [Releases](../../releases/latest) y ejecuta `sh ccb/instalar.sh`.
- **Windows sin descargar nada:** baja el código y haz doble clic en `instalador\Instalar.cmd`. Compila e instala con lo que ya trae Windows.

Las pruebas no se instalan en tu equipo. Se quedan en la carpeta `pruebas/` del repositorio y corren en GitHub con cada cambio.

## Cómo se usa

```powershell
# Lo más sencillo: comprimir una carpeta (crea Fotos.ccbx y Fotos.001.ccb al lado) y extraerla al lado
ccb comprimir D:\Fotos
ccb extraer D:\Fotos.ccbx

# Una copia de dos carpetas, con todo el control (partes de 4000 MB por defecto)
ccb crear D:\Copias\Trabajo --excluir *.tmp -C C:\Users\Yo Documentos -C C:\Users\Yo Imágenes

# Ver qué tiene, comprobarla y restaurarla (sirve cualquier parte o el índice .ccbx)
ccb listar D:\Copias\Trabajo.ccbx
ccb verificar D:\Copias\Trabajo.ccbx
ccb extraer D:\Copias\Trabajo.ccbx D:\Restaurado --no-sobrescribir

# Restaurar solo algunos archivos
ccb extraer D:\Copias\Trabajo.ccbx D:\Restaurado --solo "Documentos/*.xlsx"
```

`crear` acepta estas opciones:

- `--nivel rapido|normal|maximo`
- `--parte MB`: por defecto 4000 y como mínimo 8. Con `0` sale una sola parte sin límite.
- `--sin-solido`: no agrupa los archivos pequeños, y así la copia queda en la versión 1.
- `--hilos N`
- `--desde "aaaa-MM-dd HH:mm:ss"`: solo guarda lo modificado después de esa fecha, para copias incrementales.
- `--excluir patrón`: se puede repetir.

Todas las opciones, con ejemplos, están en la [guía de uso](docs/GUIA_DE_USO.md).

El programa escribe una línea por evento (`A` archivo guardado, `D` carpeta, `X` restaurado, `PARTE`, `AVISO`, `ERROR` y `RESUMEN`), para que otro programa la pueda leer. Termina con 0 si todo salió bien, con 2 si hubo avisos y con 1 si hubo un error.

### Restaurar desde el navegador

1. Abre `Restaurar_CCB.html` en Edge o Chrome. Funciona directamente desde el disco, sin servidor.
2. Arrastra las partes `.ccb` y el índice `.ccbx`. El orden y los nombres dan igual, porque cada parte lleva su número por dentro.
3. Marca los archivos que quieres y pulsa **Restaurar en una carpeta…**.

La página tiene bloqueada cualquier conexión de red (política `default-src 'none'`), así que tus archivos nunca salen del equipo. Firefox y Safari no pueden escribir en una carpeta, así que ahí los archivos se descargan uno por uno. Desde el navegador tampoco se conservan las fechas de modificación.

## Cómo le va frente a otros formatos

| Conjunto | CCB | tar.zst -19 | tar.xz -6 | ZIP |
|---|---:|---:|---:|---:|
| Carpeta con copias y versiones (110 MB) | **34,9 MB** | 85,5 MB | 85,1 MB | 88,0 MB |
| Archivos únicos (45 MB) | 33,8 MB | 33,0 MB | **32,7 MB** | 33,8 MB |
| `C:\Program Files\Git` (445 MB) | 126,0 MB | 91,7 MB | **89,6 MB** | 178,5 MB |
| .NET Framework 4 (212 MB) | 75,7 MB | 57,6 MB | **52,8 MB** | 75,9 MB |

Cuando hay archivos repetidos o versiones, aunque estén desplazados, CCB gana por mucho. Sin repeticiones queda más o menos como ZIP, y por detrás de zstd y xz. Con muchos archivos pequeños, extraer es más lento que con `tar`.

Siendo honestos, hay un rival que le gana en tamaño: `tar.zst --long` ocupa un 14 % menos con copias y versiones, pero tarda 23 veces más. Con 12 GiB de datos, CCB dejó la copia en 4,71 GB, frente a 7,68 GB de zstd. Todas las medidas, con integridad y recuperación tras daños, están en el [análisis de la comparativa](docs/ANALISIS_COMPARATIVA.md). La comparación de características con tar+zstd, xz, ZIP, 7z, WIM, restic, Borg, Kopia y ZPAQ está en [COMPARATIVA.md](docs/COMPARATIVA.md).

## Lo que todavía no hace bien

- Solo comprime con Deflate, así que con archivos únicos zstd y xz ocupan menos.
- Busca repetidos dentro de cada copia, pero no entre una copia y la siguiente.
- No cifra.
- Con muchos archivos pequeños ocupa menos que ZIP, pero entre 2 y 3,5 veces más que `tar.xz`, y extraerlos es más lento que con `tar`. Con archivos grandes, la extracción en paralelo llega a unos 270 MB/s (zstd va a 400 MB/s).
- En Linux y macOS no se conservan los atributos de Windows. El restaurador del navegador sí funciona en cualquier sistema.

Si quieres ayudar con alguno de estos puntos, en [CONTRIBUIR.md](CONTRIBUIR.md) está cómo hacerlo.

## Compilarlo tú mismo

En Windows 10 u 11 no hace falta descargar nada:

```powershell
powershell -ExecutionPolicy Bypass -File .\Compilar.ps1
powershell -ExecutionPolicy Bypass -File .\pruebas\Probar.ps1
powershell -ExecutionPolicy Bypass -File .\pruebas\Comparar.ps1
```

En Linux o macOS (o en Windows, con el SDK de .NET 8+ y Python 3.10+):

```bash
dotnet build src/ccb.csproj -c Release -o dist
python -m unittest discover -s pruebas/comparativa -v
python pruebas/comparativa/comparar.py --rapido     # o sin --rapido para la comparativa completa
```

## Qué hay en el repositorio

| Ruta | Qué es |
|---|---|
| [src/Ccb.cs](src/Ccb.cs) | El programa `ccb`: comprimir, crear, extraer, verificar y listar (C# 5, un solo archivo) |
| [web/Restaurar_CCB.html](web/Restaurar_CCB.html) | El restaurador para el navegador, en un solo archivo y sin conexión |
| [instalador/](instalador/) | Instalador de Windows, `Instalar.cmd` e `instalar.sh` para Linux y macOS |
| [docs/](docs/README.md) | Toda la documentación: [guía de uso](docs/GUIA_DE_USO.md), [arquitectura](docs/ARQUITECTURA.md), [especificación](docs/ESPECIFICACION.md), [especificación y lógica en texto plano](docs/CCB_ESPECIFICACION_Y_LOGICA.txt) y [comparativa](docs/ANALISIS_COMPARATIVA.md) |
| [pruebas/](pruebas/comparativa/README.md) | Pruebas automáticas y comparativa frente a 13 formatos |
| [Compilar.ps1](Compilar.ps1) · [src/ccb.csproj](src/ccb.csproj) | Compilación para Windows sin descargas, o con .NET 8 para cualquier sistema |
| [CHANGELOG.md](CHANGELOG.md) · [CONTRIBUIR.md](CONTRIBUIR.md) · [AUTORES.md](AUTORES.md) | Cambios, cómo colaborar y autoría |

## Licencia

CCB tiene licencia [MIT](LICENSE). Puedes usarlo, copiarlo, modificarlo y distribuirlo como quieras, incluso con fines comerciales, siempre que conserves el aviso de copyright y autoría del archivo `LICENSE`. Si lo usas en otro proyecto, me alegraría que mencionaras que la idea original es mía (Samuel, [samuelmartinez295](https://github.com/samuelmartinez295)) y que lo desarrollé con Claude. Más detalles en [AUTORES.md](AUTORES.md).
