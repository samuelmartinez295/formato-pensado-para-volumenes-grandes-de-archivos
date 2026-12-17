"""Informe de la comparativa: JSON (datos crudos), CSV (para hojas de cálculo) y Markdown (para leer)."""
from __future__ import annotations

import csv
import json
import math
import platform
import subprocess
from datetime import datetime
from pathlib import Path

from datos import CONJUNTOS


def _n(x: float, dec: int = 0) -> str:
    """Número con formato español: 1.234,5"""
    return f"{x:,.{dec}f}".replace(",", "\0").replace(".", ",").replace("\0", ".")


def _fmt_tam(b: float) -> str:
    if b >= 2**30:
        return f"{_n(b / 2**30, 2)} GB"
    if b >= 2**20:
        return f"{_n(b / 2**20, 1)} MB"
    return f"{_n(b / 2**10)} KB"


def _version(orden: list[str]) -> str:
    try:
        p = subprocess.run(orden, capture_output=True, text=True, timeout=10)
        lineas = (p.stdout or p.stderr).strip().splitlines()
        return lineas[0].strip() if lineas else "?"
    except Exception:
        return "no disponible"


def entorno() -> dict:
    versiones = {}
    for nombre, orden in {"tar": ["tar", "--version"], "gzip": ["gzip", "--version"], "xz": ["xz", "--version"],
                          "zstd": ["zstd", "--version"], "bzip2": ["bzip2", "--help"], "brotli": ["brotli", "--version"],
                          "lz4": ["lz4", "--version"], "zip": ["zip", "-v"], "7z": ["7z", "i"], "dotnet": ["dotnet", "--version"]}.items():
        versiones[nombre] = _version(orden)
    cpu = platform.processor() or platform.machine()
    try:
        for linea in Path("/proc/cpuinfo").read_text().splitlines():
            if linea.startswith("model name"):
                cpu = linea.split(":", 1)[1].strip()
                break
    except OSError:
        pass
    import os
    return {"fecha": datetime.now().strftime("%Y-%m-%d %H:%M"), "sistema": platform.platform(),
            "cpu": cpu, "hilos": os.cpu_count(), "python": platform.python_version(), "versiones": versiones}


def guardar_json(resultados: list[dict], meta: dict, ruta: Path) -> None:
    ruta.write_text(json.dumps({"meta": meta, "resultados": resultados}, ensure_ascii=False, indent=2), encoding="utf-8")


def guardar_csv(resultados: list[dict], ruta: Path) -> None:
    campos = ["conjunto", "formato", "familia", "original", "archivos", "tamano", "ratio", "ahorro", "comprimir_s",
              "extraer_s", "comprimir_mbs", "extraer_mbs", "comprimir_mem_mb", "extraer_mem_mb", "integro",
              "recuperado", "ok", "error"]
    with open(ruta, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, campos, extrasaction="ignore")
        w.writeheader()
        w.writerows(resultados)


def _pareto(filas: list[dict]) -> set[str]:
    """Formatos en la frontera de Pareto tamaño/tiempo de compresión: ninguno es a la vez más pequeño y más rápido."""
    res = set()
    for a in filas:
        dominado = any(b is not a and b["tamano"] <= a["tamano"] and b["comprimir_s"] <= a["comprimir_s"]
                       and (b["tamano"] < a["tamano"] or b["comprimir_s"] < a["comprimir_s"]) for b in filas)
        if not dominado:
            res.add(a["formato"])
    return res


def _media_geom(v: list[float]) -> float:
    v = [x for x in v if x > 0]
    return math.exp(sum(math.log(x) for x in v) / len(v)) if v else 0


def analisis(resultados: list[dict], referencia: str = "CCB normal") -> list[str]:
    """Conclusiones automáticas, en frases, a partir de las medidas."""
    lineas = []
    for clave in dict.fromkeys(r["conjunto"] for r in resultados):
        filas = [r for r in resultados if r["conjunto"] == clave and r["ok"]]
        ccb = next((r for r in filas if r["formato"] == referencia), None)
        otros = [r for r in filas if r["familia"] != "ccb"]
        if not ccb or not otros:
            continue
        mejor = min(otros, key=lambda r: r["tamano"])
        rapido = min(otros, key=lambda r: r["extraer_s"])
        dif = 100 * (ccb["tamano"] - mejor["tamano"]) / mejor["tamano"]
        nombre = CONJUNTOS.get(clave, (clave,))[0]
        if dif < 0:
            frase = f"{referencia} ocupa un {_n(abs(dif))} % menos que el mejor de los demás ({mejor['formato']})"
        else:
            frase = f"{referencia} ocupa un {_n(dif)} % más que el mejor ({mejor['formato']})"
        frase += (f"; extrae a {_n(ccb['extraer_mbs'])} MB/s frente a {_n(rapido['extraer_mbs'])} MB/s "
                  f"del más rápido ({rapido['formato']})")
        rec = [r for r in filas if r.get("recuperado") is not None]
        if ccb.get("recuperado") is not None and rec:
            peor = min(rec, key=lambda r: r["recuperado"])
            frase += (f"; tras dañar 4 KB recupera el {_n(ccb['recuperado'])} % de los archivos "
                      f"(el peor, {peor['formato']}: {_n(peor['recuperado'])} %)")
        lineas.append(f"- **{nombre}:** {frase}.")
    return lineas


def markdown(resultados: list[dict], meta: dict) -> str:
    md = ["# Resultados automáticos de la comparativa", ""]
    e = meta["entorno"]
    md.append(f"Medido el {e['fecha']} en {e['cpu']} ({e['hilos']} hilos), {e['sistema']}, Python {e['python']}. "
              f"Escala de datos {meta['escala']}, {meta['repeticiones']} pasada(s) por formato (se da la mediana). "
              "Se genera con `python pruebas/comparativa/comparar.py`.")
    if meta.get("nota"):
        md += ["", f"> {meta['nota']}"]
    md += ["", "Columnas: **Ratio** = original / comprimido (más es mejor). **MB/s** sobre el tamaño original. "
           "**Memoria** = pico del proceso más grande. **Íntegro** = la extracción es idéntica bit a bit (SHA-256 de cada archivo). "
           "**Tras daño** = % de archivos recuperados intactos tras sobrescribir 4 KB en mitad de los datos comprimidos. "
           "En negrita, el mejor de cada columna. ◆ = en la frontera de Pareto tamaño/tiempo de compresión.", ""]
    md += ["## Análisis", ""] + (analisis(resultados) or ["- (no hay datos de CCB para analizar)"]) + [""]

    for clave in dict.fromkeys(r["conjunto"] for r in resultados):
        filas = [r for r in resultados if r["conjunto"] == clave]
        validas = [r for r in filas if r["ok"]]
        f0 = filas[0]
        nombre, desc = CONJUNTOS.get(clave, (clave, "carpeta real, solo lectura"))
        md += [f"## {nombre}", "", f"{_n(f0['archivos'])} archivos, {_fmt_tam(f0['original'])}: {desc}.", ""]
        md += ["| Formato | Tamaño | Ratio | Ahorro | Comprimir | Extraer | Memoria (c/x) | Íntegro | Tras daño |",
               "|---|---:|---:|---:|---:|---:|---:|:-:|---:|"]
        mejor = {}
        if validas:
            mejor = {"tamano": min(r["tamano"] for r in validas), "comprimir_s": min(r["comprimir_s"] for r in validas),
                     "extraer_s": min(r["extraer_s"] for r in validas)}
            recs = [r["recuperado"] for r in validas if r.get("recuperado") is not None]
            if recs:
                mejor["recuperado"] = max(recs)
        pareto = _pareto(validas)

        def b(r, k, texto):
            return f"**{texto}**" if k in mejor and r.get(k) == mejor[k] else texto

        for r in sorted(filas, key=lambda r: (not r["ok"], r["tamano"])):
            n = r["formato"] + (" ◆" if r["formato"] in pareto else "")
            if not r["ok"]:
                md.append(f"| {n} | falló | | | | | | ✗ | |  ")
                md.append(f"|  | {r['error'][:120]} | | | | | | | |")
                continue
            mem = "/".join("–" if r[k] is None else _n(r[k]) for k in ("comprimir_mem_mb", "extraer_mem_mb"))
            rec = "–" if r.get("recuperado") is None else f"{_n(r['recuperado'])} %"
            md.append("| " + " | ".join([
                n, b(r, "tamano", _fmt_tam(r["tamano"])), _n(r["ratio"], 2), f"{_n(r['ahorro'], 1)} %",
                b(r, "comprimir_s", f"{_n(r['comprimir_s'], 2)} s ({_n(r['comprimir_mbs'])} MB/s)"),
                b(r, "extraer_s", f"{_n(r['extraer_s'], 2)} s ({_n(r['extraer_mbs'])} MB/s)"),
                f"{mem} MB", "✓" if r["integro"] else "✗", b(r, "recuperado", rec)]) + " |")
        md.append("")

    # Resumen global: media geométrica del ratio en los conjuntos sintéticos
    formatos = list(dict.fromkeys(r["formato"] for r in resultados))
    conjuntos = list(dict.fromkeys(r["conjunto"] for r in resultados))
    if len(conjuntos) > 1:
        md += ["## Resumen de todos los conjuntos", "",
               "Media geométrica sobre los conjuntos medidos (cada conjunto pesa lo mismo, sea grande o pequeño).", "",
               "| Formato | Ratio medio | Comprimir (MB/s) | Extraer (MB/s) | Íntegro en todos |", "|---|---:|---:|---:|:-:|"]
        filas = []
        for f in formatos:
            rs = [r for r in resultados if r["formato"] == f]
            ok = [r for r in rs if r["ok"]]
            filas.append((f, _media_geom([r["ratio"] for r in ok]), _media_geom([r["comprimir_mbs"] for r in ok]),
                          _media_geom([r["extraer_mbs"] for r in ok]), len(ok) == len(rs)))
        for f, ra, c, x, ok in sorted(filas, key=lambda t: -t[1]):
            md.append(f"| {f} | {_n(ra, 2)} | {_n(c)} | {_n(x)} | {'✓' if ok else '✗'} |")
        md.append("")

    md += ["## Versiones de las herramientas", ""]
    md += [f"- `{k}`: {v}" for k, v in e["versiones"].items()]
    md.append("")
    return "\n".join(md)
