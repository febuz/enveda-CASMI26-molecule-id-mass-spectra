"""Generate the 69-row lineage table of the zoo reranker's e5 columns (b0): CSV + markdown block for docs/LINEAGE_E5_69_20261211.md.
Claude 0440f7, 11 December 2026. Every statement below is backed by a check in experiments/zoo_20261211/ or node2 zoo_20261211/lineage/."""
import csv
import sys
from pathlib import Path

from e5_contract import B0, ST   # runs on node2 (polars); the laptop only holds code

FAM = {}
def fam(cols, **kw):
    for c in cols:
        FAM[c] = kw

T_HARNESS = 'R3-harnas harness_t9.py (lib=multi) -> e5full'
fam(['mass', 'logp', 'tpsa', 'hbd', 'hba', 'rings', 'rotatable', 'sp3', 'heavy', 'fp_density', 'mass_error_ppm'],
    familie='1 descriptor/massa', training=T_HARNESS + ', numeric_contract.pair_features', productie='casmi_final -> candidate_panel -> numeric_contract.pair_features',
    pariteit='identiek: numeric_contract.py byte-gelijk (sha 48f93baf)', lek='nee', herstel='geen; RDKit-versie harnas vastleggen (productie eist 2026.03.3)')
fam(['cut_applicable', 'cut_intensity_coverage', 'cut_log_hypotheses', 'cut_match_precision', 'cut_peak_coverage', 'cut_spectrum_count',
     'cut_top10_coverage', 'loss_intensity_coverage'],
    familie='2 fragmentcontract v1', training=T_HARNESS + ', fragment_contract.fragment_chunk', productie='fragment_contract.fragment_chunk',
    pariteit='identiek: fragment_contract.py byte-gelijk (sha 407b9fa4)', lek='nee', herstel='geen')
fam(['v2_int1', 'v2_int12w', 'v2_loghyp', 'v2_loss', 'v2_parsimony', 'v2_peak12w', 'v2_precision', 'v2_top10w'],
    familie='3 fragmentcontract v2', training=T_HARNESS + ', fragment_contract_v2.fragment_chunk_v2', productie='fragment_contract_v2.fragment_chunk_v2',
    pariteit='identiek: fragment_contract_v2.py byte-gelijk (sha 67498446)', lek='nee', herstel='geen')
fam(['dmax', 'dmargin', 'emax', 'emargin', 'n_hit05', 'n_hit07', 'n_ehit05', 'top1cnt', 'library'],
    familie='4 bibliotheekquery', training=T_HARNESS + ' (eigen querylus, margins())', productie='query_features.candidate_panel (nbmask=CAPMASK, eigen margins())',
    pariteit='code verschilt (diff 0,49 gelijk); direct/entropie in beide uit alle rijen; numeriek ongeverifieerd', lek='nee',
    herstel='meten op een productiedump (verdeling tegen training); harnas-pariteit 30-11 was harnas-harnas')
fam(['analog'],
    familie='4 bibliotheekquery', training=T_HARNESS + ': analoge buren uit de volledige bibliotheek', productie='candidate_panel met nbmask: analoge buren alleen uit cap-3-rijen (V39s)',
    pariteit='definitie verschilt (bibliotheekdeel voor analoge buren)', lek='nee',
    herstel='open: meten op productiedump; keuze bij forum (Stage 5 met of zonder --library-cap voor de rerankroute)')
fam(['log_candidate_count'],
    familie='5 pool/engine', training=T_HARNESS + ' over de harnaspool (PubChem rang2 tot 1487)', productie='pair_features over de productiepool (pubchem_k2 1500)',
    pariteit='zelfde formule; de pool verschilt door de catalogus-VT-laag (tot 1.700 rijen per view, alleen in productie)', lek='nee', herstel='meten (H3)')
fam(['rk'],
    familie='5 pool/engine', training='harnas + fix_rk (HX-00): rk opnieuw met coconut=0 voor nieuwe-waarheidrijen', productie='engine.predict (experimental_ranker.txt)',
    pariteit='engine byte-gelijk (sha e82e3775); trainingswaarde voor nieuwe waarheid is nagebootst', lek='ja: label-afhankelijke correctie (coconut)',
    herstel='bronpariteit-AUC vóór verpakken (WS5-poort)')
fam(['fp_mlp', 'fp_mlp_gap'],
    familie='6 FPNet', training='s1d_v7 (r3_e5_retrain.py) over de harnaspool; prior = 25.000 trainings-SMILES (steekproef)',
    productie='fp_probabilities + --fpnet-use-tf-mlp-mean + --csi-logodds-blend 0.5; prior = alle unieke cap-3-bibliotheek-SMILES (--csi-max 0)',
    pariteit='gewichten byte-gelijk (fpnet_tf/mlp), formule en spectrumweging gelijk; CSI-prior verschilt (steekproef tegen volledig)', lek='nee',
    herstel='herbouw frame met prior over alle geschikte SMILES (actie H2)')
fam([c for c in ST if c != 'st_abs_ppm'],
    familie='7 relatief binnen view', training='add_struct_feats (analyze_h2b) na de PubChem-kap 300, vóór de T2-ouderfilter',
    productie='E5DUMP-blok casmi_final over alle records (pool tot 1500, T2 blijft)',
    pariteit='formule gelijk (595/750 views tot 1,9e-6); populatie verschilt: kap 300 tegen 1500, en 155 views met T2-rijen-met-ouder', lek='nee',
    herstel='herbouw frame op productiepool (actie H2); contract bouwt alleen ontbrekende kolommen na')
fam(['st_abs_ppm'],
    familie='7 relatief binnen view', training='add_struct_feats: |ppm|, null -> 99', productie='E5DUMP: |nan_to_num(ppm, 99)|',
    pariteit='gelijk (herbouw 0 afwijking)', lek='nee', herstel='geen')
fam(['_sP', '_sB', '_sS', '_sR4b', '_sR4s'],
    familie='8 basisrankers', training='prepare_e5_full: 3 LightGBM-seeds per ranker, gemiddeld, na de T2-ouderfilter',
    productie='casmi_final E5_specR4: dezelfde 5 rankers (kernel-outputs)',
    pariteit='artefacten gelijk (kernels laatst gedraaid 15-25 nov, kopie 28 nov); invoer erft verschillen van analog, fp_mlp en st_*',
    lek='ja voor P/B/R4b: coconut als invoer, voor nieuwe waarheid op 0 gezet', herstel='herbouw H2; bronpariteit-AUC vóór verpakken')
fam(['_zP', '_zB', '_zS', '_zR4b', '_zR4s'],
    familie='8 basisrankers', training='z per view na de T2-ouderfilter (populatie kap 300)', productie='_zn over alle records',
    pariteit='formule gelijk (herbouw <= 1e-4); populatie verschilt', lek='zie _s', herstel='herbouw H2')
fam(['_e5'],
    familie='9 E5-combinatie', training='0,40 zP + 0,20 zB + 0,15 zS + 0,10 zR4b + 0,15 zR4s + 0,15 pop_e1', productie='zelfde gewichten; w_pop 0,15 (config zonder w_pop, standaard via --pop)',
    pariteit='formule exact (0,0 in receipt en herbouw)', lek='ja: draagt 0,15 x pop_e1 (pop_e1 zelf door de naamregex geweerd)',
    herstel='bronpariteit-AUC vóór verpakken; pop_e1 bij nieuwe waarheid is nagebootst')
fam(['baseline'],
    familie='9 E5-combinatie', training='_e5 + BIO5-M1 (gewicht 0,28; kingdom_mask quantized-np-library)', productie='_e5_pre + _bm1 (bio5_w 0,28, zelfde kernel)',
    pariteit='gelijk (M1-term 2% van de rijen, -0,074 tot +0,210)', lek='zie _e5', herstel='geen')
fam(['prod'],
    familie='9 E5-combinatie', training='= baseline (frame heeft geen BIO5 M2/M3)', productie='baseline + M2/M3-delta (0,28)',
    pariteit='definitie verschilt (scheef)', lek='nee', herstel='contract: prod := baseline bij inferentie (actie H1)')

assert set(FAM) == set(B0), (set(B0) - set(FAM), set(FAM) - set(B0))
rows = [{'nr': i + 1, 'kolom': c, **FAM[c]} for i, c in enumerate(B0)]
out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('lineage_e5_69.csv')
with out.open('w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader(); w.writerows(rows)
md = ['| # | kolom | familie | pariteit training ↔ productie | lek via afleiding | herstel |', '|---|---|---|---|---|---|']
md += [f"| {r['nr']} | `{r['kolom']}` | {r['familie']} | {r['pariteit']} | {r['lek']} | {r['herstel']} |" for r in rows]
Path(str(out).replace('.csv', '_table.md')).write_text('\n'.join(md) + '\n')
print(len(rows), 'rijen ->', out)
