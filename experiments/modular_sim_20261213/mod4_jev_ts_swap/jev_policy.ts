// TypeScript port of rerank_core.py: the same decisions from the same typed input. Run: node --experimental-strip-types jev_policy.ts fixtures.json out.json
import { readFileSync, writeFileSync } from "node:fs";
export type RuleOutcome = { kind: "support" | "contradiction"; value: number; reason: string } | { kind: "notApplicable" | "missing"; reason: string };
export type Action = "keepBaseline" | "scoreWiderList" | "compareTopTwo" | "compareTwoThree";
export interface Policy { action: Action; channels: Record<string, { weight: number; sign: 1 | -1 }>; width: number; pair?: { features: string[]; w: number[] } }
export interface Query { id: string; keys: string[]; e5: number[]; features: Record<string, (number | null)[]>; policy: Policy }
export interface Decision { id: string; action: Action; order: string[]; evidence: { ruleId: string; outcome: RuleOutcome }[]; events: { key: string; before: number; after: number }[] }
/** Standard score; a missing value counts as the mean (no evidence), a constant column as zero. */
export function zs(x: (number | null)[]): number[] {
  const v = x.filter((q): q is number => q !== null && Number.isFinite(q));
  if (v.length < 2) return x.map(() => 0);
  const m = v.reduce((a, b) => a + b, 0) / v.length, sd = Math.sqrt(v.reduce((a, b) => a + (b - m) ** 2, 0) / v.length);
  return sd > 1e-9 ? x.map((q) => (q !== null && Number.isFinite(q) ? (q - m) / sd : 0)) : x.map(() => 0);
}
function check(q: Query): void {
  if (new Set(q.keys).size !== q.keys.length) throw new Error(`${q.id}: dubbele kandidaat`);
  for (const [k, v] of [["e5", q.e5] as const, ...Object.entries(q.features)]) if (v.length !== q.keys.length) throw new Error(`${q.id}: lengte van ${k}`);
  for (let i = 1; i < q.e5.length; i++) if (q.e5[i] > q.e5[i - 1]) throw new Error(`${q.id}: basis is niet op E5 gesorteerd`);
}
export function decide(q: Query): Decision {
  check(q);
  const n = q.keys.length, p = q.policy, evidence: Decision["evidence"] = []; let order = q.keys.map((_, i) => i);
  if (p.action === "scoreWiderList") {
    const s = zs(q.e5);
    for (const [c, { weight, sign }] of Object.entries(p.channels)) {
      const x = q.features[c];
      if (!x || x.every((v) => v === null)) { evidence.push({ ruleId: c, outcome: { kind: "missing", reason: "geen waarde voor dit molecuul" } }); continue; }
      const z = zs(x); if (z.every((v) => v === 0)) { evidence.push({ ruleId: c, outcome: { kind: "notApplicable", reason: "alle kandidaten gelijk" } }); continue; }
      z.forEach((v, i) => { s[i] += weight * sign * v; }); evidence.push({ ruleId: c, outcome: { kind: sign * z[0] >= 0 ? "support" : "contradiction", value: sign * z[0], reason: "standaardscore van nummer 1" } });
    }
    const w = Math.min(n, p.width); order = [...order.slice(0, w).sort((a, b) => s[b] - s[a] || a - b), ...order.slice(w)];
  } else if ((p.action === "compareTopTwo" || p.action === "compareTwoThree") && p.pair) {
    const i = p.action === "compareTopTwo" ? 0 : 1;
    if (n > i + 1) {
      let t = p.pair.w[0]; p.pair.features.forEach((f, j) => { const z = zs(f === "_e5" ? q.e5 : q.features[f] ?? q.keys.map(() => null)); t += p.pair!.w[j + 1] * (z[i + 1] - z[i]); });
      evidence.push({ ruleId: `pair_${i + 1}_${i + 2}`, outcome: { kind: t > 0 ? "contradiction" : "support", value: t, reason: "log-kansverhouding van de laagste tegen de hoogste plaats" } }); if (t > 0) [order[i], order[i + 1]] = [order[i + 1], order[i]];
    } else evidence.push({ ruleId: `pair_${i + 1}_${i + 2}`, outcome: { kind: "notApplicable", reason: "te weinig kandidaten" } });
  }
  return { id: q.id, action: p.action, order: order.map((i) => q.keys[i]), evidence, events: order.flatMap((b, a) => (a === b ? [] : [{ key: q.keys[b], before: b + 1, after: a + 1 }])) };
}
const [, , input, output] = process.argv;
if (input && output) { const r = (JSON.parse(readFileSync(input, "utf8")) as Query[]).map((q) => { try { return decide(q); } catch (e) { return { id: q.id, error: (e as Error).message }; } }); writeFileSync(output, JSON.stringify(r)); }
