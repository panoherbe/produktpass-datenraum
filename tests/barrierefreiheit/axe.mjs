// Barrierefreiheit der Oberfläche: jede Seite in Chromium laden und mit axe-core gegen WCAG 2.2 A/AA prüfen.
//   node axe.mjs <basis-url> <ausgabe.json>
// Ergebnis: je Seite die Verstöße (Regel, Schwere, betroffene Elemente) und die Zahl der bestandenen Regeln.
// Endet mit 1, wenn axe irgendeinen Verstoß findet.
import { createRequire } from 'node:module';
import { readFileSync, writeFileSync } from 'node:fs';
import { chromium } from 'playwright';

const require = createRequire(import.meta.url);
const basis = (process.argv[2] || 'http://127.0.0.1:8099').replace(/\/$/, '');
const ausgabe = process.argv[3] || 'barrierefreiheit.json';
const axeQuelle = readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8');
const axeVersion = require('axe-core/package.json').version;
const pwVersion = require('playwright/package.json').version;
const REGELN = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];

const paesse = await (await fetch(`${basis}/api/paesse?alle=true`)).json();
const seiten = ['/', '/ablauf', ...paesse.map((p) => `/pass/${p.id}`)];

const browser = await chromium.launch();
const seite = await browser.newPage({ locale: 'de-DE' });
const ergebnisse = [];
for (const pfad of seiten) {
  const antwort = await seite.goto(basis + pfad, { waitUntil: 'networkidle' });
  await seite.addScriptTag({ content: axeQuelle });
  const r = await seite.evaluate(async (tags) =>
    // eslint-disable-next-line no-undef
    await axe.run(document, { runOnly: { type: 'tag', values: tags }, resultTypes: ['violations', 'incomplete'] }),
  REGELN);
  ergebnisse.push({
    seite: pfad,
    http: antwort.status(),
    verstoesse: r.violations.map((v) => ({ regel: v.id, schwere: v.impact, hilfe: v.help, elemente: v.nodes.length,
      beispiel: v.nodes[0]?.target?.join(' ') })),
    bestandene_regeln: r.passes.length,
    manuell_pruefen: r.incomplete.map((v) => v.id),
  });
  console.log(`${pfad}: ${r.violations.length} Verstöße, ${r.passes.length} Regeln bestanden`);
}
await browser.close();
const gesamt = ergebnisse.reduce((s, e) => s + e.verstoesse.length, 0);
writeFileSync(ausgabe, JSON.stringify({
  erzeugt: new Date().toISOString(), werkzeug: `axe-core ${axeVersion}, Playwright ${pwVersion} (Chromium)`,
  regeln: REGELN, seiten: ergebnisse.length, verstoesse_gesamt: gesamt, ergebnisse,
}, null, 2));
console.log(`axe: ${gesamt} Verstöße auf ${ergebnisse.length} Seiten`);
process.exit(gesamt === 0 ? 0 : 1);
