# Resultados de la comparativa

Medido el 2026-12-15 en Intel(R) Core(TM) i5-10210U CPU @ 1.60GHz (8 hilos), Windows 10.0.26300.0, con `tar.exe` de Windows (bsdtar 3.8.9 - libarchive 3.8.9 zlib/1.2.13.1-motley liblzma/5.8.3 bz2lib/1.0.8 libzstd/1.5.7 cng/2.0 libb2/bundled ).
Los tiempos incluyen leer y escribir en disco; son orientativos (una sola pasada). Se genera con `pruebas\Comparar.ps1`.

## Sintético: archivos únicos

7 archivos, 44,7 MB: CSV y registro de texto, binario aleatorio y fotos (sin repeticiones).

| Formato | Tamaño | Ahorro | Comprimir | Extraer |
|---|---:|---:|---:|---:|
| CCB normal | 33,8 MB | 24,3 % | 0,7 s | 0,5 s |
| CCB rápido | 34,3 MB | 23,4 % | 0,5 s | 0,5 s |
| tar.zst -3 | 33,6 MB | 24,8 % | 0,1 s | 0,1 s |
| tar.zst -9 | 33,2 MB | 25,7 % | 0,4 s | 0,1 s |
| tar.zst -19 | 33,0 MB | 26,2 % | 17,3 s | 0,1 s |
| **tar.xz -6** | 32,7 MB | 26,8 % | 13,6 s | 0,1 s |
| tar.gz -6 | 33,9 MB | 24,3 % | 1,1 s | 0,1 s |
| zip -6 | 33,8 MB | 24,3 % | 1,1 s | 0,1 s |

## Sintético: con copias y versiones

15 archivos, 109,6 MB: lo anterior + una copia de la carpeta, versiones con cambios al principio y fotos repetidas.

| Formato | Tamaño | Ahorro | Comprimir | Extraer |
|---|---:|---:|---:|---:|
| **CCB normal** | 34,9 MB | 68,1 % | 0,9 s | 0,9 s |
| CCB rápido | 35,4 MB | 67,7 % | 0,9 s | 0,9 s |
| tar.zst -3 | 87,3 MB | 20,4 % | 0,3 s | 0,2 s |
| tar.zst -9 | 86,5 MB | 21,1 % | 0,8 s | 0,2 s |
| tar.zst -19 | 85,5 MB | 22,0 % | 21,6 s | 0,2 s |
| tar.xz -6 | 85,1 MB | 22,4 % | 18,5 s | 0,3 s |
| tar.gz -6 | 88,0 MB | 19,7 % | 2,7 s | 0,2 s |
| zip -6 | 88,0 MB | 19,7 % | 2,9 s | 0,1 s |

## Real: C:\Program Files\Git

9550 archivos, 444,8 MB: carpeta del sistema, solo lectura.

| Formato | Tamaño | Ahorro | Comprimir | Extraer |
|---|---:|---:|---:|---:|
| CCB normal | 126,0 MB | 71,7 % | 18,3 s | 24,1 s |
| CCB rápido | 137,6 MB | 69,1 % | 16,1 s | 28,7 s |
| tar.zst -3 | 135,2 MB | 69,6 % | 3,6 s | 6,6 s |
| tar.zst -9 | 111,1 MB | 75,0 % | 7,9 s | 6,5 s |
| tar.zst -19 | 91,7 MB | 79,4 % | 53,7 s | 8,9 s |
| **tar.xz -6** | 89,6 MB | 79,9 % | 42,1 s | 11,9 s |
| tar.gz -6 | 146,4 MB | 67,1 % | 16,2 s | 8,0 s |
| zip -6 | 178,5 MB | 59,9 % | 20,0 s | 8,4 s |

## Real: C:\Windows\Microsoft.NET\Framework64\v4.0.30319

848 archivos, 212,2 MB: carpeta del sistema, solo lectura.

| Formato | Tamaño | Ahorro | Comprimir | Extraer |
|---|---:|---:|---:|---:|
| CCB normal | 75,7 MB | 64,3 % | 5,3 s | 4,4 s |
| CCB rápido | 83,3 MB | 60,7 % | 3,3 s | 5,0 s |
| tar.zst -3 | 70,9 MB | 66,6 % | 1,9 s | 1,1 s |
| tar.zst -9 | 65,4 MB | 69,2 % | 4,1 s | 1,2 s |
| tar.zst -19 | 57,6 MB | 72,8 % | 24,3 s | 1,1 s |
| **tar.xz -6** | 52,8 MB | 75,1 % | 22,0 s | 3,9 s |
| tar.gz -6 | 74,6 MB | 64,8 % | 7,7 s | 1,2 s |
| zip -6 | 75,9 MB | 64,2 % | 7,6 s | 1,1 s |
