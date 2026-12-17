"""Adaptadores de formato: cómo comprimir y extraer una carpeta con cada herramienta.

Cada formato se ejecuta con su programa de línea de órdenes real (no con bibliotecas de Python),
para medir lo mismo que mediría una persona. Si falta el programa, el formato se omite.
Los formatos tar.* se miden como tubería `tar -cf - | compresor`, igual que `tar -I`.
"""
from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

ES_WINDOWS = platform.system() == "Windows"
RAIZ_REPO = Path(__file__).resolve().parents[2]
HILOS = os.cpu_count() or 1


# ---------------------------------------------------------------- medición de procesos
@dataclass
class Medida:
    segundos: float
    rc: int
    memoria_mb: float | None      # pico de memoria residente del proceso más grande (None si no se puede medir)
    error: str = ""


LANZADOR = Path(__file__).resolve().parent / "lanzador.py"
MIDE_MEMORIA = hasattr(os, "fork") and hasattr(os, "wait4")


def _leer_memoria(archivo: Path) -> float | None:
    """Pico de memoria en MB que escribió lanzador.py (macOS lo da en bytes, Linux en KB)."""
    try:
        v = int(archivo.read_text())
    except (OSError, ValueError):
        return None
    finally:
        archivo.unlink(missing_ok=True)
    return v / (2**20 if platform.system() == "Darwin" else 1024)


def ejecutar(ordenes: list[list[str]], cwd: Path | None = None, stdin_archivo: Path | None = None,
             stdout_archivo: Path | None = None, tiempo_max: float = 1800) -> Medida:
    """Ejecuta una orden o una tubería (o1 | o2 | ...) y mide el tiempo de pared y la memoria."""
    import tempfile
    procesos: list[subprocess.Popen] = []
    memorias: list[Path] = []
    entrada = open(stdin_archivo, "rb") if stdin_archivo else subprocess.DEVNULL
    salida = open(stdout_archivo, "wb") if stdout_archivo else subprocess.DEVNULL
    t0 = time.perf_counter()
    try:
        anterior = entrada
        for i, orden in enumerate(ordenes):
            ultimo = i == len(ordenes) - 1
            if MIDE_MEMORIA:
                fd, nombre = tempfile.mkstemp(prefix="ccb-mem-")
                os.close(fd)
                memorias.append(Path(nombre))
                orden = [sys.executable, "-I", "-S", str(LANZADOR), nombre] + list(orden)
            p = subprocess.Popen(orden, cwd=cwd, stdin=anterior,
                                 stdout=salida if ultimo else subprocess.PIPE,
                                 stderr=subprocess.PIPE if ultimo else subprocess.DEVNULL)
            if i > 0 and procesos[-1].stdout:
                procesos[-1].stdout.close()      # para que el anterior reciba SIGPIPE si este termina
            procesos.append(p)
            anterior = p.stdout
        err = b""
        if procesos[-1].stderr:
            err = procesos[-1].stderr.read()
            procesos[-1].stderr.close()
        rcs = [p.wait() for p in procesos]
        dt = time.perf_counter() - t0
        mems = [m for m in (_leer_memoria(a) for a in memorias) if m is not None]
        rc = next((r for r in rcs if r not in (0,)), 0)
        return Medida(dt, rc, max(mems) if mems else None, err.decode("utf-8", "replace")[-500:])
    finally:
        for a in memorias:
            a.unlink(missing_ok=True)
        for p in procesos:
            if p.poll() is None:
                p.kill()
            for flujo in (p.stdout, p.stderr):
                if flujo and not flujo.closed:
                    flujo.close()
        if stdin_archivo:
            entrada.close()
        if stdout_archivo:
            salida.close()


# ---------------------------------------------------------------- formatos
@dataclass
class Formato:
    nombre: str
    familia: str                     # ccb, tar, zip, 7z
    requiere: list[str]
    comprimir: Callable[[Path, str, Path, dict], Medida]   # (padre, hoja, carpeta_salida, opciones)
    extraer: Callable[[Path, Path], Medida]                 # (carpeta_salida, destino)
    deduplica: bool = False
    notas: str = ""
    extra: dict = field(default_factory=dict)

    def disponible(self) -> bool:
        return all(_programa(r) for r in self.requiere)


def _programa(nombre: str) -> str | None:
    if nombre == "ccb":
        return " ".join(orden_ccb()) if orden_ccb() else None
    if nombre == "tar":
        return " ".join(orden_tar())
    return shutil.which(nombre)


def orden_tar() -> list[str]:
    # En Windows, el tar de Git (GNU) trata "C:" como un servidor remoto: se usa el bsdtar del sistema
    if ES_WINDOWS:
        return [str(Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "tar.exe")]
    return ["tar"]


def orden_ccb() -> list[str] | None:
    """CCB: variable CCB, o dist/ccb.exe (Compilar.ps1), o dist/ccb (dotnet build), o dotnet dist/ccb.dll."""
    if os.environ.get("CCB"):
        return os.environ["CCB"].split("|")
    dist = RAIZ_REPO / "dist"
    for c in (dist / "ccb.exe", dist / "ccb"):
        if c.is_file() and os.access(c, os.X_OK):
            return [str(c)]
    if (dist / "ccb.dll").is_file() and shutil.which("dotnet"):
        return ["dotnet", str(dist / "ccb.dll")]
    return None


def _archivo_unico(salida: Path) -> Path:
    archivos = [p for p in salida.iterdir() if p.is_file()]
    if len(archivos) != 1:
        raise RuntimeError(f"se esperaba un archivo en {salida}, hay {len(archivos)}")
    return archivos[0]


def _ccb(nivel: str) -> Formato:
    def comprimir(padre: Path, hoja: str, salida: Path, op: dict) -> Medida:
        orden = orden_ccb() + ["crear", str(salida / "copia"), "--nivel", nivel]
        if op.get("parte_mb"):
            orden += ["--parte", str(op["parte_mb"])]
        return ejecutar([orden + ["-C", str(padre), hoja]])

    def extraer(salida: Path, destino: Path) -> Medida:
        indice = salida / "copia.ccbx"
        origen = indice if indice.exists() else sorted(salida.glob("*.ccb"))[0]
        return ejecutar([orden_ccb() + ["extraer", str(origen), str(destino)]])

    return Formato(f"CCB {nivel}", "ccb", ["ccb"], comprimir, extraer, deduplica=True,
                   notas="fragmentos por contenido + Deflate; partes independientes")


def _tar(nombre: str, ext: str, comp: list[str], descomp: list[str], notas: str = "") -> Formato:
    def comprimir(padre: Path, hoja: str, salida: Path, op: dict) -> Medida:
        return ejecutar([orden_tar() + ["-cf", "-", "-C", str(padre), hoja], comp],
                        stdout_archivo=salida / f"copia{ext}")

    def extraer(salida: Path, destino: Path) -> Medida:
        return ejecutar([descomp, orden_tar() + ["-xf", "-", "-C", str(destino)]],
                        stdin_archivo=_archivo_unico(salida))

    return Formato(nombre, "tar", ["tar", comp[0]], comprimir, extraer, notas=notas)


def _zip() -> Formato:
    def comprimir(padre: Path, hoja: str, salida: Path, op: dict) -> Medida:
        return ejecutar([["zip", "-r", "-6", "-q", "-X", str(salida / "copia.zip"), hoja]], cwd=padre)

    def extraer(salida: Path, destino: Path) -> Medida:
        return ejecutar([["unzip", "-q", "-o", str(salida / "copia.zip"), "-d", str(destino)]])

    return Formato("zip -6", "zip", ["zip", "unzip"], comprimir, extraer, notas="Info-ZIP, Deflate por archivo")


def _zip_bsdtar() -> Formato:
    def comprimir(padre: Path, hoja: str, salida: Path, op: dict) -> Medida:
        return ejecutar([orden_tar() + ["-cf", str(salida / "copia.zip"), "--format", "zip",
                                        "--options", "zip:compression-level=6", "-C", str(padre), hoja]])

    def extraer(salida: Path, destino: Path) -> Medida:
        return ejecutar([orden_tar() + ["-xf", str(salida / "copia.zip"), "-C", str(destino)]])

    return Formato("zip -6", "zip", ["tar"], comprimir, extraer, notas="bsdtar --format zip (Windows)")


def _7z(nivel: int) -> Formato:
    exe = next((e for e in ("7zz", "7z", "7za") if shutil.which(e)), "7z")

    def comprimir(padre: Path, hoja: str, salida: Path, op: dict) -> Medida:
        return ejecutar([[exe, "a", f"-mx={nivel}", "-bd", "-bso0", "-bsp0", "-y", str(salida / "copia.7z"), hoja]], cwd=padre)

    def extraer(salida: Path, destino: Path) -> Medida:
        return ejecutar([[exe, "x", "-bd", "-bso0", "-bsp0", "-y", f"-o{destino}", str(salida / "copia.7z")]])

    return Formato(f"7z -mx{nivel}", "7z", [exe], comprimir, extraer, notas="LZMA2 sólido")


def todos() -> list[Formato]:
    t = str(HILOS)
    lista = [
        _ccb("rapido"), _ccb("normal"), _ccb("maximo"),
        _tar("tar.gz -6", ".tar.gz", ["gzip", "-6", "-c"], ["gzip", "-dc"]),
        _tar("tar.bz2 -9", ".tar.bz2", ["bzip2", "-9", "-c"], ["bzip2", "-dc"]),
        _tar("tar.xz -6", ".tar.xz", ["xz", "-6", f"-T{t}", "-c"], ["xz", "-dc", f"-T{t}"]),
        _tar("tar.zst -3", ".tar.zst", ["zstd", "-3", f"-T{t}", "-q", "-c"], ["zstd", "-dqc"]),
        _tar("tar.zst -19", ".tar.zst", ["zstd", "-19", f"-T{t}", "-q", "-c"], ["zstd", "-dqc"]),
        _tar("tar.zst -19 --long", ".tar.zst", ["zstd", "-19", "--long=27", f"-T{t}", "-q", "-c"],
             ["zstd", "-dqc", "--long=27"], notas="ventana de 128 MB: encuentra repeticiones lejanas"),
        _tar("tar.zst -3 --long", ".tar.zst", ["zstd", "-3", "--long=31", f"-T{t}", "-q", "-c"],
             ["zstd", "-dqc", "--long=31"], notas="ventana de 2 GB, rápido: rival para datos muy grandes"),
        _tar("tar.br -9", ".tar.br", ["brotli", "-q", "9", "-c"], ["brotli", "-dc"]),
        _tar("tar.lz4", ".tar.lz4", ["lz4", "-q", "-c"], ["lz4", "-dqc"]),
        _zip() if shutil.which("zip") or not ES_WINDOWS else _zip_bsdtar(),
        _7z(5),
    ]
    return lista


def disponibles(filtro: list[str] | None = None) -> list[Formato]:
    res = [f for f in todos() if f.disponible()]
    if filtro:
        res = [f for f in res if any(x.lower() in f.nombre.lower() for x in filtro)]
    return res
