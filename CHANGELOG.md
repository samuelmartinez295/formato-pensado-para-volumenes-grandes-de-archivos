# Cambios

## Versión 0.3.0 (20 de diciembre de 2026)

El formato no cambia: la 0.2.0 lee las copias de la 0.3.0, y al revés.

- `extraer --solo` va directo a los archivos pedidos con el índice `.ccbx`, en lugar de leer todas las partes. Sacar un archivo de 849 bytes de una copia de 4,9 GB en un USB pasa de 55-61 s a 0,2 s. Funciona también con copias sin receta. Si algo está dañado, vuelve a la lectura completa solo para lo que falte.
- `--nivel maximo` ya comprime más que `normal` en la versión de .NET 8. En `ccb.exe` para Windows (.NET Framework) no existe un nivel mayor, y ahora lo dice con una línea `NOTA` en lugar de callarlo.
- Los modelos `gguf` se guardan sin intentar comprimirlos: crear la copia de un modelo de 1,28 GB baja de 102 s a 15 s de procesador, y la copia ocupa un 0,7 % más.

## Versión 0.2.0 (18 de diciembre de 2026)

### Formato
- **Versión 2: paquetes sólidos.** Los archivos comprimibles de menos de 256 KiB se comprimen juntos en paquetes, y cada archivo apunta a su porción con un registro PORCION (clase 7). Con 3001 archivos pequeños, la copia ocupa un 38 % menos y se crea 6,5 veces más rápido. Las partes solo llevan la versión 2 si contienen paquetes; `--sin-solido` crea copias de la versión 1.
- **Receta de reconstrucción** (revisión 2 del índice, firma `RCT1`). El `.ccbx` guarda dónde está cada fragmento de cada archivo, y la última parte lleva una copia en registros RECETA (clase 6). Tras un daño, solo se pierden los archivos afectados: con muchos archivos pequeños se pasa de recuperar el 50 % al 99,7 %.

### Programa
- **Instalación tan sencilla como WinRAR:** instalador de Windows (sin administrador) con «Comprimir con CCB» y «Extraer aquí con CCB» en el botón derecho, doble clic en las copias, PATH y menú Inicio. También versión portable con `Instalar.cmd`, instalación sin descargas desde el código y paquetes para Linux y macOS con `instalar.sh`. Se publican en Releases con GitHub Actions.
- Órdenes nuevas: `ccb comprimir <carpeta>` (crea la copia junto a la carpeta) y `ccb extraer <copia>` sin destino («extraer aquí»). Opción `--pausa`.
- Partes de 4000 MB por defecto (`--parte 0` = una sola parte).
- Extracción en paralelo: con 12 GiB, de 115 s a 45 s.
- Compilación multiplataforma con .NET 8 (`src/ccb.csproj`) para Linux y macOS.

### Pruebas y documentación
- Comparativa automática frente a 13 formatos (tamaño, tiempos, memoria, integridad y recuperación tras daños), con pruebas `unittest` y CI en Windows y Linux.
- Prueba del restaurador web en Chromium con Playwright.
- Documentación: guía de uso, arquitectura, especificación en texto plano, análisis de la comparativa, autoría y guía para contribuir.

## Versión 1 (15 de diciembre de 2026)

- Formato CCB v1: fragmentos por contenido con deduplicación SHA-256, compresión según el tipo de archivo, partes independientes e índice `.ccbx`.
- `ccb.exe` (crear, extraer, verificar, listar), restaurador web en un solo HTML y pruebas en PowerShell.
