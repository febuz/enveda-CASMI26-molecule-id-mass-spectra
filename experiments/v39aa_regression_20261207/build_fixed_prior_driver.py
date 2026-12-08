"""Create an isolated research driver, pinning V39s and the training CSI prior.

Does not modify the parent driver, release code, notebook or official output.
"""
import argparse,hashlib,json
from pathlib import Path


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,required=True);ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args();source=a.source.read_text();digest=hashlib.sha256(source.encode()).hexdigest()
    assert digest=='cec8cb82094c4d742bebde16203ccbd8e9c61acb1cd3030bef083ea3a0f07706'
    old='    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()'
    assert source.count(old)==1
    source=source.replace(old,"    ap.add_argument('--csi-fixed-prior', type=Path)\n"
        "    ap.add_argument('--csi-fixed-prior-sha256')\n"
        "    ap.add_argument('--csi-fixed-prior-vector-sha256')\n"+old)
    start=source.index('    if a.csi_logodds_blend > 0:\n')
    end=source.index("        log(stage='csi_bit_priors_ready'",start)
    end=source.index('\n',end)+1
    replacement='''    if a.csi_logodds_blend > 0:
        from fixed_prior import load_fixed_prior
        if not (a.csi_fixed_prior and a.csi_fixed_prior_sha256 and a.csi_fixed_prior_vector_sha256):
            raise ValueError('Training/inference CSI prior contract required; no dynamic fallback')
        _pi_csi = load_fixed_prior(a.csi_fixed_prior, a.csi_fixed_prior_sha256, a.csi_fixed_prior_vector_sha256)
        csi_log_pi = np.log(_pi_csi); csi_log_1mpi = np.log(1.0 - _pi_csi)
        csi_prior_audit = {'status': 'loaded_fixed_training_prior', 'source_sha256': a.csi_fixed_prior_sha256,
                           'prior_vector_sha256': a.csi_fixed_prior_vector_sha256, 'blend': float(a.csi_logodds_blend)}
        log(stage='csi_bit_priors_ready', fixed_training_prior=True, blend=float(a.csi_logodds_blend))
'''
    source=source[:start]+replacement+source[end:]
    compile(source,str(a.out),'exec')
    assert a.out.resolve()!=a.source.resolve() and not a.out.exists()
    a.out.write_text(source)
    report={'status':'BUILT_RESEARCH_ONLY','parent_sha256':digest,'output_sha256':hashlib.sha256(source.encode()).hexdigest(),
            'requires_fixed_training_prior':True,'production_modified':False,'quality_measured':False}
    a.out.with_suffix('.build.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))


if __name__=='__main__':main()
