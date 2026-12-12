#!/usr/bin/env node
// Gate for the composer: the calculation core must give back the measured rank of the truth in every open case for the four run versions, with and without JEV.
//   node test_rekenkern.js [DIR with blokken_*.js] [index.js]
const fs = require('fs'), path = require('path'), zlib = require('zlib'), K = require('../rekenkern.js');
const dir = process.argv[2] || path.join(__dirname, '../data'), ix = process.argv[3] || path.join(__dirname, '../data/index.js');
const Z4M = {locked: {zoo: 'vast'}, unlocked: {zoo: 'vrij'}, mix30: {zoomix: .3}, mix50: {zoomix: .5}};      // the Z4 modes that z4_train.py measured, out of fold
const z4 = (S, n) => { for (const [m, o] of Object.entries(Z4M)) { const r = K.evaluate(S, {...P.V39cu(), zm: 'Z4', ...o}), i = S.z4controle.standen.indexOf(m), g = S.cases.map(c => { const x = S.z4controle.rang[c.id][i]; return x > 25 ? 0 : x; }), bad = S.cases.filter((c, j) => g[j] !== r[j]);
  console.log(`${S.z4} ${m}`.padEnd(13), n, 'kern', K.mrr(r).toFixed(5), 'gemeten', K.mrr(g).toFixed(5), 'andere rang', bad.length, 'van', S.n, bad.slice(0, 5).map(c => `${c.id}:${g[S.cases.indexOf(c)]}/${r[S.cases.indexOf(c)]}`).join(' ')); if (bad.length > 2 || Math.abs(K.mrr(r) - K.mrr(g)) > 5e-5) fout.push(`${S.z4} ${m} ${n}`); } };     // stored scores have 16 bits: two nearly equal candidates deep in a list may swap
const open = f => { const t = fs.readFileSync(f, 'utf8').split('"').reduce((a, b) => b.length > a.length ? b : a, ''); return JSON.parse(zlib.gunzipSync(Buffer.from(t, 'base64'))); };     // the longest quoted text is the data
const rows = new Map(open(ix).rows.map(r => [r[0], r[7]])), S = K.decode(open(path.join(dir, 'blokken_U.js'))), P = K.PRESET, fout = [];
let t = Date.now();
for (const [naam, cfg, key] of [['V39co', P.V39co(), 'production'], ['V39cp', P.V39cp(), 'V39cp'], ['V39cq', P.V39cq(), 'V39cq'], ['V39cu', P.V39cu(), 'V39cu'],
  ['V39cp + JEV', {...P.V39cp(), jev: 1}, 'V39cp + JEV'], ['V39cq + JEV', {...P.V39cq(), jev: 1}, 'V39cq + JEV'], ['V39cu + JEV', {...P.V39cu(), jev: 1}, 'V39cu + JEV']]) {
  const r = K.evaluate(S, cfg); let bad = [], m = 0;
  S.cases.forEach((c, i) => { const g = rows.get(c.id)[key]; m += g ? 1 / g : 0; if ((g || 0) !== r[i]) bad.push(`${c.id}:${g}/${r[i]}`); });
  console.log(naam.padEnd(13), 'kern', K.mrr(r).toFixed(5), 'gemeten', (m / S.n).toFixed(5), 'andere rang', bad.length, 'van', S.n, bad.slice(0, 6).join(' '));
  if (bad.length) fout.push(naam);
}
z4(S, 'U');
console.log('seconden per berekening', ((Date.now() - t) / 11000).toFixed(3), '| cases', S.n, '| rijen', S.N, '| netwerken', S.varianten.join(', '));
for (const v of S.varianten.slice(1)) {
  K.addVariant(S, v, open(path.join(dir, `blokken_U_${v}.js`)));
  console.log('  ', v.padEnd(12), 'V39cu-opzet', K.mrr(K.evaluate(S, {...P.V39cu(), fp: v})).toFixed(5), 'netwerk alleen', S.solo[v] ? K.mrr(S.solo[v].map(x => x > 25 ? 0 : x)).toFixed(5) : '');
}
if (fs.existsSync(path.join(dir, 'blokken_R.js'))) {
  const R = K.decode(open(path.join(dir, 'blokken_R.js'))); const x = {V39cu: K.evaluate(R, P.V39cu()), vast: K.evaluate(R, {...P.V39cu(), zm: 'Z3', zoo: 'vast'}), vrij: K.evaluate(R, {...P.V39cu(), zm: 'Z3', zoo: 'vrij'})};
  z4(R, 'R');
  console.log('R3DEV', R.n, Object.entries(x).map(([k, v]) => k + ' ' + K.mrr(v).toFixed(5)).join(' | '), '(E5 0.5045, Z3 vast 0.5180, Z3 vrij 0.5257 in z3_on_e5final.json)');
  for (const v of R.varianten.slice(1)) { K.addVariant(R, v, open(path.join(dir, `blokken_R_${v}.js`))); console.log('  ', v.padEnd(12), K.mrr(K.evaluate(R, {...P.V39cu(), fp: v})).toFixed(5), 'alleen', R.solo[v] ? K.mrr(R.solo[v].map(q => q > 25 ? 0 : q)).toFixed(5) : ''); }
}
console.log(fout.length ? 'FOUT: ' + fout.join(', ') : 'GESLAAGD'); process.exit(fout.length ? 1 : 0);
