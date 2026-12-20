## Novedades de la 0.3.0

- **Sacar un solo archivo es casi inmediato.** `ccb extraer --solo` va directo a lo que pides, sin leer toda la copia: sacar un archivo pequeño de una copia de 4,9 GB en un USB pasa de 55-61 s a 0,2 s.
- **`--nivel maximo` comprime más en Linux y macOS:** un 8 % menos con texto y un 5 % con archivos pequeños, a cambio de tardar más. En Windows comprime igual que `normal`, y ahora lo avisa.
- **Los modelos de IA `gguf` se copian con unas 7 veces menos procesador,** porque ya no se intenta comprimirlos. Con los modelos cuantizados de la prueba, la copia ocupa entre un 0,7 % y un 1,7 % más; con uno sin cuantizar, la diferencia sería mayor.

El formato no cambia: la 0.2.0 lee las copias de la 0.3.0, y al revés.

## Descargas

| Sistema | Archivo | Cómo instalar |
|---|---|---|
| **Windows** (recomendado) | `CCB-Instalador-*.exe` | Doble clic y **Siguiente**. Añade «Comprimir con CCB» y «Extraer aquí con CCB» al botón derecho. |
| Windows, portable | `CCB-Windows-portable-*.zip` | Descomprimir y doble clic en `Instalar.cmd`, o usar `ccb.exe` directamente. |
| Linux x64 / ARM64 | `ccb-linux-*.tar.gz` | `tar -xzf ccb-*.tar.gz && sh ccb/instalar.sh` |
| macOS Apple Silicon / Intel | `ccb-osx-*.tar.gz` | `tar -xzf ccb-*.tar.gz && sh ccb/instalar.sh` |

Instrucciones paso a paso: [INSTALAR.md](https://github.com/samuelmartinez295/formato-pensado-para-volumenes-grandes-de-archivos/blob/main/INSTALAR.md). Cambios: [CHANGELOG.md](https://github.com/samuelmartinez295/formato-pensado-para-volumenes-grandes-de-archivos/blob/main/CHANGELOG.md).

CCB es un formato experimental: no lo uses como única copia de datos importantes.

Idea original y diseño de Samuel (samuelmartinez295), desarrollado con Claude (Anthropic). Licencia MIT.
