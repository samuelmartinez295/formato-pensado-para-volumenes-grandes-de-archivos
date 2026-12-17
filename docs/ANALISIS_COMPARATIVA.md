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
| Es lento con muchos archivos pequeños | Comprime a 2 MB/s y extrae a 6 MB/s (tar.zst: 80–140 MB/s); ocupa 7,7 veces más que bz2 | **Sí, y es su punto más débil** |

## Puntos débiles, por orden de impacto

1. **Muchos archivos pequeños.** Cada archivo se comprime por separado con Deflate (como ZIP), así que no aprovecha el parecido entre archivos, y el coste por archivo es alto. Los formatos sólidos (tar.*, 7z) ocupan 3–7 veces menos.
2. **Texto.** Ocupa un 127 % más que xz y un 60 % más que `tar.zst -19`: es el límite de Deflate.
3. ~~**Recuperación dentro de una parte.**~~ **Resuelto con la receta** (ver más abajo). Antes, cuando el daño caía en una cabecera de registro, el lector saltaba al final de la parte y con muchos archivos pequeños se perdía la mitad (50 %).
4. **Velocidad de extracción.** 170–210 MB/s frente a 400–800 MB/s de zstd y lz4, porque se escribe archivo a archivo sin paralelizar.

## Mejoras recomendadas, en orden

| # | Mejora | Qué arregla | Esfuerzo | ¿Cambia el formato? |
|---|---|---|---|---|
| 1 | ✓ **Hecho, con la receta** (en lugar de solo resincronizar). **Resincronizar con el índice tras un daño**: el `.ccbx` ya guarda la posición de cada archivo; al encontrar una cabecera dañada, seguir en la siguiente posición conocida en lugar de saltar a la parte siguiente | Punto 3: debería acercarse al 100 % de ZIP | Bajo (solo el lector, también en el HTML) | No |
| 2 | **Agrupar archivos pequeños** en un solo fragmento comprimido (bloque sólido de hasta 4 MB) | Punto 1, y menos registros que escribir y verificar | Medio | Sí: nueva clase de registro (v1.1) |
| 3 | **Método 2 = zstd**, con decodificador WebAssembly en el restaurador | Punto 2: igualaría a `tar.zst` en texto y archivos únicos | Medio-alto | Sí: método nuevo, ya previsto en la especificación |
| 4 | **Extracción en paralelo** (descomprimir en varios hilos, escribir en orden) | Punto 4 | Medio | No |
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
