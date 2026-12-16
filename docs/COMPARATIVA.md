# CCB frente a otros formatos de copia

Esta comparativa tiene dos partes:

1. **Características**, a partir de la documentación de cada formato.
2. **Medidas reales** de tamaño y velocidad frente a los formatos que trae Windows (`tar.exe`). La tabla completa está en [pruebas/RESULTADOS.md](../pruebas/RESULTADOS.md) y se repite con `pruebas\Comparar.ps1`.

7-Zip, WIM, restic, Borg, Kopia y ZPAQ **no se han medido** aquí porque no vienen con Windows. Sus datos son los que publican sus proyectos.

## 1. Características

| | Repetidos | Entre copias | Según el tipo | Archivo suelto | Si se daña | Cifrado | Para restaurar hace falta | Madurez |
|---|---|---|---|---|---|---|---|---|
| **CCB v1** | Fragmentos (corte por contenido) | No (previsto en v2) | Sí: no recomprime fotos, vídeo, .zip | Sí, con el índice | Se pierde como mucho el resto de una parte | No (bit reservado) | Un navegador o `ccb.exe` | Experimental |
| **tar + zstd** | Solo dentro de la ventana de zstd (8–128 MB) | No | No | No: hay que leer desde el principio | Se pierde todo lo que va después del daño | No | `tar` (Windows 10+, macOS, Linux) | Muy alta |
| **tar + xz** | Solo dentro del diccionario | No | No | No | Igual que zstd | No | `tar` | Muy alta |
| **ZIP** | No | No | Por archivo (puede guardar sin comprimir) | Sí (directorio central) | Solo el archivo dañado | AES (extensión de WinZip) o ZipCrypto (débil) | Nada: lo abre cualquier sistema | Muy alta |
| **7z** | Dentro del diccionario del bloque sólido (hasta 1,5 GB) | No | Filtros para ejecutables y audio | Lento en bloques sólidos | Se pierde el bloque sólido afectado | AES-256, también los nombres | 7-Zip (Windows 11 reciente lo abre) | Muy alta |
| **WIM / ESD (DISM)** | Archivos enteros repetidos | Sí, varias imágenes en un WIM comparten archivos | No | Sí (se puede montar) | Comprobación de integridad opcional | No | Windows (DISM) o 7-Zip | Alta (lo usa Windows) |
| **restic** | Fragmentos (corte por contenido) | Sí (repositorio) | No | Sí | Comprueba y repara el repositorio | AES-256, siempre | `restic` | Alta |
| **Borg** | Fragmentos (corte por contenido) | Sí | Sí: con `auto` prueba primero si compensa comprimir | Sí | `borg check --repair` | Opcional | `borg` (en Windows, solo con WSL) | Alta |
| **Kopia** | Fragmentos (corte por contenido) | Sí | Sí: lista de extensiones que no se comprimen | Sí | Comprueba el repositorio | Siempre | `kopia` (con interfaz gráfica) | Alta |
| **ZPAQ** | Fragmentos (corte por contenido) | Sí (versiones en el mismo archivo) | Elige el modelo por bloque | Sí | Se pierden los bloques afectados | AES-256 | `zpaq` | Desarrollo parado |

## 2. Qué dicen las medidas

Resumen de [pruebas/RESULTADOS.md](../pruebas/RESULTADOS.md):

Tamaño final (menos es mejor). En negrita, el más pequeño de cada conjunto.

| Conjunto | CCB normal | tar.zst -3 | tar.zst -9 | tar.zst -19 | tar.xz -6 | tar.gz -6 | zip -6 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Con copias y versiones (110 MB) | **34,9 MB** | 87,3 MB | 86,5 MB | 85,5 MB | 85,1 MB | 88,0 MB | 88,0 MB |
| Archivos únicos (45 MB) | 33,8 MB | 33,6 MB | 33,2 MB | 33,0 MB | **32,7 MB** | 33,9 MB | 33,8 MB |
| `C:\Program Files\Git` (445 MB, 9.550 archivos) | 126,0 MB | 135,2 MB | 111,1 MB | 91,7 MB | **89,6 MB** | 146,4 MB | 178,5 MB |
| .NET Framework 4 (212 MB, 848 archivos) | 75,7 MB | 70,9 MB | 65,4 MB | 57,6 MB | **52,8 MB** | 74,6 MB | 75,9 MB |

Tiempo en la carpeta de Git (8 hilos):

| | CCB normal | tar.zst -3 | tar.zst -9 | tar.zst -19 | tar.xz -6 | tar.gz -6 | zip -6 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Comprimir | 18,3 s | 3,6 s | 7,9 s | 53,7 s | 42,1 s | 16,2 s | 20,0 s |
| Extraer | 24,1 s | 6,6 s | 6,5 s | 8,9 s | 11,9 s | 8,0 s | 8,4 s |

Qué se ve:
- **Con repeticiones, CCB gana con mucha diferencia**: ocupa 2,5 veces menos que el mejor de los demás. zstd y xz solo encuentran lo repetido si está cerca.
- **En carpetas reales sin muchas repeticiones, CCB queda como gzip/ZIP**: mejor que ellos en la carpeta de Git (por los ejecutables repetidos), pero entre un 30 % y un 40 % por encima de zstd -19 y xz.
- **CCB es lento con muchos archivos pequeños**: en la carpeta de Git extrae 3–4 veces más despacio que `tar`, porque verifica cada fragmento y escribe archivo a archivo sin paralelizar.

## 3. Conclusión

**Dónde CCB aporta algo:**
- **Se restaura con un navegador.** No hace falta instalar nada ni saber de consola, y funciona en cualquier sistema. Ninguno de los formatos con deduplicación lo permite.
- **Cada parte es independiente.** Si una parte se daña o se pierde, se recupera todo lo que no estaba en ella, y el índice dice qué se perdió. En `tar` + zstd/xz, un daño hace perder todo lo que va detrás.
- **Ahorra mucho cuando hay repeticiones** (copias manuales de carpetas, versiones de un documento, fotos repetidas), incluso si están lejos o desplazadas.
- **La especificación es corta y pública**, así que se puede escribir otro restaurador en poco tiempo.

**Dónde no compensa (todavía):**
- **Archivos únicos y comprimibles:** zstd y xz comprimen bastante más, porque CCB v1 solo usa Deflate (el compresor que traen Windows y los navegadores).
- **Velocidad con muchos archivos pequeños:** extraer es 3–4 veces más lento que con `tar`.
- **Copias periódicas:** restic y Kopia guardan solo lo nuevo entre una copia y la siguiente, y además cifran. Para un uso real hoy son la mejor opción.
- **Compatibilidad:** ZIP y `tar` se abren en cualquier sitio desde hace décadas. CCB es experimental y no tiene más implementaciones.

**Mejoras que harían a CCB competitivo:**
1. **Extraer en paralelo** y escribir los archivos pequeños en lote, para acercarse a la velocidad de `tar`.
2. **Método 2 = zstd**, con un decodificador WebAssembly en la página para restaurar desde el navegador. Igualaría a `tar.zst` en archivos únicos.
3. **Repositorio entre copias (v2):** un índice de fragmentos compartido para que cada copia nueva guarde solo lo nuevo, como restic.
4. **Cifrado AES-GCM** (bit 0 de opciones). El navegador ya lo trae (WebCrypto), así que se podría seguir restaurando sin instalar nada.
5. **Paridad** (tipo PAR2) por parte, para reparar daños además de aislarlos.
