"""JSON/JSONL interface for classifier adapters and frozen candidate pools."""
import argparse,json
from pathlib import Path
from decision_layer import fit_policy,decide,candidate_plan,decision_json


def decision_cli():
    parser=argparse.ArgumentParser();sub=parser.add_subparsers(dest='command',required=True)
    fit=sub.add_parser('fit');fit.add_argument('--cases',type=Path,required=True);fit.add_argument('--models',type=Path,required=True);fit.add_argument('--domain',required=True);fit.add_argument('--out',type=Path,required=True)
    route=sub.add_parser('route');route.add_argument('--policy',type=Path,required=True);route.add_argument('--query',type=Path,required=True);route.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    if args.command=='fit':
        cases=[json.loads(l) for l in args.cases.read_text().splitlines() if l.strip()]
        result=fit_policy(cases,json.loads(args.models.read_text()),args.domain)
    else:
        query=json.loads(args.query.read_text());policy=json.loads(args.policy.read_text())
        decision=decide(policy,query['observations'],query['model_hashes'],query.get('domain','unknown'),query.get('ood',False))
        result={'decision':decision_json(decision),'plan':candidate_plan(query['candidates'],decision)}
    args.out.parent.mkdir(parents=True,exist_ok=True);args.out.write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':decision_cli()
