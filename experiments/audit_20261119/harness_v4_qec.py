"""Harness v4 NP protocol, DEV only, with error-correction-inspired purification of each molecule's spectra (QEC-1; owner 21-11).

Purification (spectral_qec.purify) runs after any perturbation, before every feature. Library vectors are unchanged (the
references are already curated single spectra). HOLDOUT groups are removed before any computation.
"""
import sys, importlib.util
assert importlib.util.find_spec('pandas') is None
import harness_v3 as H
import harness_v4 as V4
import spectral_qec as Q


def build_groups_dev(a, log=lambda **k: None):
    G = V4.build_groups_np(a, log)
    G['groups'] = [g for g in G['groups'] if g['split'] == 'DEV']
    log(stage='qec_variant', variant='QEC-1 repetition code', dev_groups=len(G['groups']))
    return G


def purify_logged(spectra):
    out = Q.purify(spectra)
    return out


if __name__ == '__main__':
    H.PURIFY = purify_logged
    H.PROTOCOL = build_groups_dev
    rc = H.main()
    print({'qec_stats': Q.last_stats}, flush=True)
    sys.exit(rc)
