"""Merge a Meta Kaggle profiles/background run (e.g. ranks 2001-3000) into the private research store (owner 23-11).
- profiles.json -> meta_profiles.json (new teams only, existing entries kept) and an automatic research note per team without
  a note (public, professional platform data only);
- background.json -> merged into ~/.casmi26_private/background.json (users and teams united, clusters concatenated).
Attribution: Claude (Opus 5.5), 23-11.
"""
from pathlib import Path
import argparse, json, sys

PRIV = Path.home()/'.casmi26_private'
TIER = {'0': 'Novice', '1': 'Contributor', '2': 'Expert', '3': 'Master', '4': 'Grandmaster', '5': 'Staff'}


def note_for(team, prof):
    mem = [m for m in prof.get('members', []) if m.get('found')]
    prof_s = '; '.join(f"{TIER.get(str(m.get('tier')), '?')}, {m.get('comps', 0)} andere wedstrijden, medailles "
                       f"{m['medals']['goud']}/{m['medals']['zilver']}/{m['medals']['brons']}" for m in mem) or 'niet gevonden in Meta Kaggle'
    orgs = sorted({o for m in mem for o in m.get('orgs') or []})
    kern = sum(len(m.get('casmi_kernels') or []) for m in mem); ds = sum(len(m.get('casmi_datasets') or []) for m in mem)
    return {'profiel': f"{prof_s}; {team['subs']} inzendingen", 'affiliatie (publiek)': ', '.join(orgs) + ' (Kaggle-org)' if orgs else '–', 'papers': 'geen',
            'methodesignalen': (', '.join(prof.get('casmi_tags') or []) or 'geen') + f"; {kern} openbare CASMI-notebooks, {ds} eigen CASMI-datasets",
            'wat wij leren': '–', 'zekerheid': 'laag', 'basis': 'Meta Kaggle (automatisch, zelf-vermeld platformgegevens)',
            'methode (afgeleid)': prof.get('inferred_method', '–'), 'methode-zekerheid': prof.get('method_confidence', 'laag')}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--run', type=Path, required=True, help='folder with profiles.json and background.json')
    ap.add_argument('--members', type=Path, required=True); a = ap.parse_args()
    teams = {str(t['team_id']): t for t in json.loads(a.members.read_text())}
    prof = json.loads((a.run/'profiles.json').read_text()); bg_new = json.loads((a.run/'background.json').read_text())
    meta = json.loads((PRIV/'meta_profiles.json').read_text()); notes = json.loads((PRIV/'research_notes.json').read_text())
    added_m = added_n = 0
    for tid, p in prof.items():
        if tid not in meta:
            meta[tid] = p; added_m += 1
        if tid not in notes and tid in teams:
            notes[tid] = note_for(teams[tid], p); added_n += 1
    bg = json.loads((PRIV/'background.json').read_text())
    bg['users'].update({k: v for k, v in bg_new['users'].items() if k not in bg['users']})
    bg['teams'].update({k: v for k, v in bg_new['teams'].items() if k not in bg['teams']}); bg['clusters'] += bg_new.get('clusters', [])
    for f, d in (('meta_profiles.json', meta), ('research_notes.json', notes), ('background.json', bg)):
        (PRIV/f).write_text(json.dumps(d, ensure_ascii=False)); (PRIV/f).chmod(0o600)
    print(json.dumps({'meta_added': added_m, 'notes_added': added_n, 'bg_users': len(bg['users']), 'bg_teams': len(bg['teams'])}))


if __name__ == '__main__':
    sys.exit(main())
