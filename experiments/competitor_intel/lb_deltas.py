"""Leaderboard deltas over time (owner 28-11: "we zien hoeveel punten ze in het leaderbord zijn gestegen met de wijzigingen").
Compares a fresh public leaderboard CSV with the oldest snapshot in ~/.casmi26_private/lb_history.jsonl (tracker tokens, so the
history holds no names). Per-team rows (with usernames, for linking to public notebook versions) go ONLY to
~/.casmi26_private/lb_deltas_<date>.json; stdout and --report get aggregates only. Also appends the fresh snapshot to the history.
Usage: python lb_deltas.py --lb <leaderboard.csv> [--report reports/lb_deltas_<date>.json]
Attribution: Claude (Opus 5.5), 28-11. No pandas.
"""
from __future__ import annotations
import argparse, csv, json, statistics, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_tracker import token, salt, HIST, PRIV, OWN_USER   # same HMAC token as the tracker


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--lb', type=Path, required=True); ap.add_argument('--report', type=Path)
    a = ap.parse_args(); key = salt(); now = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    rows = list(csv.DictReader(a.lb.open(encoding='utf-8-sig')))
    hist = [json.loads(l) for l in HIST.read_text().splitlines() if l.strip()]
    t_old = min(h['t'] for h in hist); old = {h['tok']: h for h in hist if h['t'] == t_old}
    out, ds = [], []
    for r in rows:
        tok = token('team', r['TeamId'], key); o = old.get(tok)
        rec = {'tok': tok, 'team_id': r['TeamId'], 'users': r.get('TeamMemberUserNames', ''), 'rank': int(r['Rank']), 'score': float(r['Score']),
               'subs': int(r['SubmissionCount']), 'own': OWN_USER in (r.get('TeamMemberUserNames') or '').split(',')}
        if o:
            rec.update(old_rank=o['rank'], old_score=o['score'], old_subs=o['subs'], d_score=round(rec['score'] - o['score'], 4), d_subs=rec['subs'] - o['subs'])
            ds.append(rec)
        out.append(rec)
    with HIST.open('a') as f:
        for r in out:
            f.write(json.dumps({'t': now, 'tok': r['tok'], 'rank': r['rank'], 'score': r['score'], 'subs': r['subs']}) + '\n')
    PRIV.joinpath(f"lb_deltas_{now[:10]}.json").write_text(json.dumps({'t_old': t_old, 't_new': now, 'teams': out}, indent=0))
    agg = {'t_old': t_old, 't_new': now, 'teams_now': len(out), 'teams_matched': len(ds), 'new_teams': len(out) - len(ds)}
    bands = [(1, 10), (11, 100), (101, 500), (501, 1000), (1001, 2000), (2001, 3000), (3001, 4000), (4001, 10**6)]
    agg['by_old_rank_band'] = []
    for lo, hi in bands:
        b = [r for r in ds if lo <= r['old_rank'] <= hi]
        if b:
            d = [r['d_score'] for r in b]
            agg['by_old_rank_band'].append({'band': f'{lo}-{hi if hi < 10**6 else "end"}', 'n': len(b), 'median_d': round(statistics.median(d), 4),
                                            'share_up_0.005': round(sum(x >= .005 for x in d)/len(b), 3), 'share_up_0.02': round(sum(x >= .02 for x in d)/len(b), 3),
                                            'max_d': round(max(d), 4), 'median_d_subs': statistics.median(r['d_subs'] for r in b)})
    top = sorted(ds, key=lambda r: -r['d_score'])
    agg['top_movers_anonymous'] = [{'old_rank': r['old_rank'], 'rank': r['rank'], 'old_score': r['old_score'], 'score': r['score'], 'd_score': r['d_score'], 'd_subs': r['d_subs']} for r in top[:40]]
    sc = [r['score'] for r in out]; agg['score_at_rank'] = {k: sc[k-1] for k in (1, 10, 50, 100, 500, 1000, 2000, 3000, 4000) if k <= len(sc)}
    own = [r for r in out if r['own']]; agg['own'] = [{k: r.get(k) for k in ('rank', 'score', 'old_rank', 'old_score', 'd_score')} for r in own]
    print(json.dumps(agg, indent=1))
    if a.report:
        a.report.write_text(json.dumps(agg, indent=1))


if __name__ == '__main__':
    sys.exit(main())
