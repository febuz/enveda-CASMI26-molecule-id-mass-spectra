#!/usr/bin/env python3
"""From an offline MRR@25 to an expected leaderboard MRR@25. Anchors: own notebooks with BOTH a set score and a leaderboard score.
  kalibratie.py             table for the current candidates
  kalibratie.py V 0.5494           one forecast from set V only              (from kalibratie import forecast)
  kalibratie.py M 0.5494 0.8483    one forecast from the mixture: set V and panel K1 (known substances), S = W x K1 + (1-W) x V; since amendment 13 this is the measure
Use it for levels only, never to rescale a difference between two notebooks. Add an anchor only with a score made BEFORE the leaderboard result."""
import json, math, statistics as st, sys
ANCHORS = {'V39co': {'V': .5308, 'U': .6400, 'K1': .9226, 'LB': .384}, 'V39cp': {'V': .5242, 'U': .6385, 'K1': .9242, 'LB': .381}, 'V39cq': {'V': .5216, 'K1': .8967, 'LB': .364}}   # V: 819 mol., U: U-vast 1,040 mol.
W = .22   # assumed share of test molecules with a public spectrum: middle of two forum estimates (0.16 and 0.28), not measured
mix = lambda v, k1, w=W: w*k1+(1-w)*v
for _a in ANCHORS.values():
    if 'K1' in _a and 'V' in _a: _a['M'] = mix(_a['V'], _a['K1'])
FLOOR = .020   # sampling SD of one leaderboard score of about 400 molecules; the spread is never smaller than this
def forecast(s, x):
    f = [a['LB']/a[s] for a in ANCHORS.values() if s in a]; n = len(f); m = st.mean(f); sd = st.stdev(f); e = x*m; w = max(FLOOR, x*sd*math.sqrt(1+1/n)); return {'set': s, 'offline': x, 'ankers': n, 'factor': round(m, 4), 'factor_sd': round(sd, 4), 'verwacht_LB': round(e, 3), 'sd': round(w, 3), 'band_1sd': [round(e-w, 3), round(e+w, 3)], 'band_2sd': [round(e-2*w, 3), round(e+2*w, 3)], 'nodig_voor_0.80': round(.80/m, 3)}
if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[1] == 'M': print(json.dumps(forecast('M', round(mix(float(sys.argv[2]), float(sys.argv[3])), 4)))); sys.exit()
    if len(sys.argv) == 3: print(json.dumps(forecast(sys.argv[1], float(sys.argv[2])))); sys.exit()
    for a, d in ANCHORS.items(): print(a, d, {s: round(d['LB']/d[s], 4) for s in 'VU' if s in d}, 'afwijking in %', {s: round(100*(d['LB']/d[s]-1), 1) for s in 'VU' if s in d})
    for n, v, k in (('V39cu', .5371, .9258), ('V39cv', .5494, .8483), ('V39cx', .5514, .9335), ('V39cy', .5481, .9200)): print(n, 'mengsel', json.dumps(forecast('M', round(mix(v, k), 4)))); print('      alleen V', json.dumps(forecast('V', v)))
