# Resultados automáticos de la comparativa

Medido el 2026-12-17 02:44 en Intel(R) Xeon(R) Processor @ 2.10GHz (4 hilos), Linux-6.18.44-fc-v2771-x86_64-with-glibc2.39, Python 3.13.18. Escala de datos 1.0, 3 pasada(s) por formato (se da la mediana). Se genera con `python pruebas/comparativa/comparar.py`.

Columnas: **Ratio** = original / comprimido (más es mejor). **MB/s** sobre el tamaño original. **Memoria** = pico del proceso más grande. **Íntegro** = la extracción es idéntica bit a bit (SHA-256 de cada archivo). **Tras daño** = % de archivos recuperados intactos tras sobrescribir 4 KB en mitad de los datos comprimidos. En negrita, el mejor de cada columna. ◆ = en la frontera de Pareto tamaño/tiempo de compresión.

## Análisis

- **Texto (CSV, registro, JSON):** CCB normal ocupa un 128 % más que el mejor (tar.xz -6); extrae a 202 MB/s frente a 484 MB/s del más rápido (tar.zst -3); tras dañar 4 KB recupera el 67 % de los archivos (el peor, tar.bz2 -9: 0 %).
- **Archivos únicos:** CCB normal ocupa un 3 % más que el mejor (tar.xz -6); extrae a 161 MB/s frente a 535 MB/s del más rápido (tar.zst -3 --long); tras dañar 4 KB recupera el 86 % de los archivos (el peor, tar.bz2 -9: 14 %).
- **Con copias y versiones:** CCB normal ocupa un 14 % más que el mejor (tar.zst -19 --long); extrae a 214 MB/s frente a 653 MB/s del más rápido (tar.zst -3 --long); tras dañar 4 KB recupera el 80 % de los archivos (el peor, tar.bz2 -9: 27 %).
- **Muchos archivos pequeños:** CCB normal ocupa un 711 % más que el mejor (tar.bz2 -9); extrae a 5 MB/s frente a 75 MB/s del más rápido (tar.gz -6); tras dañar 4 KB recupera el 100 % de los archivos (el peor, tar.br -9: 0 %).
- **Multimedia ya comprimida:** CCB normal ocupa un 0 % más que el mejor (7z -mx5); extrae a 161 MB/s frente a 651 MB/s del más rápido (tar.lz4); tras dañar 4 KB recupera el 88 % de los archivos (el peor, tar.bz2 -9: 62 %).

## Texto (CSV, registro, JSON)

3 archivos, 30,3 MB: datos muy comprimibles y sin repeticiones lejanas.

| Formato | Tamaño | Ratio | Ahorro | Comprimir | Extraer | Memoria (c/x) | Íntegro | Tras daño |
|---|---:|---:|---:|---:|---:|---:|:-:|---:|
| tar.xz -6 ◆ | **1,9 MB** | 15,97 | 93,7 % | 18,55 s (2 MB/s) | 0,17 s (177 MB/s) | 176/48 MB | ✓ | 33 % |
| 7z -mx5 ◆ | 2,0 MB | 15,27 | 93,5 % | 8,85 s (3 MB/s) | 0,22 s (141 MB/s) | 197/38 MB | ✓ | 33 % |
| tar.bz2 -9 ◆ | 2,6 MB | 11,52 | 91,3 % | 2,85 s (11 MB/s) | 0,77 s (39 MB/s) | 8/8 MB | ✓ | 0 % |
| tar.zst -19 --long | 2,7 MB | 11,36 | 91,2 % | 36,21 s (1 MB/s) | 0,07 s (453 MB/s) | 125/35 MB | ✓ | 33 % |
| tar.zst -19 | 2,7 MB | 11,36 | 91,2 % | 35,46 s (1 MB/s) | 0,07 s (464 MB/s) | 117/13 MB | ✓ | 33 % |
| tar.br -9 | 2,8 MB | 10,75 | 90,7 % | 3,77 s (8 MB/s) | 0,11 s (274 MB/s) | 81/20 MB | ✓ | 0 % |
| tar.zst -3 --long ◆ | 3,9 MB | 7,69 | 87,0 % | 0,17 s (182 MB/s) | 0,07 s (434 MB/s) | 169/35 MB | ✓ | 33 % |
| tar.zst -3 ◆ | 4,0 MB | 7,62 | 86,9 % | **0,08 s (368 MB/s)** | **0,06 s (484 MB/s)** | 42/8 MB | ✓ | 33 % |
| zip -6 | 4,3 MB | 7,03 | 85,8 % | 0,59 s (51 MB/s) | 0,17 s (175 MB/s) | 8/8 MB | ✓ | **67 %** |
| tar.gz -6 | 4,3 MB | 7,03 | 85,8 % | 0,61 s (49 MB/s) | 0,18 s (172 MB/s) | 8/8 MB | ✓ | 33 % |
| CCB normal | 4,3 MB | 7,00 | 85,7 % | 0,25 s (123 MB/s) | 0,15 s (202 MB/s) | 71/61 MB | ✓ | **67 %** |
| CCB maximo | 4,3 MB | 7,00 | 85,7 % | 0,26 s (118 MB/s) | 0,15 s (204 MB/s) | 75/60 MB | ✓ | **67 %** |
| CCB rapido | 5,3 MB | 5,67 | 82,4 % | 0,18 s (172 MB/s) | 0,15 s (196 MB/s) | 75/63 MB | ✓ | **67 %** |
| tar.lz4 | 7,6 MB | 3,98 | 74,9 % | 0,10 s (301 MB/s) | 0,08 s (357 MB/s) | 8/8 MB | ✓ | 33 % |

## Archivos únicos

7 archivos, 44,6 MB: CSV y registro de texto, binario aleatorio y fotos, sin repeticiones.

| Formato | Tamaño | Ratio | Ahorro | Comprimir | Extraer | Memoria (c/x) | Íntegro | Tras daño |
|---|---:|---:|---:|---:|---:|---:|:-:|---:|
| tar.xz -6 ◆ | **32,7 MB** | 1,36 | 26,7 % | 12,23 s (4 MB/s) | 0,12 s (386 MB/s) | 265/95 MB | ✓ | 14 % |
| 7z -mx5 ◆ | 32,7 MB | 1,36 | 26,7 % | 5,65 s (8 MB/s) | 0,18 s (253 MB/s) | 197/83 MB | ✓ | **86 %** |
| tar.zst -19 | 33,0 MB | 1,35 | 26,1 % | 12,34 s (4 MB/s) | 0,08 s (535 MB/s) | 244/13 MB | ✓ | 71 % |
| tar.zst -19 --long | 33,0 MB | 1,35 | 26,0 % | 23,47 s (2 MB/s) | 0,09 s (521 MB/s) | 170/49 MB | ✓ | 14 % |
| tar.br -9 ◆ | 33,1 MB | 1,35 | 25,9 % | 3,49 s (13 MB/s) | 0,13 s (345 MB/s) | 79/19 MB | ✓ | **86 %** |
| tar.bz2 -9 | 33,3 MB | 1,34 | 25,4 % | 5,17 s (9 MB/s) | 2,81 s (16 MB/s) | 8/8 MB | ✓ | 14 % |
| tar.zst -3 --long ◆ | 33,6 MB | 1,33 | 24,7 % | 0,18 s (252 MB/s) | **0,08 s (535 MB/s)** | 193/49 MB | ✓ | 71 % |
| tar.zst -3 ◆ | 33,6 MB | 1,33 | 24,6 % | **0,08 s (577 MB/s)** | 0,09 s (518 MB/s) | 86/8 MB | ✓ | 71 % |
| zip -6 | 33,8 MB | 1,32 | 24,2 % | 1,30 s (34 MB/s) | 0,30 s (147 MB/s) | 8/8 MB | ✓ | **86 %** |
| tar.gz -6 | 33,8 MB | 1,32 | 24,2 % | 1,41 s (32 MB/s) | 0,29 s (156 MB/s) | 8/8 MB | ✓ | **86 %** |
| CCB normal | 33,9 MB | 1,32 | 24,2 % | 0,44 s (101 MB/s) | 0,28 s (161 MB/s) | 133/82 MB | ✓ | **86 %** |
| CCB maximo | 33,9 MB | 1,32 | 24,2 % | 0,42 s (106 MB/s) | 0,28 s (159 MB/s) | 141/81 MB | ✓ | **86 %** |
| CCB rapido | 34,3 MB | 1,30 | 23,2 % | 0,38 s (117 MB/s) | 0,28 s (161 MB/s) | 146/81 MB | ✓ | **86 %** |
| tar.lz4 | 35,3 MB | 1,27 | 21,0 % | 0,11 s (425 MB/s) | 0,08 s (530 MB/s) | 10/8 MB | ✓ | **86 %** |

## Con copias y versiones

15 archivos, 109,5 MB: lo anterior + una copia de la carpeta, versiones desplazadas y fotos repetidas.

| Formato | Tamaño | Ratio | Ahorro | Comprimir | Extraer | Memoria (c/x) | Íntegro | Tras daño |
|---|---:|---:|---:|---:|---:|---:|:-:|---:|
| tar.zst -19 --long ◆ | **33,0 MB** | 3,32 | 69,9 % | 15,27 s (7 MB/s) | 0,17 s (627 MB/s) | 317/114 MB | ✓ | 80 % |
| tar.zst -3 --long ◆ | 33,6 MB | 3,26 | 69,3 % | 0,23 s (481 MB/s) | **0,17 s (653 MB/s)** | 258/114 MB | ✓ | 80 % |
| CCB normal | 37,7 MB | 2,90 | 65,6 % | 0,92 s (120 MB/s) | 0,51 s (214 MB/s) | 208/99 MB | ✓ | 80 % |
| CCB maximo | 37,7 MB | 2,90 | 65,6 % | 0,89 s (123 MB/s) | 0,50 s (219 MB/s) | 169/112 MB | ✓ | 80 % |
| CCB rapido | 38,2 MB | 2,87 | 65,2 % | 0,89 s (124 MB/s) | 0,54 s (203 MB/s) | 214/99 MB | ✓ | 80 % |
| 7z -mx5 | 73,1 MB | 1,50 | 33,3 % | 7,84 s (14 MB/s) | 0,24 s (458 MB/s) | 519/188 MB | ✓ | **93 %** |
| tar.xz -6 | 85,4 MB | 1,28 | 22,0 % | 17,16 s (6 MB/s) | 0,23 s (484 MB/s) | 556/133 MB | ✓ | 53 % |
| tar.zst -19 | 86,0 MB | 1,27 | 21,5 % | 19,14 s (6 MB/s) | 0,17 s (631 MB/s) | 523/13 MB | ✓ | 87 % |
| tar.br -9 | 86,4 MB | 1,27 | 21,2 % | 9,14 s (12 MB/s) | 0,30 s (361 MB/s) | 85/20 MB | ✓ | **93 %** |
| tar.bz2 -9 | 87,1 MB | 1,26 | 20,5 % | 12,78 s (9 MB/s) | 6,92 s (16 MB/s) | 8/8 MB | ✓ | 27 % |
| tar.zst -3 ◆ | 87,3 MB | 1,25 | 20,3 % | **0,17 s (653 MB/s)** | 0,17 s (627 MB/s) | 96/8 MB | ✓ | 87 % |
| zip -6 | 88,0 MB | 1,25 | 19,7 % | 3,10 s (35 MB/s) | 0,72 s (151 MB/s) | 8/8 MB | ✓ | **93 %** |
| tar.gz -6 | 88,0 MB | 1,25 | 19,7 % | 3,41 s (32 MB/s) | 0,67 s (164 MB/s) | 8/8 MB | ✓ | **93 %** |
| tar.lz4 | 90,8 MB | 1,21 | 17,1 % | 0,21 s (523 MB/s) | 0,19 s (578 MB/s) | 10/9 MB | ✓ | **93 %** |

## Muchos archivos pequeños

3.001 archivos, 4,1 MB: miles de archivos de código de pocos KB y una carpeta vacía.

| Formato | Tamaño | Ratio | Ahorro | Comprimir | Extraer | Memoria (c/x) | Íntegro | Tras daño |
|---|---:|---:|---:|---:|---:|---:|:-:|---:|
| tar.bz2 -9 ◆ | **215 KB** | 19,48 | 94,9 % | 0,61 s (7 MB/s) | 0,17 s (24 MB/s) | 8/8 MB | ✓ | 38 % |
| tar.zst -19 --long | 306 KB | 13,70 | 92,7 % | 2,89 s (1 MB/s) | 0,06 s (67 MB/s) | 99/10 MB | ✓ | 46 % |
| tar.zst -19 | 306 KB | 13,70 | 92,7 % | 2,92 s (1 MB/s) | 0,06 s (67 MB/s) | 91/10 MB | ✓ | 46 % |
| tar.xz -6 | 316 KB | 13,26 | 92,5 % | 2,44 s (2 MB/s) | 0,06 s (70 MB/s) | 69/15 MB | ✓ | 50 % |
| 7z -mx5 | 366 KB | 11,44 | 91,3 % | 1,08 s (4 MB/s) | 0,09 s (46 MB/s) | 66/10 MB | ✓ | 53 % |
| tar.br -9 ◆ | 384 KB | 10,91 | 90,8 % | 0,32 s (13 MB/s) | 0,07 s (60 MB/s) | 35/9 MB | ✓ | 0 % |
| tar.gz -6 ◆ | 525 KB | 7,98 | 87,5 % | 0,15 s (28 MB/s) | **0,05 s (75 MB/s)** | 8/8 MB | ✓ | 50 % |
| tar.zst -3 --long ◆ | 558 KB | 7,51 | 86,7 % | 0,12 s (34 MB/s) | 0,06 s (70 MB/s) | 142/10 MB | ✓ | 46 % |
| tar.zst -3 ◆ | 563 KB | 7,45 | 86,6 % | 0,06 s (70 MB/s) | 0,07 s (62 MB/s) | 11/8 MB | ✓ | 46 % |
| tar.lz4 ◆ | 1,1 MB | 3,68 | 72,8 % | **0,05 s (80 MB/s)** | 0,06 s (65 MB/s) | 8/8 MB | ✓ | 50 % |
| zip -6 | 1,5 MB | 2,68 | 62,7 % | 0,16 s (25 MB/s) | 0,11 s (37 MB/s) | 8/8 MB | ✓ | 100 % |
| CCB normal | 1,7 MB | 2,40 | 58,4 % | 2,07 s (2 MB/s) | 0,86 s (5 MB/s) | 155/54 MB | ✓ | **100 %** |
| CCB maximo | 1,7 MB | 2,40 | 58,4 % | 2,21 s (2 MB/s) | 0,92 s (4 MB/s) | 157/54 MB | ✓ | **100 %** |
| CCB rapido | 1,8 MB | 2,33 | 57,0 % | 2,03 s (2 MB/s) | 0,93 s (4 MB/s) | 164/54 MB | ✓ | **100 %** |

## Multimedia ya comprimida

8 archivos, 46,0 MB: fotos, vídeo y .zip (bytes aleatorios con esas extensiones).

| Formato | Tamaño | Ratio | Ahorro | Comprimir | Extraer | Memoria (c/x) | Íntegro | Tras daño |
|---|---:|---:|---:|---:|---:|---:|:-:|---:|
| 7z -mx5 ◆ | **46,0 MB** | 1,00 | -0,0 % | 3,93 s (12 MB/s) | 0,12 s (375 MB/s) | 197/98 MB | ✓ | **88 %** |
| tar.zst -19 --long | 46,0 MB | 1,00 | -0,0 % | 15,64 s (3 MB/s) | 0,08 s (544 MB/s) | 185/50 MB | ✓ | 75 % |
| tar.zst -19 | 46,0 MB | 1,00 | -0,0 % | 8,01 s (6 MB/s) | 0,08 s (568 MB/s) | 258/13 MB | ✓ | 75 % |
| CCB rapido | 46,0 MB | 1,00 | -0,0 % | 0,27 s (171 MB/s) | 0,29 s (160 MB/s) | 93/70 MB | ✓ | **88 %** |
| CCB normal ◆ | 46,0 MB | 1,00 | -0,0 % | 0,27 s (173 MB/s) | 0,29 s (161 MB/s) | 92/71 MB | ✓ | **88 %** |
| CCB maximo | 46,0 MB | 1,00 | -0,0 % | 0,27 s (172 MB/s) | 0,29 s (160 MB/s) | 92/71 MB | ✓ | **88 %** |
| tar.br -9 | 46,0 MB | 1,00 | -0,0 % | 2,65 s (17 MB/s) | 0,11 s (426 MB/s) | 72/19 MB | ✓ | **88 %** |
| tar.zst -3 ◆ | 46,0 MB | 1,00 | -0,0 % | **0,08 s (583 MB/s)** | 0,08 s (570 MB/s) | 77/8 MB | ✓ | 75 % |
| tar.zst -3 --long | 46,0 MB | 1,00 | -0,0 % | 0,18 s (254 MB/s) | 0,09 s (528 MB/s) | 196/50 MB | ✓ | 75 % |
| zip -6 | 46,0 MB | 1,00 | -0,0 % | 1,29 s (36 MB/s) | 0,33 s (138 MB/s) | 8/8 MB | ✓ | **88 %** |
| tar.xz -6 | 46,0 MB | 1,00 | -0,0 % | 11,34 s (4 MB/s) | 0,09 s (498 MB/s) | 280/86 MB | ✓ | 62 % |
| tar.gz -6 | 46,0 MB | 1,00 | -0,0 % | 1,58 s (29 MB/s) | 0,30 s (155 MB/s) | 8/8 MB | ✓ | **88 %** |
| tar.lz4 | 46,0 MB | 1,00 | -0,0 % | 0,09 s (508 MB/s) | **0,07 s (651 MB/s)** | 10/8 MB | ✓ | **88 %** |
| tar.bz2 -9 | 46,2 MB | 1,00 | -0,4 % | 5,75 s (8 MB/s) | 3,46 s (13 MB/s) | 8/8 MB | ✓ | 62 % |

## Resumen de todos los conjuntos

Media geométrica sobre los conjuntos medidos (cada conjunto pesa lo mismo, sea grande o pequeño).

| Formato | Ratio medio | Comprimir (MB/s) | Extraer (MB/s) | Íntegro en todos |
|---|---:|---:|---:|:-:|
| tar.zst -19 --long | 3,71 | 2 | 351 | ✓ |
| tar.bz2 -9 | 3,27 | 8 | 20 | ✓ |
| tar.xz -6 | 3,26 | 3 | 258 | ✓ |
| 7z -mx5 | 3,24 | 7 | 195 | ✓ |
| tar.zst -19 | 3,06 | 3 | 359 | ✓ |
| tar.zst -3 --long | 3,02 | 181 | 355 | ✓ |
| tar.br -9 | 2,89 | 12 | 244 | ✓ |
| tar.zst -3 | 2,48 | 355 | 353 | ✓ |
| tar.gz -6 | 2,47 | 33 | 139 | ✓ |
| CCB normal | 2,30 | 55 | 88 | ✓ |
| CCB maximo | 2,30 | 55 | 87 | ✓ |
| CCB rapido | 2,18 | 61 | 85 | ✓ |
| zip -6 | 1,99 | 35 | 115 | ✓ |
| tar.lz4 | 1,86 | 307 | 341 | ✓ |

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
