"""Ejecuta las mediciones: tamaño, tiempos (mediana de N pasadas), memoria, integridad y resiliencia."""
from __future__ import annotations

import shutil
import statistics
from dataclasses import asdict, dataclass, field
from pathlib import Path

from datos import Conjunto, manifiesto, medir_carpeta
from formatos import Formato, Medida


@dataclass
class Resultado:
    conjunto: str
    formato: str
    familia: str
    original: int
    archivos: int
    tamano: int = 0
    ratio: float = 0.0                 # original / comprimido (más es mejor)
    ahorro: float = 0.0                # % de espacio ahorrado
    comprimir_s: float = 0.0           # mediana
    extraer_s: float = 0.0             # mediana
    comprimir_mbs: float = 0.0         # MB/s sobre el tamaño original
    extraer_mbs: float = 0.0
    comprimir_mem_mb: float | None = None
    extraer_mem_mb: float | None = None
    tiempos_comprimir: list[float] = field(default_factory=list)
    tiempos_extraer: list[float] = field(default_factory=list)
    integro: bool = False
    diferencias: list[str] = field(default_factory=list)
    recuperado: float | None = None    # % de archivos intactos tras dañar el archivo comprimido
    ok: bool = False
    error: str = ""

    def dict(self) -> dict:
        return asdict(self)


def _limpiar(*carpetas: Path) -> None:
    for c in carpetas:
        shutil.rmtree(c, ignore_errors=True)
        c.mkdir(parents=True, exist_ok=True)


def _rc_ok(f: Formato, m: Medida) -> bool:
    return m.rc == 0 or (f.familia == "ccb" and m.rc == 2)   # CCB: 2 = terminado con avisos


def comparar_arboles(esperado: dict[str, str], extraido: Path, hoja: str) -> list[str]:
    raiz = extraido / hoja
    if not raiz.is_dir():
        return [f"no aparece la carpeta raíz «{hoja}»"]
    real = manifiesto(raiz)
    dif = []
    for ruta, h in esperado.items():
        if ruta not in real:
            dif.append(f"falta {ruta}")
        elif real[ruta] != h:
            dif.append(f"contenido distinto: {ruta}")
    dif += [f"sobra {r}" for r in real if r not in esperado]
    return dif


def medir(conjunto: Conjunto, f: Formato, trabajo: Path, repeticiones: int = 3,
          esperado: dict[str, str] | None = None, opciones: dict | None = None) -> Resultado:
    original, archivos = medir_carpeta(conjunto.ruta)
    esperado = esperado if esperado is not None else manifiesto(conjunto.ruta)
    r = Resultado(conjunto.clave, f.nombre, f.familia, original, archivos)
    padre, hoja = conjunto.ruta.parent, conjunto.ruta.name
    salida, destino = trabajo / "salida", trabajo / "extraido"
    mems_c, mems_x = [], []
    for i in range(max(1, repeticiones)):
        _limpiar(salida, destino)
        mc = f.comprimir(padre, hoja, salida, opciones or {})
        if not _rc_ok(f, mc):
            r.error = f"comprimir: código {mc.rc} {mc.error.strip()}"
            return r
        r.tiempos_comprimir.append(mc.segundos)
        if mc.memoria_mb is not None:
            mems_c.append(mc.memoria_mb)
        r.tamano = sum(p.stat().st_size for p in salida.iterdir() if p.is_file())
        mx = f.extraer(salida, destino)
        if not _rc_ok(f, mx):
            r.error = f"extraer: código {mx.rc} {mx.error.strip()}"
            return r
        r.tiempos_extraer.append(mx.segundos)
        if mx.memoria_mb is not None:
            mems_x.append(mx.memoria_mb)
        if i == 0:                      # la integridad se comprueba en la primera pasada
            r.diferencias = comparar_arboles(esperado, destino, hoja)[:20]
            r.integro = not r.diferencias
    _limpiar(salida, destino)
    mb = original / 2**20
    r.comprimir_s = statistics.median(r.tiempos_comprimir)
    r.extraer_s = statistics.median(r.tiempos_extraer)
    r.comprimir_mbs = mb / r.comprimir_s if r.comprimir_s else 0
    r.extraer_mbs = mb / r.extraer_s if r.extraer_s else 0
    r.comprimir_mem_mb = max(mems_c) if mems_c else None
    r.extraer_mem_mb = max(mems_x) if mems_x else None
    r.ratio = original / r.tamano if r.tamano else 0
    r.ahorro = 100 - 100 * r.tamano / original if original else 0
    r.ok = r.integro
    if not r.integro:
        r.error = "la extracción no es idéntica al original"
    return r


def danar(salida: Path, fraccion: float = 0.5, longitud: int = 4096) -> Path:
    """Sobrescribe `longitud` bytes con 0xA5 en la posición `fraccion` del conjunto de datos comprimidos.
    No toca el índice .ccbx de CCB: se simula que se estropea la parte de datos (lo más probable por tamaño)."""
    archivos = sorted(p for p in salida.iterdir() if p.is_file() and p.suffix != ".ccbx")
    total = sum(p.stat().st_size for p in archivos)
    objetivo = int(total * fraccion)
    for p in archivos:
        t = p.stat().st_size
        if objetivo < t:
            with open(p, "r+b") as fh:
                fh.seek(objetivo)
                fh.write(b"\xA5" * min(longitud, t - objetivo))
            return p
        objetivo -= t
    raise RuntimeError("no hay datos que dañar")


def resiliencia(conjunto: Conjunto, f: Formato, trabajo: Path, esperado: dict[str, str] | None = None,
                parte_mb: int = 8) -> float | None:
    """% de archivos del original que se recuperan intactos tras dañar 4 KB en mitad del archivo."""
    esperado = esperado if esperado is not None else manifiesto(conjunto.ruta)
    padre, hoja = conjunto.ruta.parent, conjunto.ruta.name
    salida, destino = trabajo / "salida", trabajo / "extraido"
    _limpiar(salida, destino)
    mc = f.comprimir(padre, hoja, salida, {"parte_mb": parte_mb})
    if not _rc_ok(f, mc):
        return None
    danar(salida)
    f.extraer(salida, destino)          # el código de salida da igual: se espera un error
    archivos = {r: h for r, h in esperado.items() if h != "<dir>"}
    raiz = destino / hoja
    real = manifiesto(raiz) if raiz.is_dir() else {}
    intactos = sum(1 for r, h in archivos.items() if real.get(r) == h)
    _limpiar(salida, destino)
    return 100 * intactos / len(archivos) if archivos else 100.0
