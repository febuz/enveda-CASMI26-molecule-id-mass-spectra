// Calculation core of the composer: from the saved scores of every model block to the rank of the truth, per case, for any choice of blocks and weights.
// The same steps as the notebook (casmi_final.py, finalize_cascade_and_late_dedup, zoo_compose, jev/ranker.py). Runs in the page and in node; bouw/test_rekenkern.js
// checks that the four run versions, with and without JEV, give back the ranks that were measured.
(root => {
const EVW = {ev_c104_lib_t2_guard: .06, ev_peel_xlib_consensus: .09, ev_bruker_timstof_cal: .07, ev_bit_loglik: .05, ev_neighbor_net: .07, ev_formula_docs: .08, ev_aprior_adduct: .03, ev_vt0_parent: .02, ev_stability_peel: .01, ev_bio5_feedback: .02};
const W5 = [.40, .20, .15, .10, .15];
// fp: fingerprint network; w: the five rankers P, B, S, R4b, R4s; l2 and zoomix: share of that model in the leading score; e5w: weight of the leading score among the evidence;
// gate: margin for a swap at rank 1; zoo: 'uit', 'vast' (rank 1 locked), 'vrij'; zm: which ranker, 'Z3' or 'Z4' (out of fold); jev: strength of the JEV features; jevset: fold weights of which version
const base = () => ({fp: 'v7', w: W5.slice(), pop: .15, l2: 0, zoomix: 0, e5w: .24, ev: {...EVW}, gate: 1.25, tail: true, zoo: 'uit', zm: 'Z4', jev: 0});
const PRESET = {V39co: base, V39cp: () => ({...base(), zoo: 'vast', zm: 'Z3'}), V39cq: () => ({...base(), zoo: 'vrij', zm: 'Z3'}), V39cu: () => ({...base(), e5w: 1, ev: Object.fromEntries(Object.keys(EVW).map(k => [k, 0])), gate: 999})};
PRESET.V39cv = () => ({...PRESET.V39cu(), zoomix: .5});      // half E5, half the new ranker (zm 'Z4', out of fold)

const bytes = s => typeof atob === 'function' ? Uint8Array.from(atob(s), c => c.charCodeAt(0)) : new Uint8Array(Buffer.from(s, 'base64'));
const arr = (T, s) => { const b = bytes(s); return new T(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)); };
const f32 = (s, q) => Float32Array.from(arr(Int16Array, s), x => x / q);

function decode(o) {
  const S = {set: o.set, cases: o.cases, rankers: o.rankers, evn: o.ev, solo: o.solo || {}, jev: o.jev, varianten: o.varianten, meting: o.meting, E: o.ev.length};
  S.n = o.cases.length; S.off = new Int32Array(S.n + 1); o.cases.forEach((c, i) => { S.off[i + 1] = S.off[i] + c.k; }); S.N = S.off[S.n];
  S.pop = arr(Float32Array, o.pop); S.l2 = f32(o.l2, o.scale.l2); S.zoo = f32(o.zoo, o.scale.zoo); S.zr = arr(Uint16Array, o.zr); S.zoo4 = f32(o.zoo4, o.scale.zoo4); S.zr4 = arr(Uint16Array, o.zr4); S.z4 = o.z4; S.z4controle = o.z4controle; S.w = arr(Float32Array, o.w); S.rl = arr(Uint16Array, o.rl); S.re = arr(Uint16Array, o.re);
  S.kid = arr(Uint16Array, o.kid); S.pid = arr(Uint16Array, o.pid); S.y = arr(Uint8Array, o.y); S.ev = o.evz ? arr(Float32Array, o.evz) : new Float32Array(0); S.J = arr(Float32Array, o.J);
  S.K = 4 + S.E; S.mom = arr(Float32Array, o.mom); S.z = {v7: arr(Float32Array, o.z)}; S.momz = {v7: arr(Float32Array, o.momz)};
  if (S.z.v7.length !== 5 * S.N || S.ev.length !== S.E * S.N || S.J.length !== 10 * S.N || S.mom.length !== S.n * (S.K + S.K * (S.K + 1) / 2)) throw new Error('blokken: lengte klopt niet');
  return S;
}
function addVariant(S, name, o) {       // stored as the difference with v7
  const d = arr(Int16Array, o.dz), z = new Float32Array(d.length), b = S.z.v7;
  for (let i = 0; i < d.length; i++) z[i] = b[i] + d[i] / o.schaal;
  S.z[name] = z; S.momz[name] = arr(Float32Array, o.momz);
}

const byDesc = (v, m, ix) => { for (let i = 0; i < m; i++) ix[i] = i; return ix.subarray(0, m).sort((a, b) => v[b] - v[a] || a - b); };
const BUF = 4096, ix1 = new Int32Array(BUF), ix2 = new Int32Array(BUF);

// Ranks of the truth: 0 = not in the top 25. lists: also return the key numbers of every list (for the comparison of cases)
function evaluate(S, c, want = {}) {
  const K = S.K, D = 5 + K, N = S.N, z = S.z[c.fp], mz = S.momz[c.fp], out = new Uint8Array(S.n), lists = want.lists ? [] : null, evw = S.evn.map(k => c.ev[k] || 0), anyEv = evw.some(x => x), L2 = 5 + 1, Z4 = c.zm === 'Z4', ZO = 5 + 2 + Z4, zs = Z4 ? S.zoo4 : S.zoo, zrk = Z4 ? S.zr4 : S.zr;
  if (!z) throw new Error('netwerk ' + c.fp + ' is niet geladen');
  const C = new Float64Array(D * D), mu = new Float64Array(D), a = new Float64Array(D), b = new Float64Array(D), l = new Float64Array(BUF), e = new Float64Array(BUF), rrf = new Float64Array(BUF);
  // the places in the whole pool are known exactly for the two orders that were run; for other weights they are counted over the kept rows and the sample
  const runL = c.fp === 'v7' && !c.l2 && !c.zoomix && c.pop === .15 && W5.every((x, i) => c.w[i] === x), runE = runL && c.e5w === .24 && S.evn.every(k => c.ev[k] === EVW[k]);
  const jw = S.jev[c.jevset || (c.zoo === 'vast' ? 'V39cp' : c.zoo === 'vrij' ? 'V39cq' : 'V39cu')], sgn = S.jev.teken;
  const sd = v => { let s = 0; for (let i = 0; i < D; i++) if (v[i]) for (let j = 0; j < D; j++) if (v[j]) s += v[i] * v[j] * C[i * D + j]; return Math.sqrt(Math.max(0, s)); };
  const norm = v => { const s = sd(v); for (let i = 0; i < D; i++) v[i] = s > 1e-12 ? v[i] / s : 0; };
  for (let q = 0; q < S.n; q++) {
    const o = S.off[q], m = S.off[q + 1] - o;
    { // full-pool means and covariances of the columns [five rankers, popularity, L2, zoo Z3, zoo Z4, evidence]
      const t = K + K * (K + 1) / 2, p = q * t; mu.fill(0); for (let i = 0; i < K; i++) mu[5 + i] = S.mom[p + i];
      let r = p + K; for (let i = 0; i < K; i++) for (let j = i; j < K; j++) C[(5 + i) * D + 5 + j] = C[(5 + j) * D + 5 + i] = S.mom[r++];
      const s = q * 5 * D; for (let i = 0; i < 5; i++) for (let j = 0; j < D; j++) { C[i * D + j] = mz[s + i * D + j]; C[j * D + i] = C[i * D + j]; }
    }
    a.fill(0); for (let i = 0; i < 5; i++) a[i] = c.w[i]; a[5] = c.pop; norm(a);
    if (c.l2) { for (let i = 0; i < D; i++) a[i] *= 1 - c.l2; a[L2] += c.l2; norm(a); }
    if (c.zoomix) { for (let i = 0; i < D; i++) a[i] *= 1 - c.zoomix; a[ZO] += c.zoomix; norm(a); }
    const m0 = a[5] * mu[5] + a[L2] * mu[L2] + a[ZO] * mu[ZO];
    for (let i = 0; i < m; i++) { const x = o + i; let s = a[5] * S.pop[x] + a[L2] * S.l2[x] + a[ZO] * zs[x] - m0; for (let r = 0; r < 5; r++) if (a[r]) s += a[r] * z[r * N + x]; l[i] = s; }
    const il = byDesc(l, m, ix1); let E = l;
    let acc = 0; for (let i = 0; i < m; i++) { const j = il[i]; rrf[j] = 1 / (4 + (runL ? S.rl[o + j] : acc)); acc += S.w[o + j]; }
    if (anyEv && c.e5w + 1 > 1) {
      for (let i = 0; i < D; i++) b[i] = a[i] * c.e5w; for (let i = 0; i < S.E; i++) b[9 + i] += evw[i];
      const s = sd(b); let mb = 0; for (let i = 5; i < D; i++) mb += b[i] * mu[i];
      for (let i = 0; i < m; i++) { const x = o + i; let t = c.e5w * (l[i] + m0); for (let r = 0; r < S.E; r++) if (evw[r]) t += evw[r] * S.ev[r * N + x]; e[i] = s > 1e-12 ? (t - mb) / s : 0; }
      E = e; const ie = byDesc(e, m, ix2); acc = 0; for (let i = 0; i < m; i++) { const j = ie[i]; rrf[j] += .75 / (4 + (runE ? S.re[o + j] : acc)); acc += S.w[o + j]; }
    } else for (let i = 0; i < m; i++) rrf[i] *= 1.75;
    // best row per key, then the keys in the order of first appearance
    const best = new Map();
    for (let i = 0; i < m; i++) { const k = S.kid[o + i]; if (k === 65535) continue; const h = best.get(k); if (h === undefined || rrf[i] > rrf[h] || (rrf[i] === rrf[h] && E[i] > E[h])) best.set(k, i); }
    const keys = [...best.keys()], row = [...best.values()];
    let lb = 0, eb = 0; for (let i = 1; i < row.length; i++) { if (l[row[i]] > l[row[lb]]) lb = i; if (E[row[i]] > E[row[eb]]) eb = i; }
    const r1 = eb !== lb && E[row[eb]] - E[row[lb]] >= c.gate ? eb : lb;
    const ord = keys.map((_, i) => i).sort((x, y) => rrf[row[y]] - rrf[row[x]] || E[row[y]] - E[row[x]] || x - y);
    let L = [r1]; const cut = c.tail ? 14 : 25;
    for (const i of ord) { if (L.length >= cut) break; if (i !== r1) L.push(i); }
    if (c.tail && L.length === cut) {
      const used = new Set(L), pre = new Set(L.map(i => S.pid[o + row[i]]));
      for (const i of ord) { if (L.length >= 25) break; const p = S.pid[o + row[i]]; if (!used.has(i) && !pre.has(p)) { used.add(i); pre.add(p); L.push(i); } }
      for (const i of ord) { if (L.length >= 25) break; if (!used.has(i)) { used.add(i); L.push(i); } }
    }
    if (c.zoo !== 'uit') {     // rank 1 locked or free; candidates without a zoo score keep their place
      const zr = i => zrk[o + row[i]], lock = c.zoo === 'vast', fix = new Map(); for (let p = lock ? 1 : 0; p < L.length; p++) if (!zr(L[p])) fix.set(p, L[p]);
      if (lock) fix.set(0, L[0]);
      const used = new Set(fix.values()), st = keys.map((_, i) => i).filter(i => zr(i) && !used.has(i)).sort((x, y) => zr(x) - zr(y)), nw = [];
      for (let p = 0, j = 0; p < 25; p++) if (fix.has(p)) nw.push(fix.get(p)); else if (j < st.length) nw.push(st[j++]);
      L = nw;
    }
    if (c.jev) {
      const w = jw[S.cases[q].fold], s = L.map((i, p) => { const x = (o + row[i]) * 10; let t = -Math.log(p + 1); for (let f = 0; f < 9; f++) if (w[f]) t += c.jev * sgn[f] * w[f] * S.J[x + f]; return S.J[x + 9] ? t - 1e6 : t; });
      L = L.map((_, p) => p).sort((x, y) => s[y] - s[x] || x - y).map(p => L[p]);
    }
    for (let p = 0; p < L.length; p++) if (S.y[o + row[L[p]]]) { out[q] = p + 1; break; }
    if (lists) lists.push(L.map(i => keys[i]));
  }
  return want.lists ? {rank: out, lists} : out;
}
const mrr = r => { let s = 0; for (const x of r) if (x) s += 1 / x; return s / (r.length || 1); };
const api = {EVW, W5, PRESET, base, decode, addVariant, evaluate, mrr};
if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.KERN = api;
})(typeof window !== 'undefined' ? window : globalThis);
