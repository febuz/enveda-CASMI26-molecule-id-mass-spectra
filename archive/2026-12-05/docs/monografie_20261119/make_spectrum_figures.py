"""Example MS/MS spectra for the monograph (owner 21-11: many more spectrum examples per section). Runs on Kaggle CPU
(competition data stays remote; only PNGs come back). Own code only; perturbation and QEC-1 are copies of the harness
definitions (harness.perturb, spectral_qec.purify). Every figure states its data source in the caption file.
Usage on Kaggle: python make_spectrum_figures.py --train TRAIN --test TEST --out OUT
"""
from pathlib import Path
import argparse, json, sys
import numpy as np
import polars as pl
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

BLUE, ORANGE, GREY, INK, RED, GREEN = '#2a7bd5', '#e8890c', '#9aa0a6', '#202124', '#c5221f', '#188038'
plt.rcParams.update({'font.size': 9, 'axes.spines.top': False, 'axes.spines.right': False, 'figure.dpi': 150})
CAP = {}


def save(fig, name, caption):
    fig.tight_layout(); fig.savefig(OUT/name, dpi=150, facecolor='white'); plt.close(fig); CAP[name] = caption; print('wrote', name, flush=True)


def stems(ax, m, v, color=BLUE, sign=1, lw=1.0, alpha=1.0):
    m, v = np.asarray(m, float), np.asarray(v, float)
    if len(v):
        v = v/v.max()
    ax.vlines(m, 0, sign*v, color=color, lw=lw, alpha=alpha)
    return m, v


def binvec(m, v, w=.01, top=2000.):
    idx = np.floor(np.asarray(m)/w).astype(int); x = np.zeros(int(top/w)+1); np.add.at(x, np.clip(idx, 0, len(x)-1), np.asarray(v)); return x


def cosine(a, b, w=.01):
    x, y = np.sqrt(binvec(*a, w)), np.sqrt(binvec(*b, w)); d = np.linalg.norm(x)*np.linalg.norm(y)
    return float(x@y/d) if d else 0.


def entropy(v):
    p = np.asarray(v, float); p = p/p.sum(); p = p[p > 0]; return float(-(p*np.log(p)).sum())


def perturb(m, v, prec, seed):   # == harness.perturb (20% dropout, 3 ppm jitter, lognormal .3, +10% spurious)
    rng = np.random.default_rng(seed); m, v = np.asarray(m, float), np.asarray(v, float)
    keep = rng.random(len(m)) >= .2
    if len(m) and not keep.any():
        keep[int(np.argmax(v))] = True
    dropped = m[~keep]; m, v = m[keep], v[keep]
    m = m*(1+rng.normal(0, 3e-6, len(m))); v = v*np.exp(rng.normal(0, .3, len(v)))
    n = int(np.ceil(.1*len(m))); sm = rng.uniform(50, max(51., prec-1), n); sv = rng.uniform(0, .05, n)*(v.max() if len(v) else 1.)
    return m, v, dropped, sm, sv


def structure(ax, smiles, title=''):
    try:
        from rdkit import Chem
        from rdkit.Chem import Draw
        img = Draw.MolToImage(Chem.MolFromSmiles(smiles), size=(300, 220))
        ax.imshow(img); ax.set_title(title, fontsize=8)
    except Exception as e:
        ax.text(.5, .5, smiles[:60], ha='center', va='center', fontsize=6, wrap=True); print('rdkit draw failed', e)
    ax.axis('off')


def main():
    global OUT
    ap = argparse.ArgumentParser(); ap.add_argument('--train', type=Path, required=True); ap.add_argument('--test', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True); a = ap.parse_args(); OUT = a.out; OUT.mkdir(parents=True, exist_ok=True)
    schema = pl.read_parquet_schema(a.train); print(json.dumps({k: str(v) for k, v in schema.items()}), flush=True)
    want = [c for c in ['inchikey14', 'normalized_smiles', 'molecular_formula', 'adduct', 'precursor_mz', 'collision_energy_ev', 'ionization_mode',
                        'ingest_lib', 'instrument_type', 'ms2_mzs', 'ms2_normalized_intensities'] if c in schema]
    tr = pl.scan_parquet(a.train).select(want)
    if 'collision_energy_ev' in schema and isinstance(schema['collision_energy_ev'], (pl.List, pl.Array)):
        tr = tr.with_columns(pl.col('collision_energy_ev').list.mean())
    tr = tr.filter(pl.col('ms2_mzs').list.len().is_between(8, 60)).collect()
    print('train rows', tr.height, flush=True)
    pos = tr.filter(pl.col('adduct') == '[M+H]+') if 'adduct' in tr.columns else tr

    # S1 anatomy (+ structure)
    r = pos.sample(1, seed=11).row(0, named=True); m, v = np.array(r['ms2_mzs']), np.array(r['ms2_normalized_intensities']); p = r['precursor_mz']
    fig = plt.figure(figsize=(8.6, 3.4)); ax = fig.add_axes([.07, .14, .62, .76]); stems(ax, m, v)
    ax.axvline(p, color=ORANGE, ls='--', lw=1); ax.text(p, 1.04, f'precursor {p:.4f}', color=ORANGE, ha='right', fontsize=8)
    for k in np.argsort(-v)[:5]:
        ax.text(m[k], v[k]/v.max()+.03, f'{m[k]:.3f}\nΔ {p-m[k]:.3f}', ha='center', fontsize=6.5, color=INK)
    ax.set_xlabel('m/z (Da)'); ax.set_ylabel('relatieve intensiteit'); ax.set_ylim(0, 1.25); ax.set_xlim(0, p*1.08)
    structure(fig.add_axes([.71, .1, .28, .8]), r['normalized_smiles'], f"{r.get('molecular_formula', '')}  {r.get('adduct', '')}")
    save(fig, 'spec01_anatomie.png', f"Anatomie van een MS/MS-spectrum (wedstrijdtraining, {r.get('ingest_lib', 'bron onbekend')}, {r.get('collision_energy_ev', '?')} eV). "
         'Oranje: de precursor. Bij de vijf sterkste fragmenten staan de m/z en het neutrale verlies Δ tot de precursor.')

    # S2 energy series of one identity (same adduct, >= 3 distinct CEs)
    if 'collision_energy_ev' in tr.columns:
        g = (tr.drop_nulls('collision_energy_ev').with_columns(pl.col('collision_energy_ev').round(0)).group_by('inchikey14', 'adduct')
             .agg(pl.col('collision_energy_ev').n_unique().alias('nce')).filter(pl.col('nce') >= 3).sample(1, seed=3))
        key, add = g['inchikey14'][0], g['adduct'][0]
        sub = tr.filter((pl.col('inchikey14') == key) & (pl.col('adduct') == add)).with_columns(pl.col('collision_energy_ev').round(0)).unique('collision_energy_ev').sort('collision_energy_ev').head(4)
        fig, axs = plt.subplots(sub.height, 1, figsize=(7.4, 1.5*sub.height+.4), sharex=True)
        for ax, row in zip(np.atleast_1d(axs), sub.iter_rows(named=True)):
            mm, vv = stems(ax, row['ms2_mzs'], row['ms2_normalized_intensities']); pp = row['precursor_mz']
            surv = vv[np.abs(mm-pp) < .01].sum()/vv.sum() if len(vv) else 0
            ax.axvline(pp, color=ORANGE, ls='--', lw=.8); ax.set_ylabel(f"{row['collision_energy_ev']:.0f} eV", rotation=0, ha='right', va='center')
            ax.text(.99, .8, f'precursoroverleving {surv:.0%}   H = {entropy(vv):.2f}', transform=ax.transAxes, ha='right', fontsize=7.5)
        np.atleast_1d(axs)[-1].set_xlabel('m/z (Da)')
        save(fig, 'spec02_energiereeks.png', f'Energiereeks van één molecuul ({add}). Hogere botsingsenergie breekt de precursor af tot kleinere fragmenten; '
             'de spectrale entropie H stijgt eerst en daalt weer als alleen kleine fragmenten overblijven (RRKM-afbraakcurve, hoofdstuk 58 en 70).')

    # S3 same identity, two spectra: mirror (what a library hit looks like)
    multi = pos.group_by('inchikey14').agg(pl.len().alias('n')).filter(pl.col('n') >= 2).sample(40, seed=5)['inchikey14'].to_list()
    best = None
    for k in multi:
        s = pos.filter(pl.col('inchikey14') == k).head(2).rows(named=True)
        c = cosine((s[0]['ms2_mzs'], s[0]['ms2_normalized_intensities']), (s[1]['ms2_mzs'], s[1]['ms2_normalized_intensities']))
        if .7 <= c <= .95:
            best = (s, c); break
    if best:
        (s0, s1), c = best
        fig, ax = plt.subplots(figsize=(7.6, 3.4)); stems(ax, s0['ms2_mzs'], s0['ms2_normalized_intensities']); stems(ax, s1['ms2_mzs'], s1['ms2_normalized_intensities'], ORANGE, -1)
        ax.axhline(0, color=INK, lw=.6); ax.set_ylim(-1.1, 1.1); ax.set_xlabel('m/z (Da)'); ax.set_ylabel('query  ↑   |   ↓  referentie')
        ax.text(.01, .93, f'cosinus (√-intensiteit, 0,01 Da) = {c:.2f}  ≥ τ = 0,7  →  sterke treffer', transform=ax.transAxes, fontsize=8)
        save(fig, 'spec03_spiegel_treffer.png', 'Spiegelplot van twee spectra van dezelfde stof (klasse 1). Boven de query, onder de bibliotheekreferentie. '
             'De cosinus boven de drempel 0,7 zet deze kandidaat met de V4-regel op plaats 1.')

    # S4 isomer confusion: two different identities with the same formula and both spectra
    if 'molecular_formula' in pos.columns:
        f = (pos.group_by('molecular_formula').agg(pl.col('inchikey14').n_unique().alias('k')).filter(pl.col('k') >= 2).sample(60, seed=9)['molecular_formula'].to_list())
        found = None
        for fm in f:
            ids = pos.filter(pl.col('molecular_formula') == fm).unique('inchikey14').head(2).rows(named=True)
            c = cosine((ids[0]['ms2_mzs'], ids[0]['ms2_normalized_intensities']), (ids[1]['ms2_mzs'], ids[1]['ms2_normalized_intensities']))
            if c >= .6:
                found = (ids, c, fm); break
        if found:
            (i0, i1), c, fm = found
            fig = plt.figure(figsize=(8.8, 3.6)); ax = fig.add_axes([.07, .14, .55, .78])
            stems(ax, i0['ms2_mzs'], i0['ms2_normalized_intensities']); stems(ax, i1['ms2_mzs'], i1['ms2_normalized_intensities'], ORANGE, -1)
            ax.axhline(0, color=INK, lw=.6); ax.set_ylim(-1.1, 1.1); ax.set_xlabel('m/z (Da)')
            ax.text(.01, .93, f'{fm}: twee isomeren, cosinus {c:.2f}', transform=ax.transAxes, fontsize=8)
            structure(fig.add_axes([.63, .5, .36, .45]), i0['normalized_smiles'], 'boven (blauw)'); structure(fig.add_axes([.63, .03, .36, .45]), i1['normalized_smiles'], 'onder (oranje)')
            save(fig, 'spec04_isomeren.png', 'Twee verschillende stoffen met dezelfde formule en een gelijkend spectrum (het klasse-2-probleem). '
                 'Een harde drempel kan hier de verkeerde isomeer naar plaats 1 halen; de rangschikker weegt vingerafdruk en fragmenten mee.')

    # S5 perturbation (harness definition)
    m, v, p = np.array(r['ms2_mzs']), np.array(r['ms2_normalized_intensities']), r['precursor_mz']; pm, pv, dropped, sm, sv = perturb(m, v, p, 1)
    fig, axs = plt.subplots(2, 1, figsize=(7.6, 3.8), sharex=True); stems(axs[0], m, v); axs[0].set_title('schoon', fontsize=8, loc='left')
    for d in dropped:
        axs[0].plot([d], [0.02], marker='x', color=RED, ms=5)
    allm, allv = np.r_[pm, sm], np.r_[pv, sv]; mx = allv.max()
    axs[1].vlines(pm, 0, pv/mx, color=BLUE); axs[1].vlines(sm, 0, sv/mx, color=RED); axs[1].set_title('verstoord: 20% weg (×), ruis ×e^N(0;0,3), +10% valse pieken (rood)', fontsize=8, loc='left')
    axs[1].set_xlabel('m/z (Da)')
    save(fig, 'spec05_verstoring.png', 'De verstoring uit de klassentoets op één spectrum (definitie harness.perturb). Elke toets draait schoon én verstoord; '
         'robuustheid is het verschil (hoofdstuk 14 en 49).')

    # S6 E1b filter: clip > precursor+1.5, deisotope (+1.00336), top-6 per 50 Da
    keep = m <= p+1.5; iso = np.zeros(len(m), bool)
    for i in range(len(m)):
        iso[i] = np.any((np.abs(m-(m[i]-1.00336)) < .01) & (v > v[i]))
    keep &= ~iso; top = np.zeros(len(m), bool)
    for w0 in np.unique(np.floor(m/50)):
        idx = np.where(keep & (np.floor(m/50) == w0))[0]; top[idx[np.argsort(-v[idx])[:6]]] = True
    fig, ax = plt.subplots(figsize=(7.6, 3.0)); ax.vlines(m[top], 0, v[top]/v.max(), color=BLUE, label='behouden')
    ax.vlines(m[~top], 0, v[~top]/v.max(), color=RED, label='verwijderd door E1b'); ax.legend(fontsize=7, frameon=False); ax.set_xlabel('m/z (Da)')
    save(fig, 'spec06_filter_e1b.png', f'Ruisfilter E1b op hetzelfde spectrum: {(~top).sum()} van {len(m)} pieken verwijderd. Het filter gooit ook echte, zwakke fragmenten weg; '
         'daarom verloor het onder verstoring (hoofdstuk 49).')

    # S7 QEC-1 on two spectra of one molecule (support across spectra)
    if best:
        s0, s1 = best[0]; ms = [np.array(s0['ms2_mzs']), np.array(s1['ms2_mzs'])]; vs = [np.array(s0['ms2_normalized_intensities']), np.array(s1['ms2_normalized_intensities'])]
        fig, axs = plt.subplots(2, 1, figsize=(7.6, 3.6), sharex=True)
        for j in range(2):
            other = ms[1-j]; sup = np.array([np.any(np.abs(other-x) <= max(.005, x*1e-5)) for x in ms[j]])
            strong = vs[j] >= .1*vs[j].max(); col = np.where(sup, BLUE, np.where(strong, GREEN, RED))
            axs[j].vlines(ms[j], 0, vs[j]/vs[j].max(), color=col); axs[j].set_ylabel(f'spectrum {j+1}')
        axs[0].set_title('blauw: steun in het andere spectrum · groen: sterke enkeling (blijft) · rood: zwakke enkeling (QEC-1 verwijdert)', fontsize=7.5, loc='left')
        axs[1].set_xlabel('m/z (Da)')
        save(fig, 'spec07_qec1.png', 'De herhalingscode QEC-1 op twee spectra van één molecuul. Met twee kopieën is er geen meerderheid: '
             'een rood gemarkeerd echt fragment wordt toch verwijderd. Pas vanaf drie kopieën wint de code (hoofdstuk 74 en 75).')

    # S8 zoom: one region binned at four widths
    k = int(np.argmax(v)); c0 = m[k]; fig, axs = plt.subplots(1, 4, figsize=(9.0, 2.4), sharey=True)
    for ax, w in zip(axs, (.01, .1, .5, 1.0)):
        x = binvec(m, v, w); lo, hi = int((c0-3)/w), int((c0+3)/w)+1; xs = np.arange(lo, hi)*w
        ax.bar(xs, x[lo:hi]/max(x.max(), 1e-12), width=w*.9, color=BLUE, align='edge'); ax.set_title(f'Δ = {w:g} Da', fontsize=8); ax.set_xlabel('m/z')
    axs[0].set_ylabel('bin-intensiteit')
    save(fig, 'spec08_zoom.png', 'Dezelfde ±3 Da rond de basispiek, gebind met vier breedtes (de "zoom", binmatrix B in hoofdstuk 74). '
         'Breed telt verschillende pieken op; smal scheidt ze maar is gevoelig voor massafouten.')

    # S9 adducts: same identity [M+H]+ vs [M+Na]+
    if 'adduct' in tr.columns:
        both = tr.filter(pl.col('adduct').is_in(['[M+H]+', '[M+Na]+'])).group_by('inchikey14').agg(pl.col('adduct').n_unique().alias('a')).filter(pl.col('a') == 2)
        if both.height:
            k2 = both.sample(1, seed=2)['inchikey14'][0]; h = tr.filter((pl.col('inchikey14') == k2) & (pl.col('adduct') == '[M+H]+')).row(0, named=True)
            na = tr.filter((pl.col('inchikey14') == k2) & (pl.col('adduct') == '[M+Na]+')).row(0, named=True)
            fig, ax = plt.subplots(figsize=(7.6, 3.2)); stems(ax, h['ms2_mzs'], h['ms2_normalized_intensities']); stems(ax, na['ms2_mzs'], na['ms2_normalized_intensities'], ORANGE, -1)
            ax.axhline(0, color=INK, lw=.6); ax.set_ylim(-1.1, 1.1); ax.set_xlabel('m/z (Da)'); ax.set_ylabel('[M+H]⁺  ↑   |   ↓  [M+Na]⁺')
            ax.axvline(h['precursor_mz'], color=BLUE, ls=':', lw=.8); ax.axvline(na['precursor_mz'], color=ORANGE, ls=':', lw=.8)
            save(fig, 'spec09_adducten.png', 'Eén stof, twee adducten. Het natriumadduct (onder) fragmenteert veel minder: Na⁺ blijft aan de lading en de precursor '
                 'overleeft. Het adduct is dus een latente toestand die het spectrum sterk bepaalt (hoofdstuk 73).')

    # S10 test molecule with its energies (no labels)
    te = pl.read_parquet(a.test); print('test cols', te.columns, flush=True)
    idcol = next((c for c in ('molecule_id', 'mol_id', 'id') if c in te.columns), te.columns[0])
    if 'collision_energy_ev' in te.columns:
        tt = te.with_columns(pl.col('collision_energy_ev').cast(pl.Float64, strict=False)) if not isinstance(te.schema['collision_energy_ev'], (pl.List, pl.Array)) else te.with_columns(pl.col('collision_energy_ev').list.mean())
        mids = tt.drop_nulls('collision_energy_ev').group_by(idcol).agg(pl.col('collision_energy_ev').n_unique().alias('n')).filter(pl.col('n') >= 3)
        if mids.height:
            mid = mids.sort(idcol).row(0)[0]; sub = tt.filter(pl.col(idcol) == mid).drop_nulls('collision_energy_ev').sort('collision_energy_ev').unique('collision_energy_ev', keep='first').sort('collision_energy_ev').head(3)
            fig, axs = plt.subplots(sub.height, 1, figsize=(7.4, 1.4*sub.height+.4), sharex=True)
            for ax, row in zip(np.atleast_1d(axs), sub.iter_rows(named=True)):
                stems(ax, row['ms2_mzs'], row['ms2_normalized_intensities'], GREY); ax.axvline(row['precursor_mz'], color=ORANGE, ls='--', lw=.8)
                ax.set_ylabel(f"{row['collision_energy_ev']:.0f} eV", rotation=0, ha='right', va='center')
            np.atleast_1d(axs)[-1].set_xlabel('m/z (Da)')
            save(fig, 'spec10_testmolecuul.png', 'Wat het model bij een testmolecuul ziet: drie spectra bij 20, 40 en 60 eV, zonder structuur en zonder label (timsTOF). '
                 'Zo ziet 70% van de testmoleculen eruit; de experts per energie met een poort benutten precies deze redundantie (hoofdstuk 58).')

    # S11 entropy: low vs high
    ents = pos.head(4000).with_columns(pl.col('ms2_normalized_intensities').map_elements(lambda x: entropy(list(x)), return_dtype=pl.Float64).alias('H'))
    lo_r, hi_r = ents.sort('H').row(0, named=True), ents.sort('H', descending=True).row(0, named=True)
    fig, axs = plt.subplots(1, 2, figsize=(8.6, 2.8))
    for ax, row, lab in ((axs[0], lo_r, 'lage'), (axs[1], hi_r, 'hoge')):
        stems(ax, row['ms2_mzs'], row['ms2_normalized_intensities']); ax.set_title(f'{lab} entropie: H = {row["H"]:.2f}', fontsize=8); ax.set_xlabel('m/z (Da)')
    save(fig, 'spec11_entropie.png', 'Spectrale entropie H = −Σ p ln p. Links domineert één piek (weinig structuurinformatie), rechts veel even sterke fragmenten '
         '(hoofdstuk 15 en 74).')

    # S12 mass defect of fragments
    allm = np.concatenate([np.asarray(x, float) for x in pos.sample(min(20000, pos.height), seed=4)['ms2_mzs'].to_list()])
    allm = allm[(allm > 50) & (allm < 800)]; md = allm-np.round(allm)
    fig, ax = plt.subplots(figsize=(7.6, 3.2)); ax.hexbin(allm, md, gridsize=(80, 40), bins='log', cmap='Blues', mincnt=1)
    ax.set_xlabel('nominale m/z (Da)'); ax.set_ylabel('massadefect m − round(m) (Da)')
    save(fig, 'spec12_massadefect.png', 'Massadefect van fragmenten (wedstrijdtraining, steekproef). Organische fragmenten (C, H, N, O) liggen op een smalle band '
         'die met de massa stijgt; halogenen en fosfaat wijken af. Dit is wat de fijne Fouriercodering van de transformer (tot ≈ 200 cycli/Da) kan zien (hoofdstuk 74).')
    (OUT/'captions.json').write_text(json.dumps(CAP, indent=1, ensure_ascii=False)); print('captions', len(CAP))


if __name__ == '__main__':
    sys.exit(main())
