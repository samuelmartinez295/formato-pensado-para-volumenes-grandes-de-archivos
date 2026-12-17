# Resultados automáticos de la comparativa

Medido el 2026-12-17 00:09 en Intel(R) Xeon(R) Processor @ 2.30GHz (4 hilos), Linux-6.18.44-fc-v2641-x86_64-with-glibc2.39, Python 3.13.18. Escala de datos 1.0, 3 pasada(s) por formato (se da la mediana). Se genera con `python pruebas/comparativa/comparar.py`.

> Tras añadir la receta se midieron de nuevo las filas de CCB: tamaño, ratio y recuperación tras daño son de la nueva medida. Los tiempos son los de la primera, porque una prueba A/B en el mismo equipo dio la misma velocidad con y sin receta y el equipo iba más lento en la segunda medida.

Columnas: **Ratio** = original / comprimido (más es mejor). **MB/s** sobre el tamaño original. **Memoria** = pico del proceso más grande. **Íntegro** = la extracción es idéntica bit a bit (SHA-256 de cada archivo). **Tras daño** = % de archivos recuperados intactos tras sobrescribir 4 KB en mitad de los datos comprimidos. En negrita, el mejor de cada columna. ◆ = en la frontera de Pareto tamaño/tiempo de compresión.

## Análisis

- **Texto (CSV, registro, JSON):** CCB normal ocupa un 127 % más que el mejor (tar.xz -6); extrae a 210 MB/s frente a 559 MB/s del más rápido (tar.zst -3); tras dañar 4 KB recupera el 67 % de los archivos (el peor, tar.bz2 -9: 0 %).
- **Archivos únicos:** CCB normal ocupa un 3 % más que el mejor (tar.xz -6); extrae a 195 MB/s frente a 613 MB/s del más rápido (tar.zst -19); tras dañar 4 KB recupera el 86 % de los archivos (el peor, tar.bz2 -9: 14 %).
- **Con copias y versiones:** CCB normal ocupa un 14 % más que el mejor (tar.zst -19 --long); extrae a 208 MB/s frente a 688 MB/s del más rápido (tar.zst -3); tras dañar 4 KB recupera el 80 % de los archivos (el peor, tar.bz2 -9: 27 %).
- **Muchos archivos pequeños:** CCB normal ocupa un 710 % más que el mejor (tar.bz2 -9); extrae a 6 MB/s frente a 83 MB/s del más rápido (tar.zst -19); tras dañar 4 KB recupera el 100 % de los archivos (el peor, tar.br -9: 0 %).
- **Multimedia ya comprimida:** CCB normal ocupa un 0 % más que el mejor (7z -mx5); extrae a 169 MB/s frente a 750 MB/s del más rápido (tar.lz4); tras dañar 4 KB recupera el 88 % de los archivos (el peor, tar.bz2 -9: 62 %).

## Texto (CSV, registro, JSON)

3 archivos, 30,3 MB: datos muy comprimibles y sin repeticiones lejanas.

| Formato | Tamaño | Ratio | Ahorro | Comprimir | Extraer | Memoria (c/x) | Íntegro | Tras daño |
|---|---:|---:|---:|---:|---:|---:|:-:|---:|
| tar.xz -6 ◆ | **1,9 MB** | 15,91 | 93,7 % | 17,48 s (2 MB/s) | 0,13 s (235 MB/s) | 176/48 MB | ✓ | 33 % |
| 7z -mx5 ◆ | 2,0 MB | 15,27 | 93,5 % | 10,24 s (3 MB/s) | 0,19 s (160 MB/s) | 197/38 MB | ✓ | 33 % |
| tar.zst -19 --long | 2,5 MB | 12,32 | 91,9 % | 29,39 s (1 MB/s) | 0,06 s (521 MB/s) | 125/35 MB | ✓ | 33 % |
| tar.zst -19 | 2,5 MB | 11,95 | 91,6 % | 29,44 s (1 MB/s) | 0,06 s (504 MB/s) | 117/13 MB | ✓ | 33 % |
| tar.bz2 -9 ◆ | 2,6 MB | 11,52 | 91,3 % | 2,11 s (14 MB/s) | 0,72 s (42 MB/s) | 8/8 MB | ✓ | 0 % |
| tar.br -9 | 2,8 MB | 10,75 | 90,7 % | 3,82 s (8 MB/s) | 0,11 s (287 MB/s) | 81/20 MB | ✓ | 0 % |
| tar.zst -3 ◆ | 4,0 MB | 7,62 | 86,9 % | **0,06 s (496 MB/s)** | **0,05 s (559 MB/s)** | 42/8 MB | ✓ | 33 % |
| zip -6 | 4,3 MB | 7,03 | 85,8 % | 0,44 s (68 MB/s) | 0,13 s (227 MB/s) | 8/8 MB | ✓ | **67 %** |
| tar.gz -6 | 4,3 MB | 7,03 | 85,8 % | 0,45 s (67 MB/s) | 0,14 s (222 MB/s) | 8/8 MB | ✓ | 33 % |
| CCB normal | 4,3 MB | 7,00 | 85,7 % | 0,19 s (156 MB/s) | 0,14 s (210 MB/s) | 73/45 MB | ✓ | **67 %** |
| CCB maximo | 4,3 MB | 7,00 | 85,7 % | 0,19 s (158 MB/s) | 0,15 s (196 MB/s) | 75/45 MB | ✓ | **67 %** |
| CCB rapido | 5,3 MB | 5,67 | 82,4 % | 0,13 s (237 MB/s) | 0,16 s (195 MB/s) | 71/42 MB | ✓ | **67 %** |
| tar.lz4 | 7,6 MB | 3,98 | 74,9 % | 0,07 s (406 MB/s) | 0,07 s (456 MB/s) | 8/8 MB | ✓ | 33 % |

## Archivos únicos

7 archivos, 44,6 MB: CSV y registro de texto, binario aleatorio y fotos, sin repeticiones.

| Formato | Tamaño | Ratio | Ahorro | Comprimir | Extraer | Memoria (c/x) | Íntegro | Tras daño |
|---|---:|---:|---:|---:|---:|---:|:-:|---:|
| tar.xz -6 ◆ | **32,7 MB** | 1,36 | 26,7 % | 13,33 s (3 MB/s) | 0,10 s (447 MB/s) | 266/93 MB | ✓ | 14 % |
| 7z -mx5 ◆ | 32,7 MB | 1,36 | 26,7 % | 5,31 s (8 MB/s) | 0,14 s (327 MB/s) | 197/83 MB | ✓ | **86 %** |
| tar.zst -19 | 33,0 MB | 1,35 | 26,1 % | 15,46 s (3 MB/s) | **0,07 s (613 MB/s)** | 244/13 MB | ✓ | 71 % |
| tar.zst -19 --long | 33,0 MB | 1,35 | 26,0 % | 26,27 s (2 MB/s) | 0,09 s (518 MB/s) | 170/49 MB | ✓ | 14 % |
| tar.br -9 ◆ | 33,1 MB | 1,35 | 25,9 % | 3,82 s (12 MB/s) | 0,11 s (394 MB/s) | 79/19 MB | ✓ | **86 %** |
| tar.bz2 -9 ◆ | 33,3 MB | 1,34 | 25,4 % | 3,78 s (12 MB/s) | 2,48 s (18 MB/s) | 8/8 MB | ✓ | 14 % |
| tar.zst -3 ◆ | 33,6 MB | 1,33 | 24,6 % | **0,07 s (629 MB/s)** | 0,08 s (578 MB/s) | 86/8 MB | ✓ | 71 % |
| zip -6 | 33,8 MB | 1,32 | 24,2 % | 0,91 s (49 MB/s) | 0,22 s (206 MB/s) | 8/8 MB | ✓ | **86 %** |
| tar.gz -6 | 33,8 MB | 1,32 | 24,2 % | 1,00 s (44 MB/s) | 0,22 s (202 MB/s) | 8/8 MB | ✓ | **86 %** |
| CCB normal | 33,9 MB | 1,32 | 24,2 % | 0,32 s (140 MB/s) | 0,23 s (195 MB/s) | 142/56 MB | ✓ | **86 %** |
| CCB maximo | 33,9 MB | 1,32 | 24,2 % | 0,33 s (135 MB/s) | 0,26 s (172 MB/s) | 142/56 MB | ✓ | **86 %** |
| CCB rapido | 34,3 MB | 1,30 | 23,2 % | 0,30 s (151 MB/s) | 0,25 s (182 MB/s) | 141/56 MB | ✓ | **86 %** |
| tar.lz4 | 35,3 MB | 1,27 | 21,0 % | 0,08 s (554 MB/s) | 0,07 s (602 MB/s) | 10/8 MB | ✓ | **86 %** |

## Con copias y versiones

15 archivos, 109,5 MB: lo anterior + una copia de la carpeta, versiones desplazadas y fotos repetidas.

| Formato | Tamaño | Ratio | Ahorro | Comprimir | Extraer | Memoria (c/x) | Íntegro | Tras daño |
|---|---:|---:|---:|---:|---:|---:|:-:|---:|
| tar.zst -19 --long ◆ | **33,0 MB** | 3,32 | 69,9 % | 17,17 s (6 MB/s) | 0,17 s (629 MB/s) | 317/114 MB | ✓ | 80 % |
| CCB normal ◆ | 37,7 MB | 2,90 | 65,6 % | 0,74 s (147 MB/s) | 0,53 s (208 MB/s) | 171/73 MB | ✓ | 80 % |
| CCB maximo | 37,7 MB | 2,90 | 65,6 % | 0,74 s (147 MB/s) | 0,53 s (208 MB/s) | 162/72 MB | ✓ | 80 % |
| CCB rapido ◆ | 38,2 MB | 2,87 | 65,2 % | 0,65 s (167 MB/s) | 0,55 s (198 MB/s) | 186/73 MB | ✓ | 80 % |
| 7z -mx5 | 73,1 MB | 1,50 | 33,3 % | 9,48 s (12 MB/s) | 0,21 s (521 MB/s) | 519/188 MB | ✓ | **93 %** |
| tar.xz -6 | 85,4 MB | 1,28 | 22,1 % | 18,78 s (6 MB/s) | 0,18 s (615 MB/s) | 556/132 MB | ✓ | 53 % |
| tar.zst -19 | 86,0 MB | 1,27 | 21,5 % | 21,80 s (5 MB/s) | 0,18 s (621 MB/s) | 523/13 MB | ✓ | 87 % |
| tar.br -9 | 86,4 MB | 1,27 | 21,2 % | 11,46 s (10 MB/s) | 0,29 s (376 MB/s) | 85/20 MB | ✓ | **93 %** |
| tar.bz2 -9 | 87,1 MB | 1,26 | 20,5 % | 10,53 s (10 MB/s) | 7,27 s (15 MB/s) | 8/8 MB | ✓ | 27 % |
| tar.zst -3 ◆ | 87,3 MB | 1,25 | 20,3 % | **0,14 s (784 MB/s)** | **0,16 s (688 MB/s)** | 100/8 MB | ✓ | 87 % |
| zip -6 | 88,0 MB | 1,25 | 19,7 % | 2,28 s (48 MB/s) | 0,52 s (212 MB/s) | 8/8 MB | ✓ | **93 %** |
| tar.gz -6 | 88,0 MB | 1,25 | 19,7 % | 2,51 s (44 MB/s) | 0,52 s (211 MB/s) | 8/8 MB | ✓ | **93 %** |
| tar.lz4 | 90,8 MB | 1,21 | 17,1 % | 0,19 s (565 MB/s) | 0,17 s (645 MB/s) | 10/9 MB | ✓ | **93 %** |

## Muchos archivos pequeños

3.001 archivos, 4,1 MB: miles de archivos de código de pocos KB y una carpeta vacía.

| Formato | Tamaño | Ratio | Ahorro | Comprimir | Extraer | Memoria (c/x) | Íntegro | Tras daño |
|---|---:|---:|---:|---:|---:|---:|:-:|---:|
| tar.bz2 -9 ◆ | **215 KB** | 19,47 | 94,9 % | 0,55 s (7 MB/s) | 0,28 s (14 MB/s) | 8/8 MB | ✓ | 38 % |
| tar.zst -19 --long | 306 KB | 13,70 | 92,7 % | 2,28 s (2 MB/s) | 0,05 s (81 MB/s) | 99/10 MB | ✓ | 46 % |
| tar.zst -19 | 306 KB | 13,70 | 92,7 % | 2,26 s (2 MB/s) | **0,05 s (83 MB/s)** | 91/10 MB | ✓ | 46 % |
| tar.xz -6 | 316 KB | 13,27 | 92,5 % | 2,68 s (2 MB/s) | 0,07 s (62 MB/s) | 69/15 MB | ✓ | 50 % |
| 7z -mx5 | 366 KB | 11,45 | 91,3 % | 0,92 s (4 MB/s) | 0,07 s (56 MB/s) | 66/10 MB | ✓ | 53 % |
| tar.br -9 ◆ | 384 KB | 10,91 | 90,8 % | 0,29 s (14 MB/s) | 0,06 s (70 MB/s) | 35/9 MB | ✓ | 0 % |
| tar.gz -6 ◆ | 525 KB | 7,99 | 87,5 % | 0,13 s (31 MB/s) | 0,05 s (78 MB/s) | 8/8 MB | ✓ | 50 % |
| tar.zst -3 ◆ | 562 KB | 7,46 | 86,6 % | 0,06 s (72 MB/s) | 0,06 s (65 MB/s) | 11/8 MB | ✓ | 46 % |
| tar.lz4 ◆ | 1,1 MB | 3,68 | 72,9 % | **0,05 s (84 MB/s)** | 0,06 s (64 MB/s) | 8/8 MB | ✓ | 50 % |
| zip -6 | 1,5 MB | 2,68 | 62,7 % | 0,13 s (32 MB/s) | 0,10 s (40 MB/s) | 8/8 MB | ✓ | 100 % |
| CCB normal | 1,7 MB | 2,40 | 58,4 % | 2,13 s (2 MB/s) | 0,71 s (6 MB/s) | 139/48 MB | ✓ | **100 %** |
| CCB maximo | 1,7 MB | 2,40 | 58,4 % | 1,82 s (2 MB/s) | 0,59 s (7 MB/s) | 150/48 MB | ✓ | **100 %** |
| CCB rapido | 1,8 MB | 2,33 | 57,0 % | 1,75 s (2 MB/s) | 0,66 s (6 MB/s) | 139/47 MB | ✓ | **100 %** |

## Multimedia ya comprimida

8 archivos, 46,0 MB: fotos, vídeo y .zip (bytes aleatorios con esas extensiones).

| Formato | Tamaño | Ratio | Ahorro | Comprimir | Extraer | Memoria (c/x) | Íntegro | Tras daño |
|---|---:|---:|---:|---:|---:|---:|:-:|---:|
| 7z -mx5 ◆ | **46,0 MB** | 1,00 | -0,0 % | 3,97 s (12 MB/s) | 0,11 s (418 MB/s) | 197/98 MB | ✓ | **88 %** |
| tar.zst -19 --long | 46,0 MB | 1,00 | -0,0 % | 18,76 s (2 MB/s) | 0,08 s (570 MB/s) | 185/50 MB | ✓ | 75 % |
| tar.zst -19 | 46,0 MB | 1,00 | -0,0 % | 10,18 s (5 MB/s) | 0,09 s (540 MB/s) | 258/13 MB | ✓ | 75 % |
| CCB rapido | 46,0 MB | 1,00 | -0,0 % | 0,22 s (213 MB/s) | 0,27 s (171 MB/s) | 89/68 MB | ✓ | **88 %** |
| CCB normal | 46,0 MB | 1,00 | -0,0 % | 0,23 s (203 MB/s) | 0,27 s (169 MB/s) | 88/68 MB | ✓ | **88 %** |
| CCB maximo ◆ | 46,0 MB | 1,00 | -0,0 % | 0,21 s (214 MB/s) | 0,25 s (182 MB/s) | 91/67 MB | ✓ | **88 %** |
| tar.br -9 | 46,0 MB | 1,00 | -0,0 % | 2,94 s (16 MB/s) | 0,11 s (436 MB/s) | 72/19 MB | ✓ | **88 %** |
| tar.zst -3 ◆ | 46,0 MB | 1,00 | -0,0 % | **0,08 s (566 MB/s)** | 0,09 s (495 MB/s) | 74/8 MB | ✓ | 75 % |
| zip -6 | 46,0 MB | 1,00 | -0,0 % | 0,94 s (49 MB/s) | 0,23 s (197 MB/s) | 8/8 MB | ✓ | **88 %** |
| tar.xz -6 | 46,0 MB | 1,00 | -0,0 % | 14,04 s (3 MB/s) | 0,12 s (383 MB/s) | 280/86 MB | ✓ | 62 % |
| tar.gz -6 | 46,0 MB | 1,00 | -0,0 % | 1,20 s (38 MB/s) | 0,24 s (194 MB/s) | 8/8 MB | ✓ | **88 %** |
| tar.lz4 | 46,0 MB | 1,00 | -0,0 % | 0,08 s (544 MB/s) | **0,06 s (750 MB/s)** | 10/8 MB | ✓ | **88 %** |
| tar.bz2 -9 | 46,2 MB | 1,00 | -0,4 % | 5,30 s (9 MB/s) | 4,26 s (11 MB/s) | 8/8 MB | ✓ | 62 % |

## Resumen de todos los conjuntos

Media geométrica sobre los conjuntos medidos (cada conjunto pesa lo mismo, sea grande o pequeño).

| Formato | Ratio medio | Comprimir (MB/s) | Extraer (MB/s) | Íntegro en todos |
|---|---:|---:|---:|:-:|
| tar.zst -19 --long | 3,77 | 2 | 379 | ✓ |
| tar.bz2 -9 | 3,27 | 10 | 18 | ✓ |
| tar.xz -6 | 3,26 | 3 | 274 | ✓ |
| 7z -mx5 | 3,24 | 7 | 229 | ✓ |
| tar.zst -19 | 3,09 | 3 | 386 | ✓ |
| tar.br -9 | 2,89 | 11 | 265 | ✓ |
| tar.zst -3 | 2,48 | 398 | 372 | ✓ |
| tar.gz -6 | 2,47 | 43 | 170 | ✓ |
| CCB normal | 2,30 | 66 | 96 | ✓ |
| CCB maximo | 2,30 | 69 | 97 | ✓ |
| CCB rapido | 2,18 | 78 | 94 | ✓ |
| zip -6 | 1,99 | 48 | 151 | ✓ |
| tar.lz4 | 1,86 | 357 | 386 | ✓ |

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
