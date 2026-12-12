// Runs the 20 fixed questions through the same BM25 as kennis.js (functions are cut from that file, not rewritten).
import {readFileSync} from 'node:fs'; import {gunzipSync} from 'node:zlib'; const p = process.argv[2], s = readFileSync(p + '/kennis.js', 'utf8'), raw = readFileSync(p + '/kennis/lightrag.js', 'utf8');
globalThis.window = globalThis; globalThis.KENNIS_DATA = {}; const kop = raw.slice(0, 120);
const G = JSON.parse(gunzipSync(Buffer.from(/'([^']+)'/.exec(raw)[1], 'base64')));
const norm = eval('(' + /const norm = ([^;\n]+?)(?:, \w+ = |;)/.exec(s)[1] + ')'), blok = s.slice(s.indexOf('const STOP ='), s.indexOf('function vraagvak')); const woorden = new Function('norm', blok + 'return woorden')(norm);
const body = s.slice(s.indexOf('if (!G.ix)'), s.indexOf('const cs = new Set(r.map')).replace(/  const N = /, 'const N = ');
const zoek = new Function('G', 'woorden', 'q', "const rij_ = woorden(q), w = [...new Set(rij_)], paar = rij_.slice(1).map((x, i) => rij_[i] + ' ' + x);" + body + 'return r;'); let ok = 0;
for (const [q, sid, re] of JSON.parse(readFileSync(new URL('vragen20.json', import.meta.url)))) {
  const r = zoek(G, woorden, q).slice(0, 3).map(x => G.tekst[x[1]]), hit = r.findIndex(t => new RegExp(sid).test(t[0]) && new RegExp(re).test(t[1])); ok += hit >= 0; console.log(hit >= 0 ? 'goed ' + (hit + 1) : 'MIS   ', q, '|', r.map(t => t[0] + ' ' + t[1].slice(0, 50).replace(/\n/g, ' ')).join(' || ')); }
console.log(ok + ' van 20 in de top 3');
