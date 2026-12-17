"""Conjuntos de datos sintéticos y reproducibles para la comparativa.

Cada conjunto se genera siempre igual a partir de una semilla fija, así que dos máquinas
miden exactamente los mismos bytes. `escala` multiplica los tamaños (1.0 ≈ decenas de MB;
las pruebas automáticas usan 0.05 para tardar segundos).
"""
from __future__ import annotations

import hashlib
import os
import random
import shutil
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Conjunto:
    clave: str
    nombre: str
    descripcion: str
    ruta: Path              # carpeta que se comprime (su nombre es la raíz dentro del archivo)
    sintetico: bool = True


def _texto_facturas(n: int) -> str:
    estados = ("pagado", "pendiente", "devuelto")
    return "".join(
        f"{i};cliente {i % 7919};importe {i * 37 % 100003},{i % 100} EUR;estado {estados[i % 3]}\r\n"
        for i in range(n))


def _texto_registro(n: int) -> str:
    return "".join(
        f"2026-12-{1 + i % 28:02d} 10:{i % 60:02d}:00 INFO servicio[{i % 13}] petición {i} atendida en {i * 13 % 997} ms\n"
        for i in range(n))


def _json(rnd: random.Random, n: int) -> str:
    filas = []
    for i in range(n):
        filas.append('{"id": %d, "usuario": "u%05d", "activo": %s, "saldo": %.2f, "etiquetas": ["%s", "%s"]}'
                     % (i, rnd.randrange(50000), "true" if rnd.random() < 0.7 else "false",
                        rnd.uniform(-500, 5000), rnd.choice("abcdefgh") * 3, rnd.choice(("es", "en", "fr", "de"))))
    return "[\n" + ",\n".join(filas) + "\n]\n"


def _codigo(rnd: random.Random, i: int) -> str:
    palabras = ("valor", "total", "cliente", "fecha", "ruta", "datos", "bloque", "indice", "parte", "huella")
    lineas = [f"// archivo {i}: generado para la comparativa", "using System;", "", f"class Clase{i}", "{"]
    for k in range(rnd.randrange(5, 40)):
        a, b = rnd.choice(palabras), rnd.choice(palabras)
        lineas.append(f"    public int {a.capitalize()}{k}(int {b}) {{ return {b} * {rnd.randrange(1, 99)} + {k}; }}")
    lineas.append("}")
    return "\n".join(lineas) + "\n"


def _escribir(ruta: Path, datos: bytes | str) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(datos, str):
        datos = datos.encode("utf-8")
    ruta.write_bytes(datos)


def _base_unicos(d: Path, rnd: random.Random, escala: float) -> tuple[str, bytes]:
    """Lo mismo que New-Sintetico de Comparar.ps1: CSV, registro, binario aleatorio y fotos."""
    csv = _texto_facturas(max(1000, int(120_000 * escala)))
    _escribir(d / "Documentos" / "facturas.csv", csv)
    _escribir(d / "Registros" / "servicio.log", _texto_registro(max(1000, int(90_000 * escala))))
    binario = rnd.randbytes(max(64 * 1024, int(20 * 2**20 * escala)))
    _escribir(d / "Documentos" / "base.bin", binario)
    for k in range(1, 5):
        _escribir(d / "Fotos" / f"IMG_{k}.jpg", rnd.randbytes(max(32 * 1024, int(3 * 2**20 * escala))))
    return csv, binario


def _escribir_flujo(ruta: Path, rnd: random.Random, total: int, comprimible: bool, bloque: int = 64 << 20) -> None:
    """Escribe `total` bytes por bloques, sin tenerlos en memoria. Si es comprimible, cada byte toma solo
    16 valores (4 bits de entropía: se comprime a la mitad) y no hay repeticiones que un compresor pueda ver."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tabla = bytes(0x30 + (i & 15) for i in range(256))
    with open(ruta, "wb") as fh:
        quedan = total
        while quedan > 0:
            b = rnd.randbytes(min(bloque, quedan))
            fh.write(b.translate(tabla) if comprimible else b)
            quedan -= len(b)


def _grande(d: Path, rnd: random.Random, escala: float) -> None:
    """12 GiB con escala 1: vídeo, datos comprimibles, una copia de la carpeta y una versión desplazada."""
    gib = max(1 << 20, int((1 << 30) * 3 * escala))
    _escribir_flujo(d / "Vídeo" / "grabacion.mp4", rnd, gib, comprimible=False)
    _escribir_flujo(d / "Datos" / "base.bin", rnd, gib, comprimible=True)
    (d / "Datos (copia)").mkdir()
    shutil.copyfile(d / "Datos" / "base.bin", d / "Datos (copia)" / "base.bin")
    with open(d / "Datos" / "base_v2.bin", "wb") as sal, open(d / "Datos" / "base.bin", "rb") as ent:
        sal.write(b"cabecera nueva\n".ljust(4096, b"#"))
        shutil.copyfileobj(ent, sal, 64 << 20)


def generar(clave: str, destino: Path, escala: float = 1.0) -> Conjunto:
    """Genera el conjunto `clave` dentro de `destino` (se borra antes) y lo devuelve."""
    info = CONJUNTOS[clave]
    d = destino / clave
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    rnd = random.Random(f"ccb-2026-{clave}")

    if clave == "texto":
        _escribir(d / "facturas.csv", _texto_facturas(max(2000, int(200_000 * escala))))
        _escribir(d / "servicio.log", _texto_registro(max(2000, int(200_000 * escala))))
        _escribir(d / "usuarios.json", _json(rnd, max(500, int(60_000 * escala))))
    elif clave == "unicos":
        _base_unicos(d, rnd, escala)
    elif clave == "versiones":
        csv, binario = _base_unicos(d, rnd, escala)
        # Lo típico de una carpeta real: copias manuales, versiones con cambios al principio y fotos repetidas
        shutil.copytree(d / "Documentos", d / "Documentos (copia)")
        _escribir(d / "Documentos" / "facturas_v2.csv", "cabecera nueva;columna extra\r\n" + csv)
        _escribir(d / "Documentos" / "base_v2.bin", bytes(4096) + binario)
        (d / "Móvil").mkdir()
        for f in sorted((d / "Fotos").iterdir()):
            shutil.copyfile(f, d / "Móvil" / f.name)
    elif clave == "pequenos":
        n = max(200, int(3000 * escala))
        for i in range(n):
            _escribir(d / f"modulo{i % 25:02d}" / f"Clase{i}.cs", _codigo(rnd, i))
        (d / "vacia").mkdir()
        _escribir(d / "vacio.txt", b"")
    elif clave == "grande":
        _grande(d, rnd, escala)
    elif clave == "multimedia":
        # Datos ya comprimidos: CCB los guarda sin recomprimir; los demás intentan comprimirlos
        for k in range(1, 7):
            _escribir(d / "Fotos" / f"DSC_{k:04d}.jpg", rnd.randbytes(max(64 * 1024, int(4 * 2**20 * escala))))
        _escribir(d / "Vídeo" / "clip.mp4", rnd.randbytes(max(128 * 1024, int(16 * 2**20 * escala))))
        _escribir(d / "Paquetes" / "instalador.zip", rnd.randbytes(max(64 * 1024, int(6 * 2**20 * escala))))
    else:  # pragma: no cover - CONJUNTOS ya lo valida
        raise KeyError(clave)
    return Conjunto(clave, info[0], info[1], d)


CONJUNTOS: dict[str, tuple[str, str]] = {
    "texto": ("Texto (CSV, registro, JSON)", "datos muy comprimibles y sin repeticiones lejanas"),
    "unicos": ("Archivos únicos", "CSV y registro de texto, binario aleatorio y fotos, sin repeticiones"),
    "versiones": ("Con copias y versiones", "lo anterior + una copia de la carpeta, versiones desplazadas y fotos repetidas"),
    "pequenos": ("Muchos archivos pequeños", "miles de archivos de código de pocos KB y una carpeta vacía"),
    "multimedia": ("Multimedia ya comprimida", "fotos, vídeo y .zip (bytes aleatorios con esas extensiones)"),
    "grande": ("Grande (12 GiB)", "vídeo de 3 GiB, datos comprimibles de 3 GiB, una copia de la carpeta y una versión "
               "desplazada: repeticiones a varios GB de distancia"),
}

# Conjuntos que no se miden si no se piden (ocupan mucho disco y tiempo)
OPCIONALES = {"grande"}


def manifiesto(raiz: Path) -> dict[str, str]:
    """Ruta relativa -> SHA-256 (o '<dir>' para carpetas). Sirve para comprobar la integridad."""
    res: dict[str, str] = {}
    for dirpath, dirnames, filenames in os.walk(raiz):
        dirnames.sort()
        rel_dir = Path(dirpath).relative_to(raiz).as_posix()
        if rel_dir != ".":
            res[rel_dir + "/"] = "<dir>"
        for f in sorted(filenames):
            p = Path(dirpath) / f
            h = hashlib.sha256()
            with open(p, "rb") as fh:
                for trozo in iter(lambda: fh.read(1 << 20), b""):
                    h.update(trozo)
            res[(Path(rel_dir) / f).as_posix() if rel_dir != "." else f] = h.hexdigest()
    return res


def medir_carpeta(raiz: Path) -> tuple[int, int]:
    """(bytes, archivos)"""
    total = n = 0
    for dirpath, _, filenames in os.walk(raiz):
        for f in filenames:
            total += (Path(dirpath) / f).stat().st_size
            n += 1
    return total, n
