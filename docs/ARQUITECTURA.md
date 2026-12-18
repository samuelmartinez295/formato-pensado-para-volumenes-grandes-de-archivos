# Arquitectura del código

Este documento explica cómo está organizado el código y cómo fluyen los datos al crear y al restaurar una copia. El formato binario en sí está en [ESPECIFICACION.md](ESPECIFICACION.md), y su lógica explicada paso a paso, en [CCB_ESPECIFICACION_Y_LOGICA.txt](CCB_ESPECIFICACION_Y_LOGICA.txt).

## Principios

| Principio | Por qué |
|---|---|
| **Un solo archivo de C# 5** (`src/Ccb.cs`) | Se compila con el `csc.exe` que trae Windows, sin descargar nada. Así cualquiera puede revisar y reconstruir el programa. |
| **Solo la biblioteca estándar** (Deflate, SHA-256 y CRC32 propio) | No depende de paquetes externos. Un restaurador escrito en el navegador puede leer lo mismo. |
| **Restaurador web en un solo HTML** | Restaura sin instalar nada, en cualquier sistema y sin conexión. |
| **Salida por líneas con prefijo** | Otro programa (un planificador o una interfaz gráfica) puede leer el progreso sin analizar texto libre. |
| **Compatibilidad hacia atrás** | Un lector nuevo lee copias antiguas. Un lector antiguo rechaza con un mensaje claro las copias que no entiende. |

## Mapa de `src/Ccb.cs`

| Clase | Responsabilidad |
|---|---|
| `F` | Constantes (clases de registro, métodos, firmas), lectura y escritura little-endian, fechas en milisegundos y nombres de parte (`.NNN.ccb`). |
| `Sha` | Crea SHA-256: CNG en .NET Framework y `SHA256.Create()` en .NET 8 (`#if NETCOREAPP`). |
| `Crc32` | CRC32 de cada registro (cabecera más datos). |
| `Tipos` | Clasifica los archivos por extensión en 14 categorías y decide si vale la pena comprimirlos. |
| `Salida` | Escribe las líneas `A`, `X`, `AVISO`, etc., con un cerrojo para que los hilos no se mezclen, y cuenta los avisos. |
| `Bloque` | Unidad de trabajo entre los hilos que comprimen y el que escribe: un registro listo para escribir. |
| `EntradaIndice`, `Fragmento`, `Ubicacion` | Lo que guarda el índice `.ccbx` y la receta de cada archivo: dónde empieza, qué fragmentos tiene y dónde está cada uno. |
| `Escritor` | Escribe registros en las partes, abre una nueva al llegar a `--parte` y, al terminar, marca la versión 2 si hay paquetes. |
| `Creador` | Orden `crear`: recorre carpetas, corta en fragmentos, deduplica, agrupa los archivos pequeños y escribe el índice y la receta. |
| `Registro`, `Lector` | Abren cualquier parte o el índice, leen registros comprobando el CRC, recorren las partes saltando daños y encuentran la copia de la receta. |
| `Restaurador` | Órdenes `extraer` y `verificar`: restauran en orden, en paralelo, y rehacen con la receta lo que se dañó. |
| `Programa` | Interpreta los argumentos y llama al resto. |

## Flujo al crear una copia

```text
Recorrer carpetas ──► Archivo grande: cortar por contenido (gear hash, 256 KiB–4 MiB)
        │                     │
        │                     ├─► SHA-256 del fragmento ── ¿ya visto? ── sí ─► REFERENCIA
        │                     │                                     no ─► comprimir (Tarea) ─► DATOS
        │
        └─► Archivo pequeño (< 256 KiB, comprimible) ─► lote ─► paquete (DATOS id 0) + PORCION
                                                             │
           cola acotada de Tareas (2 × hilos) ◄──────────────┘
                     │
                     ▼
           hilo escritor (uno solo, en orden) ─► partes .NNN.ccb
                     │
                     ▼
           índice .ccbx + receta (RCT1) + copia en registros RECETA + FIN_COPIA
```

- **Compresión en paralelo, escritura en un solo hilo.** Comprimir es lo caro, así que se reparte entre varios hilos. Las posiciones y la deduplicación dependen del orden, así que un único escritor las hace deterministas sin cerrojos.
- **La cola acotada** limita la memoria: si el disco va más lento que la CPU, los hilos esperan en lugar de acumular datos.
- **Si algo falla**, se borran las partes a medias. Nunca queda una copia que parezca buena sin serlo.

## Flujo al restaurar

1. **Abrir.** `Lector` acepta cualquier parte o el `.ccbx`, deduce la base y lee el índice. Si falta, busca la copia en los registros RECETA de las últimas partes.
2. **Primera pasada, secuencial.** Recorre los registros en orden. Cada DATOS se descomprime y se comprueba en una tarea en paralelo (como mucho 2 × núcleos en vuelo), y se escribe en orden. Si un CRC falla, el lector avanza hasta la siguiente cabecera válida.
3. **Segunda pasada, con la receta.** Los archivos que fallaron o no aparecieron se rehacen leyendo directamente sus fragmentos en las posiciones que dice la receta. Los paquetes se guardan en una caché de un elemento, para no descomprimirlos dos veces.
4. **Comprobar.** Cada archivo se da por bueno solo si su huella coincide con la de su FIN_ARCHIVO. Las carpetas se crean al final con sus fechas.

`verificar` hace lo mismo sin escribir en el disco.

## Restaurador web (`web/Restaurar_CCB.html`)

- Expone `window.CCB` (lectura del formato) y `window.CCB_UI` (interfaz). Las pruebas usan las dos desde Playwright.
- Descomprime con `DecompressionStream('deflate-raw')` y calcula las huellas con `crypto.subtle`, así que no necesita bibliotecas.
- Escribe en una carpeta con la API File System Access (Edge y Chrome) y, si no la hay, descarga los archivos.
- La política de seguridad `default-src 'none'` bloquea cualquier conexión de red.

## Pruebas

| Dónde | Qué comprueba |
|---|---|
| `pruebas/Probar.ps1` (Windows) | Ida y vuelta idéntica, deduplicación, daños, partes perdidas, restauración parcial, no sobrescribir y rutas peligrosas (`..`, absolutas). |
| `pruebas/comparativa/test_receta.py` | Receta, partes perdidas, índice perdido, paquetes, versiones y restaurador web en Chromium. |
| `pruebas/comparativa/test_comparativa.py` | La comparativa y las ventajas de CCB que promete el README, como regresiones. |
| `pruebas/comparativa/comparar.py` | Comparativa completa frente a 13 formatos ([README](../pruebas/comparativa/README.md)). |
| `.github/workflows/pruebas.yml` | Todo lo anterior en Windows (csc de .NET Framework) y Linux (dotnet) en cada cambio. |

## Cómo añadir algo al formato

1. Escribe primero el cambio en `ESPECIFICACION.md` y en el TXT: qué bytes cambian y por qué.
2. Si un lector antiguo podría restaurar mal la copia nueva, sube la versión de la cabecera y haz que solo se use cuando haga falta, como la versión 2 con los paquetes.
3. Implementa el cambio en `Ccb.cs` **y** en `Restaurar_CCB.html`. Las dos implementaciones deben leer exactamente lo mismo.
4. Añade una prueba en `test_receta.py` y comprueba la compatibilidad en los dos sentidos.
5. Pasa la comparativa y anota en `ANALISIS_COMPARATIVA.md` qué ha mejorado y qué ha empeorado.
