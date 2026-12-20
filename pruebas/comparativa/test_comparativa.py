"""Pruebas automáticas de la comparativa y regresiones de CCB frente a otros formatos.

    python -m unittest discover -s pruebas/comparativa -v

Usan datos pequeños (segundos). Los formatos cuyo programa no está instalado se omiten; CCB
se busca en dist/ (compílalo antes) o en la variable de entorno CCB.
"""
from __future__ import annotations

import csv
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import datos as D
import formatos as FM
import informe as I
import medir as M

ESCALA = 0.03
CCB = next((f for f in FM.disponibles() if f.nombre == "CCB normal"), None)


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="ccb-test-"))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)


class PruebasDatos(Base):
    def test_reproducible(self):
        """Los conjuntos sintéticos son idénticos byte a byte en cada ejecución."""
        for clave in D.CONJUNTOS:
            with self.subTest(clave):
                if clave in D.OPCIONALES:
                    continue
                a = D.manifiesto(D.generar(clave, self.tmp / "a", ESCALA).ruta)
                b = D.manifiesto(D.generar(clave, self.tmp / "b", ESCALA).ruta)
                self.assertEqual(a, b)
                self.assertTrue(any(h != "<dir>" for h in a.values()))

    def test_escala(self):
        peq, _ = D.medir_carpeta(D.generar("unicos", self.tmp / "e1", 0.02).ruta)
        gra, _ = D.medir_carpeta(D.generar("unicos", self.tmp / "e2", 0.08).ruta)
        self.assertGreater(gra, 2.5 * peq)

    def test_versiones_contiene_repeticiones(self):
        c = D.generar("versiones", self.tmp / "v", ESCALA)
        m = D.manifiesto(c.ruta)
        self.assertEqual(m["Fotos/IMG_1.jpg"], m["Móvil/IMG_1.jpg"])
        self.assertEqual(m["Documentos/base.bin"], m["Documentos (copia)/base.bin"])
        self.assertNotEqual(m["Documentos/base.bin"], m["Documentos/base_v2.bin"])


class PruebasMedicion(Base):
    def test_comparar_arboles_detecta_cambios(self):
        c = D.generar("pequenos", self.tmp / "o", ESCALA)
        esperado = D.manifiesto(c.ruta)
        copia = self.tmp / "x" / c.ruta.name
        shutil.copytree(c.ruta, copia)
        self.assertEqual(M.comparar_arboles(esperado, copia.parent, c.ruta.name), [])
        (copia / "vacio.txt").write_text("cambiado")
        (copia / "nuevo.txt").write_text("sobra")
        shutil.rmtree(copia / "vacia")
        dif = M.comparar_arboles(esperado, copia.parent, c.ruta.name)
        self.assertIn("contenido distinto: vacio.txt", dif)
        self.assertIn("sobra nuevo.txt", dif)
        self.assertIn("falta vacia/", dif)

    def test_danar_sobrescribe_en_mitad(self):
        d = self.tmp / "dano"
        d.mkdir()
        (d / "a.bin").write_bytes(bytes(10000))
        (d / "copia.ccbx").write_bytes(bytes(100))   # el índice no se toca
        M.danar(d, 0.5, 16)
        datos = (d / "a.bin").read_bytes()
        self.assertEqual(datos[5000:5016], b"\xA5" * 16)
        self.assertEqual(datos.count(b"\xA5"), 16)
        self.assertEqual((d / "copia.ccbx").read_bytes(), bytes(100))

    def test_ejecutar_mide_tiempo_y_codigo(self):
        import sys
        m = FM.ejecutar([[sys.executable, "-c", "import sys; sys.exit(3)"]])
        self.assertEqual(m.rc, 3)
        self.assertGreater(m.segundos, 0)

    def test_tuberia(self):
        import sys
        salida = self.tmp / "tuberia.txt"
        FM.ejecutar([[sys.executable, "-c", "print('hola ' * 3)"],
                     [sys.executable, "-c", "import sys; sys.stdout.write(sys.stdin.read().upper())"]],
                    stdout_archivo=salida)
        self.assertEqual(salida.read_text().strip(), "HOLA HOLA HOLA")


class PruebasIntegridad(Base):
    """Cada formato instalado devuelve los datos idénticos (SHA-256 de cada archivo y carpetas vacías)."""

    def test_ida_y_vuelta(self):
        conjuntos = [D.generar(c, self.tmp / "datos", ESCALA) for c in ("pequenos", "versiones", "multimedia")]
        formatos = FM.disponibles()
        self.assertTrue(formatos, "no hay ningún formato disponible")
        for c in conjuntos:
            esperado = D.manifiesto(c.ruta)
            for f in formatos:
                with self.subTest(conjunto=c.clave, formato=f.nombre):
                    r = M.medir(c, f, self.tmp / "m", 1, esperado)
                    self.assertTrue(r.ok, f"{r.error} {r.diferencias[:5]}")
                    self.assertGreater(r.tamano, 0)


@unittest.skipIf(CCB is None, "CCB no está compilado (Compilar.ps1 o dotnet build src/ccb.csproj -c Release -o dist)")
class PruebasRegresionCcb(Base):
    """Comprueba que se mantienen las ventajas que el README atribuye a CCB."""

    def _formato(self, nombre):
        f = next((f for f in FM.disponibles() if f.nombre == nombre), None)
        if f is None:
            self.skipTest(f"{nombre} no está instalado")
        return f

    def test_deduplica_copias_y_versiones(self):
        c = D.generar("versiones", self.tmp / "d", 0.2)
        ccb = M.medir(c, CCB, self.tmp / "m", 1)
        zip_ = M.medir(c, self._formato("zip -6"), self.tmp / "m", 1)
        self.assertTrue(ccb.ok and zip_.ok)
        # Más de la mitad de los datos está repetida: CCB debe ocupar mucho menos que ZIP (sin deduplicación)
        self.assertLess(ccb.tamano, 0.7 * zip_.tamano, f"CCB {ccb.tamano} frente a zip {zip_.tamano}")

    def test_sin_repeticiones_al_nivel_de_zip(self):
        c = D.generar("unicos", self.tmp / "u", 0.1)
        ccb = M.medir(c, CCB, self.tmp / "m", 1)
        zip_ = M.medir(c, self._formato("zip -6"), self.tmp / "m", 1)
        self.assertLessEqual(ccb.tamano, 1.03 * zip_.tamano)

    def test_archivos_pequenos_en_paquetes(self):
        """Con paquetes (bloques sólidos), miles de archivos pequeños ocupan menos que en ZIP."""
        c = D.generar("pequenos", self.tmp / "p", 0.3)
        ccb = M.medir(c, CCB, self.tmp / "m", 1)
        zip_ = M.medir(c, self._formato("zip -6"), self.tmp / "m", 1)
        self.assertTrue(ccb.ok and zip_.ok)
        self.assertLess(ccb.tamano, 0.85 * zip_.tamano, f"CCB {ccb.tamano} frente a zip {zip_.tamano}")

    def test_no_infla_multimedia(self):
        c = D.generar("multimedia", self.tmp / "mm", 0.05)
        r = M.medir(c, CCB, self.tmp / "m", 1)
        self.assertTrue(r.ok)
        self.assertLessEqual(r.tamano, 1.01 * r.original + 64 * 1024)

    def test_nivel_maximo(self):
        """Con .NET 8, maximo ocupa menos que normal; con .NET Framework no hay nivel mayor y CCB lo dice."""
        c = D.generar("unicos", self.tmp / "n", 0.1)
        tam, salida = {}, {}
        for nivel in ("normal", "maximo"):
            d = self.tmp / f"nivel-{nivel}"
            d.mkdir()
            r = subprocess.run(FM.orden_ccb() + ["crear", str(d / "c"), "--nivel", nivel, "-C", str(c.ruta.parent), c.ruta.name],
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            tam[nivel], salida[nivel] = sum(p.stat().st_size for p in d.glob("*.ccb")), r.stdout
        self.assertNotIn("NOTA", salida["normal"])
        if "NOTA --nivel maximo" in salida["maximo"]:
            self.assertTrue(FM.ES_WINDOWS, "solo la compilación de .NET Framework puede quedarse en normal")
            # Margen: NTFS da con 1-3 ms de retraso la fecha de una carpeta recién escrita, y el índice comprimido varía algún byte
            self.assertAlmostEqual(tam["maximo"], tam["normal"], delta=64)
        else:
            self.assertLess(tam["maximo"], tam["normal"])

    def test_recupera_tras_dano(self):
        c = D.generar("versiones", self.tmp / "r", 0.1)
        rec = M.resiliencia(c, CCB, self.tmp / "m")
        self.assertIsNotNone(rec)
        self.assertLess(rec, 100)          # el daño se nota...
        self.assertGreaterEqual(rec, 80)   # ...pero se recupera casi todo


class PruebasInforme(Base):
    def _resultados(self):
        base = dict(original=1000 * 2**17, archivos=2, comprimir_mem_mb=10.0, extraer_mem_mb=5.0, integro=True, ok=True,
                    error="", diferencias=[], tiempos_comprimir=[], tiempos_extraer=[])
        filas = []
        for conjunto in ("versiones", "unicos"):
            for nombre, fam, tam, tc, rec in (("CCB normal", "ccb", 300, 0.5, 90.0), ("tar.zst -3", "tar", 600, 0.1, 40.0),
                                              ("tar.xz -6", "tar", 550, 2.0, 40.0), ("zip -6", "zip", 700, 0.8, 95.0)):
                filas.append(dict(base, conjunto=conjunto, formato=nombre, familia=fam, tamano=tam * 2**17, ratio=1000 / tam,
                                  ahorro=100 - tam / 10, comprimir_s=tc, extraer_s=0.2, comprimir_mbs=1 / tc,
                                  extraer_mbs=5.0, recuperado=rec))
        return filas

    def test_markdown(self):
        meta = {"escala": 1, "repeticiones": 3, "entorno": I.entorno()}
        md = I.markdown(self._resultados(), meta)
        self.assertIn("## Con copias y versiones", md)
        self.assertIn("**37,5 MB**", md)                # el más pequeño va en negrita
        self.assertIn("## Resumen de todos los conjuntos", md)
        self.assertIn("CCB normal ocupa un 45 % menos que el mejor de los demás (tar.xz -6)", md)
        self.assertIn("| tar.zst -3 ◆ | 75,0 MB | 1,67 | 40,0 % | **0,10 s (10 MB/s)**", md)

    def test_pareto(self):
        p = I._pareto([r for r in self._resultados() if r["conjunto"] == "versiones"])
        self.assertEqual(p, {"CCB normal", "tar.zst -3"})   # xz y zip quedan dominados por CCB

    def test_json_y_csv(self):
        r = self._resultados()
        I.guardar_json(r, {"x": 1}, self.tmp / "r.json")
        I.guardar_csv(r, self.tmp / "r.csv")
        self.assertEqual(len(json.loads((self.tmp / "r.json").read_text())["resultados"]), len(r))
        with open(self.tmp / "r.csv", encoding="utf-8") as fh:
            filas = list(csv.DictReader(fh))
        self.assertEqual(len(filas), len(r))
        self.assertEqual(filas[0]["formato"], "CCB normal")


if __name__ == "__main__":
    unittest.main()
