"""Identity-paired scorecard across separate pilot executions. No model selection on HOLD."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np


def paired(left, right, cohort):
    def per_identity(path):
        groups={}
        for row in map(json.loads,path.read_text().splitlines()):
            if row['cohort']==cohort:
                groups.setdefault(row['metric_key'],[]).append(row['rr25'])
        return {key:float(np.mean(values)) for key,values in groups.items()}
    a,b=per_identity(left),per_identity(right)
    if set(a)!=set(b):
        raise ValueError('Unpaired evaluation identities')
    keys=sorted(a)
    delta=np.array([a[k]-b[k] for k in keys])
    rng=np.random.default_rng(37041)
    bootstrap=delta[rng.integers(len(delta),size=(2000,len(delta)))].mean(1)
    return {'identities':len(keys),'delta':float(delta.mean()),'ci95':np.quantile(bootstrap,[.025,.975]).tolist(),
            'scope':'exploratory reused R3 identities, fresh confirmation required'}


def main():
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);args=p.parse_args()
    root=args.root
    reports=[]
    for path in sorted(root.glob('pilots/V*/report.json')):
        report=json.loads(path.read_text())
        checkpoint=path.parent/'checkpoint.pt'
        assert hashlib.sha256(checkpoint.read_bytes()).hexdigest()==report['checkpoint_sha256']
        predictions=[json.loads(line) for line in (path.parent/'predictions.jsonl').read_text().splitlines()]
        panels={}
        for row in predictions:
            assert len(row['metric_key'])==14 and row['smiles'] and np.isfinite(row['score'])
            panels.setdefault((row['query_id'],row['class']),[]).append(row)
        for rows in panels.values():
            assert len({r['metric_key'] for r in rows})==len(rows)
            assert [r['rank'] for r in rows]==list(range(1,len(rows)+1))
        reports.append(report)
    assert {r['version'] for r in reports}=={'V37','V38','V39','V40','V41'}
    comparisons={}
    variants={'V40_mask_vs_plain':('pilots/V40','pilots/V38'),
              'V40_same_molecule_simulation':('with_teacher_same/V40','pilots/V40'),
              'V40_extra_molecules':('with_teacher/V40','with_teacher_same/V40')}
    for name,(left,right) in variants.items():
        a,b=root/left/'paired_rows.jsonl',root/right/'paired_rows.jsonl'
        if a.exists() and b.exists():
            comparisons[name]={cohort:paired(a,b,cohort) for cohort in ('R3DEV','R3HOLD')}
        else:
            comparisons[name]={'status':'not_tested'}
    output={'status':'five_prototypes_completed','official_score':None,'reports':reports,
            'V40_paired_ablations':comparisons,'release_status':'research_only',
            'fresh_confirmation':False,'full_V26e_comparison':False,'colab_tested':False}
    (root/'scorecard.json').write_text(json.dumps(output,indent=2))
    print(json.dumps({r['version']:r['results'] for r in reports},indent=2))


if __name__=='__main__':
    main()
