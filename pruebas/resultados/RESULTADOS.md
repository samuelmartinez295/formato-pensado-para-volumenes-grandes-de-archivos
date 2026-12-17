# Resultados automáticos de la comparativa

Medido el 2026-12-17 03:29 en Intel(R) Xeon(R) Processor @ 2.10GHz (4 hilos), Linux-6.18.44-fc-v2771-x86_64-with-glibc2.39, Python 3.13.18. Escala de datos 1.0, 3 pasada(s) por formato (se da la mediana). Se genera con `python pruebas/comparativa/comparar.py`.

Columnas: **Ratio** = original / comprimido (más es mejor). **MB/s** sobre el tamaño original. **Memoria** = pico del proceso más grande. **Íntegro** = la extracción es idéntica bit a bit (SHA-256 de cada archivo). **Tras daño** = % de archivos recuperados intactos tras sobrescribir 4 KB en mitad de los datos comprimidos. En negrita, el mejor de cada columna. ◆ = en la frontera de Pareto tamaño/tiempo de compresión.

## Análisis

- **Texto (CSV, registro, JSON):** CCB normal ocupa un 126 % más que el mejor (tar.xz -6); extrae a 195 MB/s frente a 466 MB/s del más rápido (tar.zst -19); tras dañar 4 KB recupera el 67 % de los archivos (el peor, tar.bz2 -9: 0 %).
- **Archivos únicos:** CCB normal ocupa un 3 % más que el mejor (tar.xz -6); extrae a 160 MB/s frente a 529 MB/s del más rápido (tar.zst -19 --long); tras dañar 4 KB recupera el 86 % de los archivos (el peor, tar.bz2 -9: 14 %).
- **Con copias y versiones:** CCB normal ocupa un 14 % más que el mejor (tar.zst -19 --long); extrae a 216 MB/s frente a 659 MB/s del más rápido (tar.zst -3); tras dañar 4 KB recupera el 80 % de los archivos (el peor, tar.bz2 -9: 27 %).
- **Muchos archivos pequeños:** CCB normal ocupa un 400 % más que el mejor (tar.bz2 -9); extrae a 4 MB/s frente a 75 MB/s del más rápido (tar.gz -6); tras dañar 4 KB recupera el 100 % de los archivos (el peor, tar.br -9: 0 %).
- **Multimedia ya comprimida:** CCB normal ocupa un 0 % más que el mejor (7z -mx5); extrae a 161 MB/s frente a 596 MB/s del más rápido (tar.lz4); tras dañar 4 KB recupera el 88 % de los archivos (el peor, tar.bz2 -9: 62 %).

## Texto (CSV, registro, JSON)

3 archivos, 30,3 MB: datos muy comprimibles y sin repeticiones lejanas.

| Formato | Tamaño | Ratio | Ahorro | Comprimir | Extraer | Memoria (c/x) | Íntegro | Tras daño |
|---|---:|---:|---:|---:|---:|---:|:-:|---:|
| tar.xz -6 ◆ | **1,9 MB** | 15,84 | 93,7 % | 18,89 s (2 MB/s) | 0,19 s (161 MB/s) | 176/48 MB | ✓ | 33 % |
| 7z -mx5 ◆ | 2,0 MB | 15,27 | 93,5 % | 9,61 s (3 MB/s) | 0,22 s (135 MB/s) | 197/38 MB | ✓ | 33 % |
| tar.zst -19 --long | 2,5 MB | 12,32 | 91,9 % | 36,06 s (1 MB/s) | 0,08 s (396 MB/s) | 125/35 MB | ✓ | 33 % |
| tar.zst -19 | 2,5 MB | 12,31 | 91,9 % | 36,23 s (1 MB/s) | **0,06 s (466 MB/s)** | 117/13 MB | ✓ | 33 % |
| tar.bz2 -9 ◆ | 2,6 MB | 11,52 | 91,3 % | 2,91 s (10 MB/s) | 0,75 s (40 MB/s) | 8/8 MB | ✓ | 0 % |
| tar.br -9 | 2,8 MB | 10,75 | 90,7 % | 3,72 s (8 MB/s) | 0,11 s (267 MB/s) | 81/19 MB | ✓ | 0 % |
| tar.zst -3 --long ◆ | 3,9 MB | 7,69 | 87,0 % | 0,16 s (186 MB/s) | 0,07 s (427 MB/s) | 169/35 MB | ✓ | 33 % |
| tar.zst -3 ◆ | 4,0 MB | 7,62 | 86,9 % | **0,08 s (390 MB/s)** | 0,07 s (448 MB/s) | 42/8 MB | ✓ | 33 % |
| zip -6 | 4,3 MB | 7,03 | 85,8 % | 0,61 s (49 MB/s) | 0,18 s (171 MB/s) | 8/8 MB | ✓ | **67 %** |
| tar.gz -6 | 4,3 MB | 7,03 | 85,8 % | 0,62 s (48 MB/s) | 0,18 s (167 MB/s) | 8/8 MB | ✓ | 33 % |
| CCB normal | 4,3 MB | 7,00 | 85,7 % | 0,26 s (116 MB/s) | 0,16 s (195 MB/s) | 74/62 MB | ✓ | **67 %** |
| CCB maximo | 4,3 MB | 7,00 | 85,7 % | 0,26 s (117 MB/s) | 0,16 s (192 MB/s) | 74/63 MB | ✓ | **67 %** |
| CCB rapido | 5,3 MB | 5,67 | 82,4 % | 0,18 s (165 MB/s) | 0,16 s (188 MB/s) | 77/62 MB | ✓ | **67 %** |
| tar.lz4 | 7,6 MB | 3,98 | 74,9 % | 0,11 s (284 MB/s) | 0,09 s (354 MB/s) | 8/8 MB | ✓ | 33 % |

## Archivos únicos

7 archivos, 44,6 MB: CSV y registro de texto, binario aleatorio y fotos, sin repeticiones.

| Formato | Tamaño | Ratio | Ahorro | Comprimir | Extraer | Memoria (c/x) | Íntegro | Tras daño |
|---|---:|---:|---:|---:|---:|---:|:-:|---:|
| tar.xz -6 ◆ | **32,7 MB** | 1,36 | 26,7 % | 12,36 s (4 MB/s) | 0,12 s (382 MB/s) | 266/94 MB | ✓ | 14 % |
| 7z -mx5 ◆ | 32,7 MB | 1,36 | 26,7 % | 5,65 s (8 MB/s) | 0,19 s (241 MB/s) | 197/83 MB | ✓ | **86 %** |
| tar.zst -19 | 33,0 MB | 1,35 | 26,1 % | 13,51 s (3 MB/s) | 0,09 s (500 MB/s) | 244/13 MB | ✓ | 71 % |
| tar.zst -19 --long | 33,0 MB | 1,35 | 26,0 % | 24,00 s (2 MB/s) | **0,08 s (529 MB/s)** | 170/49 MB | ✓ | 14 % |
| tar.br -9 ◆ | 33,1 MB | 1,35 | 25,9 % | 3,66 s (12 MB/s) | 0,13 s (339 MB/s) | 79/19 MB | ✓ | **86 %** |
| tar.bz2 -9 | 33,3 MB | 1,34 | 25,4 % | 5,27 s (8 MB/s) | 2,74 s (16 MB/s) | 8/8 MB | ✓ | 14 % |
| tar.zst -3 --long ◆ | 33,6 MB | 1,33 | 24,7 % | 0,18 s (242 MB/s) | 0,09 s (521 MB/s) | 193/49 MB | ✓ | 71 % |
| tar.zst -3 ◆ | 33,6 MB | 1,33 | 24,6 % | **0,10 s (455 MB/s)** | 0,09 s (503 MB/s) | 86/8 MB | ✓ | 71 % |
| zip -6 | 33,8 MB | 1,32 | 24,2 % | 1,27 s (35 MB/s) | 0,30 s (148 MB/s) | 8/8 MB | ✓ | **86 %** |
| tar.gz -6 | 33,8 MB | 1,32 | 24,2 % | 1,42 s (31 MB/s) | 0,29 s (153 MB/s) | 8/8 MB | ✓ | **86 %** |
| CCB normal | 33,9 MB | 1,32 | 24,2 % | 0,46 s (98 MB/s) | 0,28 s (160 MB/s) | 142/82 MB | ✓ | **86 %** |
| CCB maximo | 33,9 MB | 1,32 | 24,2 % | 0,47 s (95 MB/s) | 0,28 s (160 MB/s) | 132/81 MB | ✓ | **86 %** |
| CCB rapido | 34,3 MB | 1,30 | 23,2 % | 0,42 s (106 MB/s) | 0,30 s (147 MB/s) | 133/81 MB | ✓ | **86 %** |
| tar.lz4 | 35,3 MB | 1,27 | 21,0 % | 0,10 s (435 MB/s) | 0,09 s (516 MB/s) | 10/8 MB | ✓ | **86 %** |

## Con copias y versiones

15 archivos, 109,5 MB: lo anterior + una copia de la carpeta, versiones desplazadas y fotos repetidas.

| Formato | Tamaño | Ratio | Ahorro | Comprimir | Extraer | Memoria (c/x) | Íntegro | Tras daño |
|---|---:|---:|---:|---:|---:|---:|:-:|---:|
| tar.zst -19 --long ◆ | **33,0 MB** | 3,32 | 69,9 % | 16,88 s (6 MB/s) | 0,18 s (606 MB/s) | 317/114 MB | ✓ | 80 % |
| tar.zst -3 --long ◆ | 33,6 MB | 3,26 | 69,3 % | 0,25 s (444 MB/s) | 0,18 s (618 MB/s) | 260/114 MB | ✓ | 80 % |
| CCB normal | 37,7 MB | 2,90 | 65,6 % | 0,95 s (115 MB/s) | 0,51 s (216 MB/s) | 156/99 MB | ✓ | 80 % |
| CCB maximo | 37,7 MB | 2,90 | 65,6 % | 0,89 s (123 MB/s) | 0,51 s (214 MB/s) | 168/98 MB | ✓ | 80 % |
| CCB rapido | 38,2 MB | 2,87 | 65,2 % | 0,87 s (127 MB/s) | 0,52 s (211 MB/s) | 188/98 MB | ✓ | 80 % |
| 7z -mx5 | 73,1 MB | 1,50 | 33,3 % | 8,56 s (13 MB/s) | 0,25 s (440 MB/s) | 519/188 MB | ✓ | **93 %** |
| tar.xz -6 | 85,4 MB | 1,28 | 22,1 % | 17,15 s (6 MB/s) | 0,21 s (534 MB/s) | 556/162 MB | ✓ | 53 % |
| tar.zst -19 | 86,0 MB | 1,27 | 21,5 % | 19,77 s (6 MB/s) | 0,17 s (637 MB/s) | 523/13 MB | ✓ | 87 % |
| tar.br -9 | 86,4 MB | 1,27 | 21,2 % | 9,83 s (11 MB/s) | 0,31 s (354 MB/s) | 85/20 MB | ✓ | **93 %** |
| tar.bz2 -9 | 87,1 MB | 1,26 | 20,5 % | 12,66 s (9 MB/s) | 6,98 s (16 MB/s) | 8/8 MB | ✓ | 27 % |
| tar.zst -3 ◆ | 87,3 MB | 1,25 | 20,3 % | **0,15 s (753 MB/s)** | **0,17 s (659 MB/s)** | 97/8 MB | ✓ | 87 % |
| zip -6 | 88,0 MB | 1,25 | 19,7 % | 3,11 s (35 MB/s) | 0,71 s (155 MB/s) | 8/8 MB | ✓ | **93 %** |
| tar.gz -6 | 88,0 MB | 1,25 | 19,7 % | 3,39 s (32 MB/s) | 0,68 s (162 MB/s) | 8/8 MB | ✓ | **93 %** |
| tar.lz4 | 90,8 MB | 1,21 | 17,1 % | 0,22 s (501 MB/s) | 0,19 s (563 MB/s) | 10/9 MB | ✓ | **93 %** |

## Muchos archivos pequeños

3.001 archivos, 4,1 MB: miles de archivos de código de pocos KB y una carpeta vacía.

| Formato | Tamaño | Ratio | Ahorro | Comprimir | Extraer | Memoria (c/x) | Íntegro | Tras daño |
|---|---:|---:|---:|---:|---:|---:|:-:|---:|
| tar.bz2 -9 ◆ | **215 KB** | 19,49 | 94,9 % | 0,62 s (7 MB/s) | 0,17 s (24 MB/s) | 8/8 MB | ✓ | 38 % |
| tar.zst -19 --long | 306 KB | 13,70 | 92,7 % | 2,95 s (1 MB/s) | 0,06 s (70 MB/s) | 99/10 MB | ✓ | 46 % |
| tar.zst -19 | 306 KB | 13,70 | 92,7 % | 2,96 s (1 MB/s) | 0,06 s (67 MB/s) | 91/10 MB | ✓ | 46 % |
| tar.xz -6 | 316 KB | 13,26 | 92,5 % | 2,49 s (2 MB/s) | 0,06 s (68 MB/s) | 69/15 MB | ✓ | 50 % |
| 7z -mx5 | 366 KB | 11,44 | 91,3 % | 1,13 s (4 MB/s) | 0,10 s (43 MB/s) | 66/10 MB | ✓ | 53 % |
| tar.br -9 ◆ | 384 KB | 10,91 | 90,8 % | 0,31 s (13 MB/s) | 0,06 s (64 MB/s) | 35/9 MB | ✓ | 0 % |
| tar.gz -6 ◆ | 525 KB | 7,98 | 87,5 % | 0,15 s (28 MB/s) | **0,05 s (75 MB/s)** | 8/8 MB | ✓ | 50 % |
| tar.zst -3 --long ◆ | 558 KB | 7,51 | 86,7 % | 0,11 s (38 MB/s) | 0,06 s (70 MB/s) | 143/10 MB | ✓ | 46 % |
| tar.zst -3 ◆ | 563 KB | 7,45 | 86,6 % | 0,06 s (72 MB/s) | 0,06 s (66 MB/s) | 11/8 MB | ✓ | 46 % |
| CCB normal | 1,1 MB | 3,89 | 74,3 % | 0,32 s (13 MB/s) | 0,94 s (4 MB/s) | 73/55 MB | ✓ | **100 %** |
| CCB maximo | 1,1 MB | 3,89 | 74,3 % | 0,33 s (12 MB/s) | 0,97 s (4 MB/s) | 72/54 MB | ✓ | **100 %** |
| tar.lz4 ◆ | 1,1 MB | 3,68 | 72,8 % | **0,05 s (79 MB/s)** | 0,06 s (63 MB/s) | 8/8 MB | ✓ | 50 % |
| CCB rapido | 1,2 MB | 3,31 | 69,7 % | 0,25 s (16 MB/s) | 0,96 s (4 MB/s) | 73/55 MB | ✓ | **100 %** |
| zip -6 | 1,5 MB | 2,68 | 62,7 % | 0,16 s (25 MB/s) | 0,11 s (39 MB/s) | 8/8 MB | ✓ | 100 % |

## Multimedia ya comprimida

8 archivos, 46,0 MB: fotos, vídeo y .zip (bytes aleatorios con esas extensiones).

| Formato | Tamaño | Ratio | Ahorro | Comprimir | Extraer | Memoria (c/x) | Íntegro | Tras daño |
|---|---:|---:|---:|---:|---:|---:|:-:|---:|
| 7z -mx5 ◆ | **46,0 MB** | 1,00 | -0,0 % | 4,37 s (11 MB/s) | 0,13 s (350 MB/s) | 197/97 MB | ✓ | **88 %** |
| tar.zst -19 --long | 46,0 MB | 1,00 | -0,0 % | 16,75 s (3 MB/s) | 0,09 s (500 MB/s) | 185/50 MB | ✓ | 75 % |
| tar.zst -19 | 46,0 MB | 1,00 | -0,0 % | 8,92 s (5 MB/s) | 0,09 s (527 MB/s) | 258/12 MB | ✓ | 75 % |
| CCB rapido | 46,0 MB | 1,00 | -0,0 % | 0,26 s (174 MB/s) | 0,29 s (158 MB/s) | 92/70 MB | ✓ | **88 %** |
| CCB normal | 46,0 MB | 1,00 | -0,0 % | 0,27 s (172 MB/s) | 0,28 s (161 MB/s) | 89/71 MB | ✓ | **88 %** |
| CCB maximo ◆ | 46,0 MB | 1,00 | -0,0 % | 0,26 s (176 MB/s) | 0,29 s (160 MB/s) | 94/71 MB | ✓ | **88 %** |
| tar.br -9 | 46,0 MB | 1,00 | -0,0 % | 2,99 s (15 MB/s) | 0,12 s (395 MB/s) | 72/19 MB | ✓ | **88 %** |
| tar.zst -3 ◆ | 46,0 MB | 1,00 | -0,0 % | **0,08 s (584 MB/s)** | 0,08 s (559 MB/s) | 76/8 MB | ✓ | 75 % |
| tar.zst -3 --long | 46,0 MB | 1,00 | -0,0 % | 0,20 s (228 MB/s) | 0,10 s (473 MB/s) | 194/50 MB | ✓ | 75 % |
| zip -6 | 46,0 MB | 1,00 | -0,0 % | 1,31 s (35 MB/s) | 0,32 s (143 MB/s) | 8/8 MB | ✓ | **88 %** |
| tar.xz -6 | 46,0 MB | 1,00 | -0,0 % | 11,91 s (4 MB/s) | 0,09 s (502 MB/s) | 280/86 MB | ✓ | 62 % |
| tar.gz -6 | 46,0 MB | 1,00 | -0,0 % | 1,61 s (29 MB/s) | 0,30 s (153 MB/s) | 8/8 MB | ✓ | **88 %** |
| tar.lz4 | 46,0 MB | 1,00 | -0,0 % | 0,10 s (462 MB/s) | **0,08 s (596 MB/s)** | 10/8 MB | ✓ | **88 %** |
| tar.bz2 -9 | 46,2 MB | 1,00 | -0,4 % | 5,84 s (8 MB/s) | 3,53 s (13 MB/s) | 8/8 MB | ✓ | 62 % |

## Resumen de todos los conjuntos

Media geométrica sobre los conjuntos medidos (cada conjunto pesa lo mismo, sea grande o pequeño).

| Formato | Ratio medio | Comprimir (MB/s) | Extraer (MB/s) | Íntegro en todos |
|---|---:|---:|---:|:-:|
| tar.zst -19 --long | 3,77 | 2 | 339 | ✓ |
| tar.bz2 -9 | 3,27 | 8 | 20 | ✓ |
| tar.xz -6 | 3,26 | 3 | 257 | ✓ |
| 7z -mx5 | 3,24 | 7 | 185 | ✓ |
| tar.zst -19 | 3,11 | 3 | 350 | ✓ |
| tar.zst -3 --long | 3,02 | 177 | 340 | ✓ |
| tar.br -9 | 2,89 | 12 | 241 | ✓ |
| CCB normal | 2,53 | 78 | 86 | ✓ |
| CCB maximo | 2,53 | 78 | 85 | ✓ |
| tar.zst -3 | 2,48 | 355 | 353 | ✓ |
| tar.gz -6 | 2,47 | 33 | 137 | ✓ |
| CCB rapido | 2,34 | 91 | 83 | ✓ |
| zip -6 | 1,99 | 35 | 117 | ✓ |
| tar.lz4 | 1,86 | 296 | 329 | ✓ |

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
