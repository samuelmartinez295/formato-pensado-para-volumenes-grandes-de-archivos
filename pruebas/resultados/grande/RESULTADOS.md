# Resultados automáticos de la comparativa

Medido el 2026-12-17 02:02 en Intel(R) Xeon(R) Processor @ 2.10GHz (4 hilos), Linux-6.18.44-fc-v2771-x86_64-with-glibc2.39, Python 3.13.18. Escala de datos 1.0, 1 pasada(s) por formato (se da la mediana). Se genera con `python pruebas/comparativa/comparar.py`.

> Conjunto «grande» (12 GiB), 1 pasada. Las filas de CCB se midieron otra vez con la extracción en paralelo; el resto, justo antes en el mismo equipo. Se genera con `comparar.py --conjuntos grande --formatos "CCB normal" "CCB rapido" "tar.zst -3" tar.lz4 tar.gz --repeticiones 1`.

Columnas: **Ratio** = original / comprimido (más es mejor). **MB/s** sobre el tamaño original. **Memoria** = pico del proceso más grande. **Íntegro** = la extracción es idéntica bit a bit (SHA-256 de cada archivo). **Tras daño** = % de archivos recuperados intactos tras sobrescribir 4 KB en mitad de los datos comprimidos. En negrita, el mejor de cada columna. ◆ = en la frontera de Pareto tamaño/tiempo de compresión.

## Análisis

- **Grande (12 GiB):** CCB normal ocupa un 39 % menos que el mejor de los demás (tar.zst -3 --long); extrae a 252 MB/s frente a 402 MB/s del más rápido (tar.zst -3); tras dañar 4 KB recupera el 75 % de los archivos (el peor, tar.gz -6: 50 %).

## Grande (12 GiB)

4 archivos, 12,00 GB: vídeo de 3 GiB, datos comprimibles de 3 GiB, una copia de la carpeta y una versión desplazada: repeticiones a varios GB de distancia.

| Formato | Tamaño | Ratio | Ahorro | Comprimir | Extraer | Memoria (c/x) | Íntegro | Tras daño |
|---|---:|---:|---:|---:|---:|---:|:-:|---:|
| CCB normal ◆ | **4,71 GB** | 2,55 | 60,7 % | 132,27 s (93 MB/s) | 48,84 s (252 MB/s) | 196/199 MB | ✓ | **75 %** |
| CCB rapido ◆ | 4,75 GB | 2,52 | 60,4 % | 55,64 s (221 MB/s) | 45,30 s (271 MB/s) | 221/184 MB | ✓ | **75 %** |
| tar.zst -3 --long | 7,68 GB | 1,56 | 36,0 % | 296,41 s (41 MB/s) | 37,58 s (327 MB/s) | 2.202/2.053 MB | ✓ | 50 % |
| tar.zst -3 ◆ | 7,68 GB | 1,56 | 36,0 % | **33,72 s (364 MB/s)** | **30,54 s (402 MB/s)** | 104/8 MB | ✓ | 50 % |
| tar.gz -6 | 8,12 GB | 1,48 | 32,3 % | 601,47 s (20 MB/s) | 140,54 s (87 MB/s) | 8/8 MB | ✓ | 50 % |
| tar.lz4 | 12,00 GB | 1,00 | -0,0 % | 37,17 s (331 MB/s) | 33,90 s (362 MB/s) | 10/8 MB | ✓ | 50 % |

## Versiones de las herramientas

- `tar`: tar (GNU tar) 1.35
- `gzip`: gzip 1.12
- `xz`: xz (XZ Utils) 5.4.5
- `zstd`: *** Zstandard CLI (64-bit) v1.5.5, by Yann Collet ***
- `bzip2`: bzip2, a block-sorting file compressor.  Version 1.0.8, 13-Jul-2019.
- `brotli`: brotli 1.1.0
- `lz4`: *** LZ4 command line interface 64-bits v1.9.4, by Yann Collet ***
- `zip`: Copyright (c) 1990-2008 Info-ZIP - Type 'zip "-L"' for software license.
- `7z`: 7-Zip 23.01 (x64) : Copyright (c) 1999-2023 Igor Pavlov : 2023-06-20
- `dotnet`: 8.0.134
