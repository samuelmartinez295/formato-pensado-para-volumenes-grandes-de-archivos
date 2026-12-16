# Comparativa automática

Mide CCB frente a otros formatos con datos reproducibles y genera un informe. Funciona en Linux, macOS y Windows con Python 3.10+ y sin dependencias de Python: usa los programas reales (`tar`, `gzip`, `xz`, `zstd`, `bzip2`, `brotli`, `lz4`, `zip`, `7z`). Los que no estén instalados se omiten.

```bash
# 1. Compilar CCB (Linux/macOS/Windows con el SDK de .NET 8+; en Windows también vale Compilar.ps1)
dotnet build src/ccb.csproj -c Release -o dist

# 2. Pruebas automáticas (≈10 s)
python -m unittest discover -s pruebas/comparativa -v

# 3. Comparativa
python pruebas/comparativa/comparar.py --rapido                 # ≈1 min, datos al 10 %
python pruebas/comparativa/comparar.py                          # completa: escala 1, 3 pasadas
python pruebas/comparativa/comparar.py --conjuntos versiones --formatos ccb zst xz
python pruebas/comparativa/comparar.py --real ~/Documentos --sin-resiliencia
```

El informe queda en `pruebas/resultados/`: `RESULTADOS.md` (para leer), `resultados.csv` (hoja de cálculo) y `resultados.json` (datos crudos, con todos los tiempos). Para usar otro `ccb`, define `CCB=/ruta/a/ccb`.

## Qué mide

| Medida | Cómo |
|---|---|
| Tamaño, ratio y ahorro | Suma de todo lo que escribe el formato (en CCB, partes + índice `.ccbx`) |
| Comprimir / extraer | Tiempo de pared de la orden real, mediana de N pasadas, y MB/s sobre el tamaño original |
| Memoria | Pico de memoria residente del proceso más grande (Linux/macOS; en Windows no se mide) |
| Integridad | SHA-256 de cada archivo extraído y lista de carpetas (también las vacías). Si algo no coincide, la prueba falla |
| Recuperación tras daño | Se sobrescriben 4 KB en mitad de los datos comprimidos (sin tocar el índice de CCB) y se cuenta qué % de archivos sale intacto |
| Frontera de Pareto | Formatos que ningún otro supera a la vez en tamaño y en tiempo de compresión (◆ en el informe) |

## Conjuntos de datos

Se generan siempre igual (semilla fija), así que dos máquinas miden los mismos bytes. `--escala` cambia el tamaño.

| Clave | Qué tiene | Qué pone a prueba |
|---|---|---|
| `texto` | CSV, registro y JSON | Compresión pura de texto |
| `unicos` | Texto, binario aleatorio y fotos, sin repeticiones | El caso desfavorable para CCB |
| `versiones` | Lo anterior + copia de la carpeta, versiones desplazadas y fotos repetidas | Deduplicación a distancia |
| `pequenos` | Miles de archivos de código de pocos KB y una carpeta vacía | Coste por archivo |
| `multimedia` | Fotos, vídeo y `.zip` (ya comprimidos) | No perder tiempo recomprimiendo |

## Pruebas automáticas (`test_comparativa.py`)

- **Datos:** los conjuntos son reproducibles y la escala funciona.
- **Medición:** la comparación de árboles detecta archivos que faltan, sobran o cambian; el daño se aplica donde debe; las tuberías y los códigos de salida se miden bien.
- **Integridad:** todos los formatos instalados devuelven los datos idénticos en tres conjuntos.
- **Regresiones de CCB:** con copias y versiones ocupa menos del 70 % que ZIP; sin repeticiones no pasa de ZIP + 3 %; no infla la multimedia; tras un daño recupera al menos el 80 % de los archivos.
- **Informe:** Markdown, CSV, JSON, negritas, Pareto y análisis automático.

## Por qué está hecha así

- **Programas reales y no bibliotecas de Python:** se mide lo que notaría una persona (incluido arrancar el proceso y la E/S), igual que `Comparar.ps1`.
- **Tuberías `tar | compresor`:** cada compresor se usa con sus propias opciones y versión, no con las que traiga compiladas `tar`.
- **Mediana de varias pasadas:** la primera pasada suele ser más lenta por la caché de disco; la mediana es estable frente a valores atípicos.
- **`tar.zst -19 --long` incluido a propósito:** es el rival justo de CCB en deduplicación, porque con ventana de 128 MB zstd también encuentra repeticiones lejanas.
- **Python solo con la biblioteca estándar:** se ejecuta en cualquier máquina y en CI sin instalar paquetes.
- **`Comparar.ps1` se mantiene:** sigue siendo la forma de medir en Windows sin instalar nada, con el `tar.exe` del sistema.
