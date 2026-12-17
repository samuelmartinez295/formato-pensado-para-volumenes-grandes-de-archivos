#!/usr/bin/env python3
"""Comparativa automática de CCB frente a otros formatos (tar.gz/xz/zst/bz2/br/lz4, zip y 7z).

Mide en cada conjunto de datos: tamaño y ratio, tiempo y velocidad de compresión y extracción (mediana
de N pasadas), pico de memoria, integridad bit a bit (SHA-256 de cada archivo) y, opcionalmente,
cuántos archivos se recuperan si se dañan 4 KB del archivo comprimido.

Ejemplos:
    python pruebas/comparativa/comparar.py                         # todo, escala 1, 3 pasadas
    python pruebas/comparativa/comparar.py --rapido                # escala 0.1, 1 pasada (≈1 min)
    python pruebas/comparativa/comparar.py --conjuntos versiones --formatos ccb zst
    python pruebas/comparativa/comparar.py --real "C:\\Program Files\\Git" --sin-resiliencia
Sale con código 1 si algún formato no devuelve los datos idénticos.
"""
from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import datos as D        # noqa: E402
import formatos as FM    # noqa: E402
import informe as I      # noqa: E402
import medir as M        # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--conjuntos", nargs="*", default=[c for c in D.CONJUNTOS if c not in D.OPCIONALES],
                    choices=list(D.CONJUNTOS), help="«grande» (12 GiB con escala 1) solo se mide si se pide")
    ap.add_argument("--formatos", nargs="*", help="filtra por nombre (p. ej. ccb zst xz)")
    ap.add_argument("--real", nargs="*", default=[], help="carpetas reales que medir (solo se leen)")
    ap.add_argument("--escala", type=float, default=1.0, help="tamaño de los datos sintéticos (1 = decenas de MB)")
    ap.add_argument("--repeticiones", type=int, default=3)
    ap.add_argument("--sin-resiliencia", action="store_true", help="no mide la recuperación tras daños")
    ap.add_argument("--rapido", action="store_true", help="equivale a --escala 0.1 --repeticiones 1")
    ap.add_argument("--salida", type=Path, default=FM.RAIZ_REPO / "pruebas" / "resultados")
    ap.add_argument("--trabajo", type=Path, help="carpeta temporal (por defecto, una en el directorio temporal)")
    a = ap.parse_args(argv)
    if a.rapido:
        a.escala, a.repeticiones = 0.1, 1

    formatos = FM.disponibles(a.formatos)
    faltan = [f.nombre for f in FM.todos() if not f.disponible()]
    print(f"Formatos: {', '.join(f.nombre for f in formatos)}")
    if faltan:
        print(f"Omitidos (falta el programa): {', '.join(faltan)}")
    if not any(f.familia == "ccb" for f in formatos):
        print("AVISO: no se encontró CCB. Compílalo con Compilar.ps1 o `dotnet build src/ccb.csproj -c Release -o dist`.")

    trabajo = a.trabajo or Path(tempfile.mkdtemp(prefix="ccb-comparativa-"))
    resultados: list[dict] = []
    try:
        conjuntos = [D.generar(c, trabajo / "datos", a.escala) for c in a.conjuntos]
        for r in a.real:
            p = Path(r)
            if p.is_dir():
                conjuntos.append(D.Conjunto(f"real:{p.name}", f"Real: {p}", "carpeta real, solo lectura", p.resolve(), False))
            else:
                print(f"AVISO: {r} no existe, se omite")
        for c in conjuntos:
            original, n = D.medir_carpeta(c.ruta)
            print(f"\n== {c.nombre}: {n} archivos, {I._fmt_tam(original)}")
            esperado = D.manifiesto(c.ruta)
            for f in formatos:
                r = M.medir(c, f, trabajo / "medida", a.repeticiones, esperado)
                if r.ok and not a.sin_resiliencia:
                    r.recuperado = M.resiliencia(c, f, trabajo / "medida", esperado)
                resultados.append(r.dict())
                estado = "" if r.ok else f"  FALLO: {r.error[:150]}"
                rec = "" if r.recuperado is None else f"  tras daño {r.recuperado:5.1f} %"
                print(f"   {f.nombre:<20} {I._fmt_tam(r.tamano):>10}  ratio {r.ratio:5.2f}  "
                      f"comprimir {r.comprimir_s:6.2f} s  extraer {r.extraer_s:6.2f} s{rec}{estado}")
    finally:
        if not a.trabajo:
            shutil.rmtree(trabajo, ignore_errors=True)

    a.salida.mkdir(parents=True, exist_ok=True)
    meta = {"escala": a.escala, "repeticiones": a.repeticiones, "entorno": I.entorno()}
    I.guardar_json(resultados, meta, a.salida / "resultados.json")
    I.guardar_csv(resultados, a.salida / "resultados.csv")
    (a.salida / "RESULTADOS.md").write_text(I.markdown(resultados, meta), encoding="utf-8")
    print(f"\nInforme: {a.salida / 'RESULTADOS.md'} (y resultados.json, resultados.csv)")
    fallos = [r for r in resultados if not r["ok"]]
    for r in fallos:
        print(f"FALLO {r['conjunto']} / {r['formato']}: {r['error']}")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
