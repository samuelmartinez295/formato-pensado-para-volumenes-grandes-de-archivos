"""Pruebas de la receta de reconstrucción (índice .ccbx revisión 2 y registros RECETA).

    python -m unittest discover -s pruebas/comparativa -v

Comprueban que con un daño en mitad de una parte solo se pierden los archivos cuyos datos estaban
en la zona dañada, también sin el .ccbx, y que la página web hace lo mismo (si hay Node y Playwright).
"""
from __future__ import annotations

import json
import shutil
import struct
import subprocess
import tempfile
import unittest
import zlib
from pathlib import Path

import datos as D
import formatos as FM
import medir as M

CCB = FM.orden_ccb()
WEB = FM.RAIZ_REPO / "web" / "Restaurar_CCB.html"
SCRIPT_WEB = FM.RAIZ_REPO / "pruebas" / "web" / "restaurar_web.js"


def _hay_playwright() -> bool:
    if not shutil.which("node"):
        return False
    return subprocess.run(["node", "-e", "require('playwright')"], capture_output=True).returncode == 0


@unittest.skipIf(CCB is None, "CCB no está compilado")
class PruebasReceta(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="ccb-receta-"))
        cls.conj = D.generar("pequenos", cls.tmp / "datos", 0.2)      # 600 archivos pequeños en una sola parte
        cls.esperado = D.manifiesto(cls.conj.ruta)
        cls.copia = cls.tmp / "copia"
        r = subprocess.run(CCB + ["crear", str(cls.copia / "c"), "-C", str(cls.conj.ruta.parent), cls.conj.ruta.name],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert r.returncode == 0, r.stdout + r.stderr

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def _danada(self, nombre: str, con_indice: bool = True) -> Path:
        d = self.tmp / nombre
        shutil.rmtree(d, ignore_errors=True)
        shutil.copytree(self.copia, d)
        M.danar(d, 0.5, 4096)
        if not con_indice:
            (d / "c.ccbx").unlink()
        return d

    def _extraer(self, origen: Path, destino: Path) -> tuple[int, str]:
        shutil.rmtree(destino, ignore_errors=True)
        r = subprocess.run(CCB + ["extraer", str(origen), str(destino)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        return r.returncode, r.stdout

    def _intactos(self, raiz: Path) -> tuple[int, int]:
        real = D.manifiesto(raiz) if raiz.is_dir() else {}
        archivos = [k for k, v in self.esperado.items() if v != "<dir>"]
        return sum(1 for k in archivos if real.get(k) == self.esperado[k]), len(archivos)

    def test_indice_lleva_receta(self):
        a = (self.copia / "c.ccbx").read_bytes()
        n, lc = struct.unpack_from("<II", a, 28)
        self.assertEqual(struct.unpack_from("<H", a, 4)[0], 1, "la cabecera sigue en la versión 1 por compatibilidad")
        b = zlib.decompress(a[40:40 + lc], -15)
        o = 0
        for _ in range(n):
            o += 33 + struct.unpack_from("<H", b, o + 31)[0]
        self.assertEqual(b[o:o + 4], b"RCT1")

    def test_ultima_parte_lleva_registros_receta(self):
        parte = sorted(self.copia.glob("*.ccb"))[-1].read_bytes()
        self.assertIn(bytes([6, 0, 0, 0, 0, 0, 0, 0]), parte[-(len(parte) // 2):])
        self.assertEqual(struct.unpack_from("<H", parte, len(parte) - 48)[0], 255, "FIN_COPIA sigue siendo el último")

    def test_copia_intacta_igual_que_antes(self):
        rc, _ = self._extraer(self.copia / "c.ccbx", self.tmp / "r0")
        self.assertEqual(rc, 0)
        self.assertEqual(M.comparar_arboles(self.esperado, self.tmp / "r0", self.conj.ruta.name), [])

    def test_dano_con_indice(self):
        d = self._danada("d1")
        _, salida = self._extraer(d / "c.ccbx", self.tmp / "r1")
        ok, total = self._intactos(self.tmp / "r1" / self.conj.ruta.name)
        self.assertIn("reconstruido con la receta", salida)
        self.assertGreaterEqual(ok, total - 15, f"{ok} de {total}")   # 4 KB dañados ≈ unos pocos archivos de 1–2 KB
        self.assertTrue((self.tmp / "r1" / self.conj.ruta.name / "vacia").is_dir(), "las carpetas también se rehacen")

    def test_dano_sin_indice_usa_copia_de_la_receta(self):
        d = self._danada("d2", con_indice=False)
        _, salida = self._extraer(sorted(d.glob("*.ccb"))[0], self.tmp / "r2")
        ok, total = self._intactos(self.tmp / "r2" / self.conj.ruta.name)
        self.assertIn("RECETA se usa la copia del índice", salida)
        self.assertGreaterEqual(ok, total - 15, f"{ok} de {total}")

    def test_verificar_cuenta_lo_reconstruible(self):
        d = self._danada("d3")
        r = subprocess.run(CCB + ["verificar", str(d / "c.ccbx")], capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.assertEqual(r.returncode, 1)                         # hay archivos dañados de verdad
        correctos = int(r.stdout.split("correctos=")[1].split()[0])
        self.assertGreater(correctos, 0.95 * len([v for v in self.esperado.values() if v != "<dir>"]))

    def test_paquetes_y_version(self):
        """Con archivos pequeños la copia usa paquetes (versión 2); con --sin-solido sigue siendo v1."""
        self.assertEqual(struct.unpack_from("<H", sorted(self.copia.glob("*.ccb"))[0].read_bytes(), 4)[0], 2)
        v1 = self.tmp / "v1"
        r = subprocess.run(CCB + ["crear", str(v1 / "c"), "--sin-solido", "-C", str(self.conj.ruta.parent), self.conj.ruta.name],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.assertEqual(r.returncode, 0)
        self.assertEqual(struct.unpack_from("<H", (v1 / "c.001.ccb").read_bytes(), 4)[0], 1)
        tam = lambda d: sum(p.stat().st_size for p in d.iterdir())
        self.assertLess(tam(self.copia), 0.8 * tam(v1), "los paquetes deben ahorrar al menos un 20 %")
        rc, _ = self._extraer(v1 / "c.ccbx", self.tmp / "rv1")
        self.assertEqual(rc, 0)
        self.assertEqual(M.comparar_arboles(self.esperado, self.tmp / "rv1", self.conj.ruta.name), [])

    def test_parte_por_defecto_4000_mb(self):
        """Sin --parte se usan partes de 4000 MB; con --parte 0, una sola parte sin límite."""
        r = subprocess.run(CCB, capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.assertIn("4000", r.stdout + r.stderr)

    def test_comprimir_y_extraer_aqui(self):
        """«Comprimir con CCB» crea la copia junto a la carpeta; «Extraer aquí» restaura al lado sin pisar nada."""
        base = self.tmp / "aqui"
        shutil.rmtree(base, ignore_errors=True)
        (base / "Fotos" / "sub").mkdir(parents=True)
        (base / "Fotos" / "sub" / "nota.txt").write_text("hola", encoding="utf-8")
        run = lambda *a: subprocess.run(CCB + list(a), capture_output=True, text=True, encoding="utf-8",
                                        errors="replace", stdin=subprocess.DEVNULL)
        r = run("comprimir", str(base / "Fotos"))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue((base / "Fotos.ccbx").exists() and (base / "Fotos.001.ccb").exists())
        r = run("comprimir", str(base / "Fotos"))                      # ya existe: «Fotos (2)»
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue((base / "Fotos (2).ccbx").exists())
        r = run("extraer", str(base / "Fotos.ccbx"), "--pausa")       # sin destino, con --pausa y sin consola
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("DESTINO", r.stdout)
        self.assertEqual((base / "Fotos (2)" / "Fotos" / "sub" / "nota.txt").read_text(encoding="utf-8"), "hola")
        self.assertEqual((base / "Fotos" / "sub" / "nota.txt").read_text(encoding="utf-8"), "hola")

    @unittest.skipUnless(_hay_playwright(), "falta Node con Playwright para probar la página web")
    def test_pagina_web_usa_la_receta(self):
        d = self._danada("d4")
        salida = self.tmp / "web.json"
        subprocess.run(["node", str(SCRIPT_WEB), str(WEB), str(salida)] + [str(p) for p in sorted(d.iterdir())],
                       check=True, timeout=300)
        r = json.loads(salida.read_text())
        self.assertEqual(r["errores"], [])
        self.assertTrue(r["receta"])
        archivos = [k for k, v in self.esperado.items() if v != "<dir>"]
        ok = sum(1 for k in archivos if r["archivos"].get(f"{self.conj.ruta.name}/{k}") == self.esperado[k])
        self.assertGreaterEqual(ok, len(archivos) - 15)


if __name__ == "__main__":
    unittest.main()
