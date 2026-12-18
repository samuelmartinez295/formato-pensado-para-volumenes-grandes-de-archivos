# Cómo contribuir

Gracias por tu interés en CCB. Cualquier ayuda es bienvenida: probar el formato, informar de errores, mejorar la documentación o el código.

## Antes de empezar

- Lee la [guía de uso](docs/GUIA_DE_USO.md) y la [arquitectura](docs/ARQUITECTURA.md).
- Para cambios en el formato binario, lee la [especificación](docs/ESPECIFICACION.md) y abre primero una *issue* para comentarlo.

## Reglas del proyecto

1. **`src/Ccb.cs` sigue siendo un solo archivo de C# 5**, compilable con el `csc.exe` de .NET Framework (`Compilar.ps1`) y con .NET 8 (`src/ccb.csproj`). Sin paquetes externos.
2. **El restaurador web es un solo HTML sin dependencias ni conexiones de red.**
3. **Todo cambio del formato va en las dos implementaciones** (C# y HTML) y en la especificación (`ESPECIFICACION.md` y el TXT).
4. **Compatibilidad:** un lector nuevo debe leer las copias antiguas. Si un lector antiguo pudiera restaurar mal una copia nueva, sube la versión de la cabecera, para que la rechace con un mensaje claro.
5. **Mide antes de decir que algo mejora:** pasa la comparativa (`pruebas/comparativa/comparar.py`) y anota el resultado en `docs/ANALISIS_COMPARATIVA.md`.
6. Código, comentarios y documentación en español.

## Probar los cambios

Las pruebas están en `pruebas/` y no se instalan con CCB ni van en los ZIP de descarga (`export-ignore` en `.gitattributes`). Para tenerlas, clona el repositorio:

```bash
git clone https://github.com/samuelmartinez295/formato-pensado-para-volumenes-grandes-de-archivos.git
```

Después:

```bash
dotnet build src/ccb.csproj -c Release -o dist
python -m unittest discover -s pruebas/comparativa -v
python pruebas/comparativa/comparar.py --rapido
```

En Windows, además:

```powershell
powershell -ExecutionPolicy Bypass -File .\Compilar.ps1
powershell -ExecutionPolicy Bypass -File .\pruebas\Probar.ps1
```

La CI de GitHub Actions ejecuta todo esto en Windows y Linux en cada *pull request*.

## Licencia de las contribuciones

Al contribuir aceptas que tu aportación se publique con la [licencia MIT](LICENSE) del proyecto, y que se conserve el aviso de autoría original. Si quieres, añade tu nombre a [AUTORES.md](AUTORES.md).
