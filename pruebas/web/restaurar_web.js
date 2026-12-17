// Restaura una copia CCB con web/Restaurar_CCB.html en Chromium (Playwright) y escribe en JSON
// la huella SHA-256 de cada archivo restaurado. Lo usan las pruebas de pruebas/comparativa.
//
//   node pruebas/web/restaurar_web.js <html> <salida.json> <archivo.ccb|.ccbx>...
//
// Solo se restaura en memoria (destinoMemoria), así que no hace falta permiso para escribir en disco.
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

(async () => {
  const [html, salida, ...archivos] = process.argv.slice(2);
  const navegador = await chromium.launch();
  try {
    const pagina = await navegador.newPage();
    const errores = [];
    pagina.on('pageerror', e => errores.push(String(e)));
    await pagina.goto('file://' + path.resolve(html));
    await pagina.setInputFiles('#entrada', archivos.map(a => path.resolve(a)));
    await pagina.waitForFunction(() => window.CCB_UI && window.CCB_UI.estado().entradas.length > 0, null, { timeout: 60000 });
    const res = await pagina.evaluate(async () => {
      const { copia, entradas } = window.CCB_UI.estado();
      const destino = window.CCB.destinoMemoria();
      const resumen = await window.CCB.restaurar(copia, entradas, destino, {});
      const archivos = {};
      for (const [ruta, a] of destino.archivos) {
        if (ruta.endsWith('/')) { archivos[ruta] = '<dir>'; continue; }
        if (!a.ok) continue;
        const h = await crypto.subtle.digest('SHA-256', await a.blob.arrayBuffer());
        archivos[ruta] = [...new Uint8Array(h)].map(b => b.toString(16).padStart(2, '0')).join('');
      }
      return { resumen, archivos, receta: entradas.some(e => e.receta) };
    });
    res.errores = errores;
    fs.writeFileSync(salida, JSON.stringify(res, null, 1));
  } finally {
    await navegador.close();
  }
})().catch(e => { console.error(e); process.exit(1); });
