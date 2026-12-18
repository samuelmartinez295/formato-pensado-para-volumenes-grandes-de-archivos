#!/bin/sh
# Instala CCB para el usuario actual en Linux o macOS (sin sudo):
#   ~/.local/bin/ccb                       programa
#   ~/.local/share/ccb/Restaurar_CCB.html  restaurador para el navegador
# Usa el binario «ccb» que venga junto a este script (paquete de Releases) o, si no hay,
# lo compila con el SDK de .NET 8 (dotnet). Desinstalar: sh instalar.sh --desinstalar
set -e
AQUI=$(cd "$(dirname "$0")" && pwd)
RAIZ=$(cd "$AQUI/.." && pwd)
BIN="${PREFIX:-$HOME/.local}/bin"
DATOS="${PREFIX:-$HOME/.local}/share/ccb"

if [ "$1" = "--desinstalar" ]; then
    rm -f "$BIN/ccb"; rm -rf "$DATOS"
    echo "CCB desinstalado. Tus copias .ccb y .ccbx no se han tocado."
    exit 0
fi

buscar() { for d in "$AQUI" "$RAIZ" "$RAIZ/web"; do [ -f "$d/$1" ] && { echo "$d/$1"; return 0; }; done; return 1; }

mkdir -p "$BIN" "$DATOS"
if EXE=$(buscar ccb) && [ -x "$EXE" ] && [ ! -f "$(dirname "$EXE")/ccb.dll" ]; then
    cp "$EXE" "$BIN/ccb"
elif command -v dotnet >/dev/null 2>&1 && [ -f "$RAIZ/src/ccb.csproj" ]; then
    echo "Compilando ccb con dotnet..."
    dotnet publish "$RAIZ/src/ccb.csproj" -c Release --self-contained -p:PublishSingleFile=true \
        -p:InvariantGlobalization=true -p:EnableCompressionInSingleFile=true -o "$DATOS/compilado" >/dev/null
    cp "$DATOS/compilado/ccb" "$BIN/ccb"; rm -rf "$DATOS/compilado"
else
    echo "No hay un binario ccb junto a este script ni el SDK de .NET 8 (dotnet) para compilarlo." >&2
    echo "Descarga el paquete para tu sistema desde la página de Releases del repositorio." >&2
    exit 1
fi
chmod +x "$BIN/ccb"
for f in Restaurar_CCB.html LICENSE AUTORES.md GUIA_DE_USO.md; do
    if F=$(buscar "$f") || { [ -f "$RAIZ/docs/$f" ] && F="$RAIZ/docs/$f"; }; then cp "$F" "$DATOS/"; fi
done

echo "CCB instalado en $BIN/ccb"
echo " - Comprimir una carpeta:  ccb comprimir MiCarpeta     (crea MiCarpeta.ccbx y MiCarpeta.001.ccb)"
echo " - Extraer aquí:           ccb extraer MiCarpeta.ccbx"
echo " - Restaurar en el navegador: abre $DATOS/Restaurar_CCB.html"
case ":$PATH:" in *":$BIN:"*) ;; *) echo " - Añade $BIN a tu PATH, por ejemplo: echo 'export PATH=\"$BIN:\$PATH\"' >> ~/.profile";; esac
