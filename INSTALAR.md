# Instalar CCB

Instalar CCB es tan sencillo como instalar WinRAR: descargas un archivo, le das doble clic y, desde ese momento, tienes **«Comprimir con CCB»** en el menú del botón derecho y puedes abrir las copias con doble clic.

## Windows: instalador (recomendado)

1. Entra en la página de **[Releases](../../releases/latest)** del repositorio.
2. Descarga **`CCB-Instalador-X.Y.Z.exe`**.
3. Dale doble clic y pulsa **Siguiente** hasta terminar. No pide permisos de administrador: se instala solo para tu usuario, en `%LOCALAPPDATA%\Programs\CCB`.
   - Si Windows muestra «Windows protegió su PC», pulsa **Más información → Ejecutar de todas formas**. Aparece porque el instalador no está firmado con un certificado de pago, no porque tenga nada malo.
4. Listo. Ya puedes:
   - **Comprimir:** botón derecho sobre una carpeta o archivo → **Comprimir con CCB**. Se crean `Carpeta.ccbx` y `Carpeta.001.ccb` al lado.
   - **Extraer:** doble clic sobre `Carpeta.ccbx` (o botón derecho → **Extraer aquí con CCB**). Se restaura en una carpeta nueva junto a la copia.
   - **Ver el contenido** o **Verificar la copia:** botón derecho sobre la copia.
   - **Restaurar desde el navegador:** menú Inicio → CCB → **Restaurar copia CCB (navegador)**.
   - **Usar la consola:** abre una consola nueva y escribe `ccb`.

En Windows 11 las opciones de CCB aparecen dentro de **«Mostrar más opciones»** del menú del botón derecho, como las de WinRAR o 7-Zip antiguos.

**Desinstalar:** Configuración → Aplicaciones → CCB → Desinstalar (o menú Inicio → CCB → Desinstalar CCB). Tus copias no se tocan.

## Windows: versión portable (sin instalador)

1. Descarga **`CCB-Windows-portable-X.Y.Z.zip`** de [Releases](../../releases/latest) y descomprímelo.
2. Doble clic en **`Instalar.cmd`**. Hace lo mismo que el instalador, sin administrador.
3. Para quitarlo: menú Inicio → CCB → **Desinstalar CCB**.

Si no quieres instalar nada, también puedes usar `ccb.exe` directamente desde esa carpeta.

## Windows: desde el código, sin descargar nada

Windows 10 y 11 ya traen el compilador de C#. Descarga el repositorio (botón **Code → Download ZIP**), descomprímelo y dale doble clic a **`instalador\Instalar.cmd`**: compila `ccb.exe` y lo instala.

## Linux y macOS

1. Descarga de [Releases](../../releases/latest) el paquete de tu sistema:
   - Linux de 64 bits: `ccb-linux-x64-X.Y.Z.tar.gz` (o `linux-arm64` para Raspberry Pi y ARM).
   - Mac con Apple Silicon (M1, M2…): `ccb-osx-arm64-X.Y.Z.tar.gz`; Mac con Intel: `ccb-osx-x64-X.Y.Z.tar.gz`.
2. Descomprímelo e instala:

   ```bash
   tar -xzf ccb-*.tar.gz
   sh ccb/instalar.sh
   ```

   Se instala en `~/.local/bin/ccb`, sin `sudo`. Si el instalador te lo indica, añade `~/.local/bin` a tu `PATH`.
3. Úsalo:

   ```bash
   ccb comprimir MiCarpeta          # crea MiCarpeta.ccbx y MiCarpeta.001.ccb
   ccb extraer MiCarpeta.ccbx       # restaura en «MiCarpeta (2)» junto a la copia
   ```

En macOS, si aparece «no se puede abrir porque procede de un desarrollador no identificado», ejecuta una vez `xattr -d com.apple.quarantine ~/.local/bin/ccb`.

**Desinstalar:** `sh ccb/instalar.sh --desinstalar`.

Con el SDK de .NET 8 instalado también puedes instalar desde el código: `sh instalador/instalar.sh`.

## Sin instalar nada: restaurar desde el navegador

Para **restaurar** una copia en cualquier equipo basta con abrir `Restaurar_CCB.html` (va en todos los paquetes) en Edge, Chrome, Firefox o Safari, y arrastrar las partes `.ccb` y el `.ccbx`. Funciona sin conexión.

## Qué se instala (y qué no)

Los instaladores solo copian lo necesario para usar CCB: `ccb`, el restaurador `Restaurar_CCB.html`, la licencia y la guía de uso. **Las pruebas no se instalan ni se ejecutan en tu equipo.** Son las pruebas estándar del proyecto: se quedan en la carpeta [`pruebas/`](pruebas/) del repositorio y se ejecutan automáticamente en GitHub Actions con cada cambio.

Tampoco van en los ZIP de **Code → Download ZIP** ni en el código fuente adjunto a cada versión. Si quieres alguna, ábrela en GitHub y descárgala a mano, o clona el repositorio con `git clone` (ver [CONTRIBUIR.md](CONTRIBUIR.md)).

## ¿Y después?

- [Guía de uso](docs/GUIA_DE_USO.md): todas las órdenes y opciones.
- [Qué hacer si una copia se daña](docs/GUIA_DE_USO.md#6-si-algo-se-daña).
