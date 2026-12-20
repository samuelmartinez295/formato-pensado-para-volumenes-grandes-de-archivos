# Formato CCB (Copia por fragmentos), versiones 1 y 2

*Idea original y diseño: Samuel (samuelmartinez295), desarrollado con Claude (Anthropic). Licencia MIT.*

Especificación completa del formato. Con este documento se puede escribir un restaurador en cualquier lenguaje sin depender de `ccb.exe`.

**Versiones.** La versión 2 solo añade los paquetes de archivos pequeños (registro PORCION, sección 4). Una copia se marca como versión 2 únicamente si los usa; si no, sigue siendo versión 1 y la leen los restauradores antiguos. La receta del índice (sección 8.1) y los registros RECETA son compatibles con la versión 1.

Todos los números son **little-endian**. Las rutas van en **UTF-8**, relativas, con `/` como separador.

## 1. Archivos de una copia

| Archivo | Contenido |
|---|---|
| `Nombre.001.ccb`, `Nombre.002.ccb`, … | Las partes con los datos. Cada una se puede leer por separado. |
| `Nombre.ccbx` | Índice opcional para listar y restaurar archivos sueltos sin recorrer las partes. Desde la revisión 2 lleva también la **receta** de cada archivo (sección 8.1), y hay una copia en la última parte. Si se pierde, se reconstruye leyendo las partes. |
| `Restaurar_CCB.html` | Restaurador que funciona en el navegador sin conexión. |

## 2. Cabecera de cada parte (32 bytes)

| Desplazamiento | Tamaño | Campo |
|---|---|---|
| 0 | 4 | Firma `CCB1` (ASCII) |
| 4 | 2 | Versión del formato: 1, o 2 si la copia tiene registros PORCION |
| 6 | 2 | Tamaño de esta cabecera = 32 |
| 8 | 16 | Identificador de la copia (igual en todas sus partes) |
| 24 | 4 | Número de esta parte (empieza en 1) |
| 28 | 4 | Total de partes (0 si la copia no se terminó) |

Las partes se ordenan por este número, no por el nombre del archivo. Por eso se pueden reconstruir aunque se renombren.

## 3. Registros

Después de la cabecera, cada parte contiene una secuencia de registros. **Ningún registro se reparte entre dos partes.** Cada registro tiene una cabecera fija de 16 bytes seguida de su contenido:

| Desplazamiento | Tamaño | Campo |
|---|---|---|
| 0 | 2 | Clase de registro (sección 4) |
| 2 | 2 | Tipo de archivo (sección 6) |
| 4 | 1 | Método: 0 = guardado tal cual, 1 = Deflate sin cabecera (RFC 1951). Reservados: 2 = Zstandard, 3 = LZMA2. |
| 5 | 3 | Opciones (reservado, 0). El bit 0 queda reservado para el cifrado. |
| 8 | 4 | Longitud del contenido en bytes |
| 12 | 4 | CRC-32 (IEEE, el de ZIP) de los bytes 0–11 de la cabecera seguidos del contenido |

El máximo de un fragmento es de 4 MiB, así que ningún contenido supera 4 MiB + 64 bytes.

## 4. Clases de registro

### 1 · ARCHIVO: empieza un archivo
| Tamaño | Campo |
|---|---|
| 4 | Identificador del archivo dentro de la copia |
| 8 | Tamaño original en bytes |
| 8 | Fecha de modificación: milisegundos desde 1970-01-01 UTC (con signo) |
| 4 | Atributos de Windows |
| 2 | Longitud de la ruta en bytes |
| n | Ruta (UTF-8) |

### 2 · DATOS: un fragmento del archivo
| Tamaño | Campo |
|---|---|
| 4 | Identificador del archivo |
| 8 | Posición del fragmento dentro del archivo original |
| 4 | Tamaño original del fragmento |
| n | Datos, comprimidos con el método de la cabecera |

### 3 · REFERENCIA: fragmento repetido (deduplicación)
Indica que el fragmento es idéntico a otro ya guardado y dónde encontrarlo.
| Tamaño | Campo |
|---|---|
| 4 | Identificador del archivo |
| 8 | Posición del fragmento dentro del archivo original |
| 4 | Tamaño original del fragmento |
| 4 | Parte donde está el registro DATOS original |
| 8 | Posición de ese registro dentro de la parte |

### 4 · FIN_ARCHIVO: termina un archivo
| Tamaño | Campo |
|---|---|
| 4 | Identificador del archivo |
| 32 | Huella del archivo (sección 5) |

### 5 · CARPETA: carpeta (también las vacías)
| Tamaño | Campo |
|---|---|
| 8 | Fecha de modificación (milisegundos desde 1970, UTC) |
| 4 | Atributos de Windows |
| 2 | Longitud de la ruta |
| n | Ruta (UTF-8) |

### 6 · RECETA: copia del índice dentro de la copia (revisión 2)
Va al final de la última parte, justo antes de FIN_COPIA. Contiene el archivo `.ccbx` completo (cabecera incluida), partido en trozos de 4 MiB como máximo para respetar el tamaño máximo de registro. Tipo = 0 y método = 0, así que su cabecera empieza por los bytes `06 00 00 00 00 00 00 00`: un restaurador puede encontrarla buscando esos bytes desde el final de la parte, aunque haya daños antes, y confirmarla con el CRC.
| Tamaño | Campo |
|---|---|
| 4 | Número de este trozo (empieza en 0) |
| 4 | Total de trozos |
| n | Bytes del `.ccbx` |

### 7 · PORCION: un archivo pequeño dentro de un paquete (versión 2)
Los archivos comprimibles de menos de 256 KiB no se comprimen uno a uno. Se juntan en un **paquete**: un registro DATOS normal con identificador de archivo 0, posición 0 y como tamaño original la suma de los archivos (256 KiB como máximo). Así Deflate aprovecha el parecido entre archivos. El paquete se escribe antes que los registros de sus archivos. Cada archivo pequeño lleva sus registros ARCHIVO y FIN_ARCHIVO de siempre, y en lugar de DATOS un PORCION:
| Tamaño | Campo |
|---|---|
| 4 | Identificador del archivo |
| 8 | Posición dentro del archivo original (siempre 0) |
| 4 | Tamaño del archivo |
| 4 | Parte donde está el paquete |
| 8 | Posición del registro DATOS del paquete |
| 4 | Desplazamiento del archivo dentro del paquete descomprimido |

Dos archivos pequeños iguales apuntan al mismo trozo del mismo paquete (deduplicación). Un restaurador debe ignorar los DATOS con identificador 0 cuando recorre las partes: son paquetes y solo se leen a través de un PORCION o de la receta.

### 255 · FIN_COPIA: último registro de la última parte
| Tamaño | Campo |
|---|---|
| 4 | Número de archivos |
| 4 | Número de carpetas |
| 8 | Bytes originales |
| 8 | Bytes ocupados por los datos guardados |
| 8 | Bytes ahorrados por fragmentos repetidos |

Los registros de un archivo van siempre seguidos: ARCHIVO, luego sus DATOS o REFERENCIA en orden de posición, y por último FIN_ARCHIVO. Un restaurador que ignore las clases que no conoce seguirá funcionando con versiones futuras.

## 5. Huella del archivo

Huella = SHA-256 de la concatenación de los SHA-256 de cada fragmento **sin comprimir**, en orden. Se puede comprobar fragmento a fragmento, sin tener el archivo entero en memoria. El archivo de 0 bytes tiene la huella SHA-256 de una cadena vacía.

## 6. Tipo de archivo (16 bits)

El byte alto es la categoría y el bajo la posición de la extensión en su lista (empezando en 1; 0 = extensión no listada). El tipo decide el método: las categorías "ya comprimido" se guardan tal cual. En el resto se intenta Deflate y, si no reduce al menos un 3 %, también se guarda tal cual.

| Cat. | Nombre | ¿Se comprime? | Extensiones, en orden |
|---|---|---|---|
| 0x00 | Otro | Sí | (cualquier otra) |
| 0x01 | Texto | Sí | txt csv log json xml html htm md ini cfg conf yml yaml ps1 bat cmd cs js ts py java c cpp h sql css svg reg |
| 0x02 | Documento | Sí | doc xls ppt rtf pub vsd wpd |
| 0x03 | Documento Office/ODF | No | docx xlsx pptx odt ods odp epub |
| 0x04 | PDF | Sí | pdf |
| 0x05 | Imagen sin comprimir | Sí | bmp tif tiff psd raw cr2 nef arw dng ico |
| 0x06 | Imagen comprimida | No | jpg jpeg png gif webp heic heif avif jxl |
| 0x07 | Audio sin comprimir | Sí | wav aiff aif |
| 0x08 | Audio comprimido | No | mp3 aac m4a ogg opus flac wma |
| 0x09 | Vídeo | No | mp4 mkv avi mov wmv webm m4v mpg mpeg |
| 0x0A | Archivo comprimido | No | zip 7z rar gz tgz xz zst bz2 cab ccb lz4 jar apk gguf |
| 0x0B | Programa | Sí | exe dll sys msi ocx |
| 0x0C | Base de datos o correo | Sí | db sqlite mdb accdb pst ost dbf sdf |
| 0x0D | Imagen de disco | Sí | iso vhd vhdx vmdk img qcow2 |

## 7. Fragmentación y deduplicación

- Las copias se reparten en partes de **4000 MB** por defecto (caben en FAT32 y en casi cualquier nube). `--parte MB` cambia el tamaño y `--parte 0` escribe una sola parte sin límite.
- Los archivos comprimibles de menos de 256 KiB van en paquetes (sección 4, PORCION). Se eligió 256 KiB porque Deflate solo mira 32 KiB hacia atrás: con paquetes mayores apenas se ganaba espacio y un daño se llevaba más archivos (medido con 3.000 archivos: paquetes de 4 MiB recuperaban el 61 % tras un daño; de 256 KiB, el 98 %, ocupando un 1 % más). `--sin-solido` los desactiva y la copia queda en la versión 1.

- Los archivos se cortan **por contenido** (hash *gear*, con un mínimo de 256 KiB, un máximo de 4 MiB y un tamaño medio de unos 1,25 MiB). Si se inserta texto al principio de un archivo, solo cambian los fragmentos de alrededor.
- Antes de guardar un fragmento se calcula su SHA-256. Si ya se guardó uno igual, se escribe un registro REFERENCIA en lugar de los datos.
- El restaurador no necesita saber cómo se cortó: solo junta los fragmentos.

## 8. Índice `.ccbx`

| Tamaño | Campo |
|---|---|
| 4 | Firma `CCBX` |
| 2 | Versión = 1 |
| 2 | Tamaño de la cabecera = 32 |
| 16 | Identificador de la copia |
| 4 | Total de partes |
| 4 | Número de entradas |
| 4 | Longitud del cuerpo comprimido |
| 4 | CRC-32 del cuerpo comprimido |
| n | Cuerpo comprimido con Deflate sin cabecera |

Cada entrada del cuerpo:

| Tamaño | Campo |
|---|---|
| 1 | Clase (1 = archivo, 5 = carpeta) |
| 2 | Tipo de archivo |
| 4 | Parte donde está su registro ARCHIVO o CARPETA |
| 8 | Posición de ese registro |
| 8 | Tamaño original |
| 8 | Fecha de modificación (milisegundos desde 1970, UTC) |
| 2 | Longitud de la ruta |
| n | Ruta (UTF-8) |

### 8.1 Receta (revisión 2)

Detrás de la última entrada, el cuerpo puede seguir con la receta. Los lectores de la revisión 1 leen solo las entradas y no ven el resto, así que **la versión de la cabecera sigue siendo 1** y la receta se reconoce por su firma.

| Tamaño | Campo |
|---|---|
| 4 | Firma `RCT1` |
| … | Una receta por cada entrada de clase archivo, en el mismo orden que las entradas |

Cada receta:

| Tamaño | Campo |
|---|---|
| 4 | Atributos de Windows |
| 4 | Parte donde está su registro FIN_ARCHIVO |
| 8 | Posición de ese registro |
| 4 | Número de fragmentos (k) |
| 20 × k | Fragmentos, en orden: parte (4), posición del registro DATOS que tiene los bytes (8), desplazamiento dentro de esos bytes una vez descomprimidos (4; 0 salvo en un paquete) y tamaño original (4). Para un fragmento repetido se anota directamente el DATOS original, no la REFERENCIA ni el PORCION |

Con la receta, cada archivo se reconstruye leyendo directamente sus fragmentos, sin recorrer la parte desde el principio. Un daño solo afecta a los archivos cuyos datos están en la zona dañada, no al resto de la parte. Para comprobar el resultado se usa la huella del registro FIN_ARCHIVO. Si ese registro también está dañado, basta con que cada fragmento tenga bien su CRC-32 y que el tamaño total coincida.

Cuesta 20 bytes por archivo y 20 por fragmento antes de comprimir, y se guarda dos veces (en el `.ccbx` y en los registros RECETA).

## 9. Reglas para restaurar con seguridad

- Rechazar rutas absolutas, con unidad (`C:`), vacías o con `.` o `..` como componente, y caracteres no válidos en Windows (`< > : " | ? *` y de control).
- Si un registro tiene el CRC mal, ignorarlo y marcar como dañado el archivo al que pertenece. Si su cabecera no es fiable (clase o longitud imposibles), saltar al principio de la parte siguiente. **Sin receta, un daño afecta como mucho al resto de esa parte.**
- Si hay receta (en el `.ccbx` o en los registros RECETA), reconstruir con ella los archivos dañados o que no aparecieron, y crear las carpetas del índice que falten. **Con receta, un daño solo afecta a los archivos cuyos datos estaban en la zona dañada.**
- Un archivo cuya huella no coincida, o al que le falten fragmentos, se guarda con el sufijo `.incompleto` y se avisa.

## 10. Limitaciones

- El único método implementado es Deflate (el que traen Windows y los navegadores). Comprime algo menos que zstd. Las ventajas del formato están en no recomprimir lo que ya está comprimido, en guardar una sola vez los fragmentos repetidos y en poder restaurar sin instalar nada.
- La deduplicación funciona dentro de una misma copia. Compartir fragmentos entre copias sucesivas (un repositorio) queda para una versión futura.
- No hay cifrado todavía (bit reservado).
- Al restaurar desde el navegador no se conservan las fechas de modificación, porque los navegadores no permiten cambiarlas.
