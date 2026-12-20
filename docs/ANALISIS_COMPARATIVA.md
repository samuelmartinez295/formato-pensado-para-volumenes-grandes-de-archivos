# Análisis de la comparativa automática (diciembre de 2026)

Datos: [pruebas/resultados/RESULTADOS.md](../pruebas/resultados/RESULTADOS.md) (también en CSV y JSON). Medido con `python pruebas/comparativa/comparar.py` (escala 1, mediana de 3 pasadas) en Linux, 4 hilos, con `ccb` compilado con .NET 8. En Windows con `ccb.exe` de .NET Framework los tiempos serán distintos; los tamaños, no.

## Qué confirman las medidas

| Afirmación del README | Resultado | Veredicto |
|---|---|---|
| Con copias y versiones CCB gana claramente | 37,7 MB frente a 85–88 MB de tar.gz/xz/zst -19, zip y bz2 (2,3 veces menos) | **Sí**, frente a las opciones por defecto |
| …incluso frente a todo | `tar.zst -19 --long` ocupa 33,0 MB (un 14 % menos), pero tarda 17 s frente a 0,7 s de CCB | **Matizar**: CCB queda en la frontera de Pareto, no en el primer puesto |
| Sin repeticiones queda al nivel de ZIP | 33,8 MB, igual que zip y gzip; un 3 % por encima de xz | **Sí** |
| No recomprime fotos, vídeo ni `.zip` | 0,23 s frente a 14 s de xz y 19 s de zstd -19 con el mismo tamaño | **Sí**, es su punto más fuerte en velocidad |
| Si se daña una parte, se recupera lo demás | Tras dañar 4 KB recupera el 67–88 % de los archivos, como zip; bz2 y brotli se quedan en 0–27 % | **Sí**; con la receta, también dentro de la parte (ver abajo) |
| Es lento con muchos archivos pequeños | Comprime a 2 MB/s y extrae a 6 MB/s (tar.zst: 80–140 MB/s); ocupa 7,7 veces más que bz2 | **Sí, y era su punto más débil.** Con los paquetes sólidos (versión 2): 1,1 MB en 0,32 s, un 31 % menos que zip (ver abajo) |

## Puntos débiles, por orden de impacto

1. **Muchos archivos pequeños.** ~~Cada archivo se comprime por separado.~~ **Mejorado con los paquetes sólidos:** ocupa un 38 % menos y comprime 6,5 veces más rápido. Los formatos sólidos (tar.*, 7z) aún ocupan 2–3,5 veces menos, porque CCB guarda los metadatos de cada archivo sin comprimir (unos 150 bytes por archivo).
2. **Texto.** Ocupa un 127 % más que xz y un 60 % más que `tar.zst -19`: es el límite de Deflate.
3. ~~**Recuperación dentro de una parte.**~~ **Resuelto con la receta** (ver más abajo). Antes, cuando el daño caía en una cabecera de registro, el lector saltaba al final de la parte y con muchos archivos pequeños se perdía la mitad (50 %).
4. **Velocidad de extracción.** 170–210 MB/s frente a 400–800 MB/s de zstd y lz4, porque se escribe archivo a archivo sin paralelizar.

## Mejoras recomendadas, en orden

| # | Mejora | Qué arregla | Esfuerzo | ¿Cambia el formato? |
|---|---|---|---|---|
| 1 | ✓ **Hecho, con la receta** (en lugar de solo resincronizar). **Resincronizar con el índice tras un daño**: el `.ccbx` ya guarda la posición de cada archivo; al encontrar una cabecera dañada, seguir en la siguiente posición conocida en lugar de saltar a la parte siguiente | Punto 3: debería acercarse al 100 % de ZIP | Bajo (solo el lector, también en el HTML) | No |
| 2 | ✓ **Hecho.** **Agrupar archivos pequeños** en paquetes sólidos de hasta 256 KiB (registro PORCION, versión 2) | Punto 1: −38 % de tamaño y 6,5 veces más rápido en `pequenos` | Medio | Sí: clase 7 y versión 2; `--sin-solido` mantiene la versión 1 |
| 3 | **Método 2 = zstd**, con decodificador WebAssembly en el restaurador. Pendiente: ni el `csc` de .NET Framework ni los navegadores traen zstd, así que exige incluir un codificador en C# y un decodificador WASM en la página, y romper la regla de «un solo archivo sin dependencias» | Punto 2: igualaría a `tar.zst` en texto y archivos únicos | Medio-alto | Sí: método nuevo, ya previsto en la especificación |
| 2b | **Metadatos compactos**: guardar ARCHIVO, PORCION y FIN_ARCHIVO de los archivos pequeños comprimidos dentro del paquete | Lo que queda del punto 1 | Medio | Sí (versión 3) |
| 4 | ✓ **Hecho.** **Extracción en paralelo** (descomprimir en varios hilos, escribir en orden) | Punto 4 | Medio | No |
| 5 | Repositorio entre copias, AES-GCM y paridad | Lo que ya prevé [COMPARATIVA.md](COMPARATIVA.md) | Alto | Sí (v2) |

Cada mejora se puede comprobar con la comparativa: la 1 debe subir la columna «Tras daño» en `pequenos`; la 2 y la 3, el ratio en `pequenos` y `texto`; la 4, los MB/s de extracción. Las pruebas de regresión de `test_comparativa.py` evitan que empeore lo que ya funciona.

## Receta de reconstrucción (hecha)

El índice `.ccbx` guarda ahora, para cada archivo, la lista de sus fragmentos (parte, posición y tamaño) y dónde está su FIN_ARCHIVO, y hay una copia en registros RECETA al final de la última parte ([especificación, sección 8.1](ESPECIFICACION.md)). Los lectores de la v1 (`ccb` y la página web anteriores) siguen restaurando las copias nuevas, y los nuevos restauran las antiguas.

| Conjunto | Tras daño, antes | Tras daño, con receta | Tamaño, antes | Tamaño, con receta |
|---|---:|---:|---:|---:|
| Muchos archivos pequeños | 50 % | **99,7 %** | 1,6 MB | 1,7 MB (+5 %) |
| Con copias y versiones | 80 % | 80 % | 37,7 MB | 37,7 MB |
| Resto de conjuntos | igual | igual (ya era el máximo: solo se pierde el archivo dañado) | | +0,02 % o menos |

- Con datos grandes no cambia nada porque el 4 KB dañado ya solo afectaba a un archivo.
- En «copias y versiones» se pierden 3 archivos porque comparten el fragmento dañado: es el precio de deduplicar. La paridad (mejora 5) lo resolvería.
- El coste es de unos 20 bytes por archivo y 16 por fragmento, guardados dos veces. Solo se nota con miles de archivos pequeños.

## Paquetes sólidos para archivos pequeños (hechos)

Los archivos comprimibles de menos de 256 KiB se agrupan y se comprimen juntos en un paquete. Cada archivo apunta a su porción con un registro PORCION. Medido con 3001 archivos pequeños (4,1 MB):

| | Antes (versión 1) | Con paquetes (versión 2) | Cambio |
|---|---:|---:|---:|
| Tamaño | 1,79 MB | **1,10 MB** | −38 % |
| Comprimir | 2,07 s | **0,32 s** | 6,5 veces más rápido |
| Extraer | 0,86 s | 0,94 s | +9 % |
| Memoria al crear | 155 MB | 73 MB | −53 % |
| Tras daño | 99,7 % | **100 %** | igual o mejor |

- **Por qué 256 KiB:** se midieron paquetes de 32 KiB a 4 MiB. A partir de 256 KiB el tamaño apenas baja, y un paquete más grande hace que un daño de 4 KB se lleve muchos más archivos.
- **Extraer es algo más lento** porque, para sacar un archivo, hay que descomprimir su paquete entero. El restaurador guarda el último paquete en memoria, así que cada uno se descomprime una sola vez.
- **Compatibilidad:** la copia solo es versión 2 si tiene paquetes. Un `ccb` antiguo rechaza la versión 2 con un mensaje claro, en lugar de restaurar mal. Con `--sin-solido` se crea una copia versión 1, legible por versiones antiguas.
- El resto de conjuntos no cambia: sus archivos superan los 256 KiB o no se comprimen.

## Nivel máximo y modelos de IA

**`--nivel maximo`** hacía lo mismo que `normal`. Con .NET 8 ahora usa `SmallestSize`. Medido en la CI (Linux, escala 0,1 y una sola pasada, así que los tiempos son orientativos):

| Conjunto | `normal` | `maximo` | Cambio | Comprimir |
|---|---:|---:|---:|---:|
| Texto (3,0 MB) | 441 KB | 407 KB | −8 % | 0,07 s → 0,20 s |
| Archivos pequeños | 111 KB | 105 KB | −5 % | 0,08 s → 0,09 s |
| Resto de conjuntos | | | menos del 1 % | hasta 1,4 veces más |

.NET Framework no tiene un nivel mayor que `Optimal`: `ccb.exe` para Windows comprime igual y avisa con una línea `NOTA`.

**Modelos `gguf`:** se guardan tal cual. Medido en un i5-10210U con modelos cuantizados (Q4_K_M):

| Modelo | Antes | Ahora |
|---|---:|---:|
| 533 MB | −1,7 %, 39-42 s de procesador (6,2-6,7 s de reloj) | 0 %, 5,4-5,6 s (2,2 s) |
| 1.281 MB | −0,7 %, 102 s de procesador (16,8 s de reloj) | 0 %, 15 s (5,2 s) |

**`safetensors` se sigue comprimiendo**, porque suele llevar pesos sin cuantizar y esos sí se reducen. Con pesos sintéticos (distribución normal por capas, 24 MB): F32 −7 %, F16 −8 %, BF16 −21 %. Falta comprobarlo con un modelo real. Un `gguf` sin cuantizar perdería una reducción parecida.

## Copias de más de 10 GB

Medido con el conjunto `grande` (12 GiB: un vídeo de 3 GiB, 3 GiB de datos comprimibles, una copia de esa carpeta y una versión desplazada, con las repeticiones a más de 3 GB de distancia). Resultados completos en [pruebas/resultados/grande/RESULTADOS.md](../pruebas/resultados/grande/RESULTADOS.md). Se repite con `python pruebas/comparativa/comparar.py --conjuntos grande --repeticiones 1`.

| Formato | Tamaño | Comprimir | Extraer | Memoria (c/x) | Tras daño |
|---|---:|---:|---:|---:|---:|
| **CCB normal** | **4,71 GB** | 132 s (93 MB/s) | 49 s (252 MB/s) | 196/199 MB | **75 %** |
| **CCB rápido** | 4,75 GB | 56 s (221 MB/s) | 45 s (271 MB/s) | 221/184 MB | **75 %** |
| tar.zst -3 | 7,68 GB | 34 s (364 MB/s) | 31 s (402 MB/s) | 104/8 MB | 50 % |
| tar.zst -3 --long (ventana de 2 GB) | 7,68 GB | 296 s | 38 s | 2,2/2,1 GB | 50 % |
| tar.gz -6 | 8,12 GB | 601 s | 141 s | 8/8 MB | 50 % |
| tar.lz4 | 12,00 GB | 37 s | 34 s | 10/8 MB | 50 % |

Qué se ve:
- **Con datos grandes es donde CCB más destaca:** ocupa un 39 % menos que zstd porque encuentra repeticiones a cualquier distancia. `zstd --long` no las ve (su ventana máxima es de 2 GB), tarda 9 veces más y necesita 2 GB de memoria.
- **La memoria no crece con el tamaño:** unos 200 MB para 12 GiB. Lo que crece es el índice de fragmentos repetidos: unos 150 bytes por fragmento único (≈1,25 MiB), es decir, unos 120 MB por cada TB distinto.
- **La receta ocupa muy poco:** 16 bytes por fragmento, unos 130 KB por cada 10 GB.
- **Extraer:** antes, CCB descomprimía en un solo hilo y extraía a ~100 MB/s (115 s). Ahora descomprime y calcula las huellas en varios hilos y escribe en orden: 45–49 s, 2,4 veces más rápido y con un resultado idéntico. Sigue por detrás de zstd (400 MB/s), porque Deflate se descomprime más despacio. El método zstd (mejora 3) cerraría esa diferencia. Con copias pequeñas no se nota, porque domina el arranque del programa.
- **Comprimir:** `--nivel rapido` es 2,4 veces más rápido que `normal` y ocupa solo un 1 % más. Para copias grandes conviene usarlo.

Recomendaciones para copias de más de 10 GB:
- **Partes de 4000 MB por defecto.** FAT32 (muchos USB) no admite archivos de más de 4 GB, así que ahora CCB corta en partes de 4000 MB sin que haga falta pedirlo. Cada parte cabe en cualquier disco o nube, y si una se daña solo afecta a esa. `--parte 0` vuelve a escribir una sola parte.
- **Restaurar desde el navegador:** Edge y Chrome escriben directamente en una carpeta, sin límite práctico. Firefox y Safari descargan cada archivo entero desde la memoria, así que no sirven para archivos de varios GB; para eso usa `ccb` o Edge/Chrome.
- Los tamaños, posiciones y desplazamientos del formato son de 64 bits. Los únicos límites de 32 bits son el número de archivos y de partes (4.000 millones), y los fragmentos van de 256 KiB a 4 MiB.
