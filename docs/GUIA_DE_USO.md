# Guía de uso de CCB

Esta guía explica cómo instalar `ccb`, crear copias, comprobarlas y restaurarlas, desde la línea de órdenes o desde el navegador. Para saber cómo está hecho el formato por dentro, mira [ESPECIFICACION.md](ESPECIFICACION.md) y [CCB_ESPECIFICACION_Y_LOGICA.txt](CCB_ESPECIFICACION_Y_LOGICA.txt).

## 1. Conseguir el programa

Lo más fácil es el instalador: ver [INSTALAR.md](../INSTALAR.md). Instala `ccb`, el menú del botón derecho («Comprimir con CCB», «Extraer aquí con CCB») y el doble clic en las copias. Si prefieres compilarlo tú:

### Windows (compilar sin descargar nada)

Windows 10 y 11 ya traen el compilador de C# de .NET Framework. Desde la carpeta del repositorio:

```powershell
powershell -ExecutionPolicy Bypass -File .\Compilar.ps1
```

Se crea `dist\ccb.exe`, un único ejecutable sin dependencias.

### Linux, macOS o Windows con .NET 8

```bash
dotnet build src/ccb.csproj -c Release -o dist
./dist/ccb            # muestra la ayuda
```

Si `dist/ccb` no se puede ejecutar directamente, usa `dotnet dist/ccb.dll`.

## 2. Crear una copia

### La forma rápida: `comprimir`

```text
ccb comprimir <carpeta o archivo>... [opciones]
```

Como «Añadir al archivo» de WinRAR: `ccb comprimir D:\Fotos` crea `D:\Fotos.ccbx` y `D:\Fotos.001.ccb` junto a la carpeta. Si ya existen, usa `Fotos (2)`. Acepta varias rutas y las mismas opciones que `crear`. Es lo que ejecuta **Comprimir con CCB** del botón derecho.

### Control total: `crear`

```text
ccb crear <base> [opciones] -C <carpeta> <elemento> [-C <carpeta> <elemento>]...
```

- `<base>` es la ruta y el nombre de la copia, sin extensión. `D:\Copias\Trabajo` crea `Trabajo.001.ccb`, `Trabajo.002.ccb`… y `Trabajo.ccbx`.
- `-C <carpeta> <elemento>` añade `<elemento>` tomado desde `<carpeta>`, como en `tar`. La ruta guardada empieza en `<elemento>`. Con `.` se guarda todo el contenido de la carpeta. Se puede repetir.

Ejemplo:

```text
$ ccb crear copia/Trabajo -C src .
A a.txt
A numeros.txt
D Fotos
PARTE /tmp/demo/copia/Trabajo.001.ccb
A Fotos/foto.jpg
RESUMEN archivos=3 carpetas=1 original=408899 ocupado=344731 duplicado=0 partes=1
```

### Opciones de `crear`

| Opción | Por defecto | Qué hace |
|---|---|---|
| `--nivel rapido\|normal\|maximo` | `normal` | Nivel de Deflate. `rapido` es unas 2,4 veces más rápido y ocupa en torno a un 1 % más. `maximo` solo comprime más en la versión de .NET 8 (Linux, macOS): un 8 % menos con texto y un 5 % con archivos pequeños, pero tarda hasta 3 veces más. `ccb.exe` para Windows usa .NET Framework, que no tiene un nivel mayor: comprime igual que `normal` y avisa con una línea `NOTA`. |
| `--parte MB` | `4000` | Tamaño máximo de cada parte. Con 4000, cada parte cabe en un USB con FAT32. El mínimo es 8, y con `0` se escribe una sola parte, sin límite. |
| `--sin-solido` | (desactivada) | No agrupa los archivos pequeños en paquetes. La copia queda en la versión 1, que pueden leer las versiones antiguas de `ccb` y de la página. |
| `--hilos N` | núcleos del equipo | Hilos que cortan y comprimen en paralelo. |
| `--desde "aaaa-MM-dd HH:mm:ss"` | (todos) | Solo copia los archivos modificados después de esa fecha. Sirve para copias incrementales. |
| `--excluir patrón` | (ninguno) | Excluye por nombre con `*` y `?` (por ejemplo `*.tmp`). Se puede repetir. |

## 3. Ver, comprobar y restaurar

Las tres órdenes aceptan cualquier parte (`.001.ccb`, `.002.ccb`…) o el índice `.ccbx`.

```text
ccb listar    copia/Trabajo.ccbx
ccb verificar copia/Trabajo.001.ccb
ccb extraer   copia/Trabajo.ccbx [destino] [--no-sobrescribir] [--solo patrón]
```

Todas las órdenes aceptan `--pausa`, que espera a que se pulse Intro antes de cerrar. La usa el menú del botón derecho para que se pueda leer el resultado.

- `listar` muestra tamaño, fecha, tipo y ruta de cada archivo. Sin índice, recorre las partes.
- `verificar` descomprime todo y comprueba la huella SHA-256 de cada archivo, sin escribir nada.
- `extraer` restaura en `destino`, con las fechas originales. Sin `destino` hace «Extraer aquí»: crea una carpeta con el nombre de la copia junto a ella (por ejemplo `Fotos (2)` si `Fotos` ya existe) y la indica con una línea `DESTINO`. `--no-sobrescribir` respeta los archivos que ya existen. `--solo patrón` restaura solo lo que coincide, por ejemplo `--solo "Fotos/*"`; con el índice `.ccbx` va directo a esos archivos sin leer toda la copia.

## 4. Restaurar desde el navegador

1. Abre [web/Restaurar_CCB.html](../web/Restaurar_CCB.html) con Edge, Chrome, Firefox o Safari. Funciona sin conexión.
2. Arrastra las partes `.ccb` y el índice `.ccbx`. El orden y los nombres dan igual.
3. Busca y marca los archivos, y pulsa **Restaurar en una carpeta…** (o **Descargar seleccionados**). **Verificar sin restaurar** comprueba las huellas sin escribir nada.

Edge y Chrome escriben directamente en una carpeta y no tienen límite práctico de tamaño. Firefox y Safari descargan cada archivo desde la memoria, así que con archivos de varios GB conviene usar `ccb` o Edge/Chrome. La página bloquea cualquier conexión de red, así que los archivos no salen del equipo. Desde el navegador no se conservan las fechas de modificación.

## 5. Leer la salida

Cada línea empieza por una palabra clave, para que otro programa la pueda leer:

| Prefijo | Significado |
|---|---|
| `A ruta` | Archivo guardado |
| `D ruta` | Carpeta guardada |
| `X ruta` | Archivo restaurado |
| `DESTINO ruta` | Carpeta donde se restaura, cuando `extraer` no la recibe |
| `PARTE ruta` | Se empezó una parte nueva |
| `AVISO texto` | Problema que no detiene el trabajo (archivo ilegible, zona dañada…) |
| `ERROR texto` | Error que detiene el trabajo |
| `RESUMEN clave=valor…` | Totales al terminar |

Código de salida: `0` correcto, `2` terminado con avisos, `1` error.

## 6. Si algo se daña

- **Se pierde el índice `.ccbx`:** no pasa nada. La última parte lleva una copia (registros RECETA) y, si no, se recorren las partes.
- **Se daña una zona de una parte:** solo se pierden los archivos cuyos datos estaban en esa zona. La receta permite saltar el daño y seguir con los demás. Los archivos perdidos se muestran con `AVISO`.
- **Se pierde una parte entera:** se restaura todo lo que no dependía de ella. Los archivos que tenían datos allí se listan como perdidos.

En las pruebas, tras corromper 4 KB en mitad de la copia, CCB recupera entre el 67 % y el 100 % de los archivos. Ver [ANALISIS_COMPARATIVA.md](ANALISIS_COMPARATIVA.md).

## 7. Consejos

- **Copias periódicas:** haz una copia completa y luego copias con `--desde` con la fecha de la anterior.
- **Copias grandes (más de 10 GB):** deja las partes de 4000 MB y usa `--nivel rapido` si importa el tiempo.
- **No la uses como única copia** de datos importantes: el formato es experimental.
