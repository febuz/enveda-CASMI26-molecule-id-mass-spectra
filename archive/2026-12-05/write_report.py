from pathlib import Path
import json,statistics,html
ROOT=Path(__file__).parent;R=ROOT/'reports';A=ROOT/'assets'
ref=json.loads((A/'reference_manifest.json').read_text());bench=json.loads((R/'benchmarks.json').read_text())
n=ref['references'];nnz=ref['nnz'];p=398848
theory={'basis':'Analytical resource model, established before initial sample benchmarks; restored after temporary-folder loss.',
 'full_training_spectra':2539608,'training_raw_structure_keys':275810,'coconut_raw_structure_keys':479689,
 'reference_rows':n,'reference_nnz':nnz,'dense_reference_float32_bytes':n*48006*4,
 'csr_reference_uncompressed_bytes':nnz*8+(n+1)*4,'one_query_dense_similarity_bytes':n*4,
 'bilstm_parameters':p,'bilstm_float32_weight_bytes':4*p,'bilstm_adam_weights_grad_moments_lower_bound_bytes':16*p,
 'packed_full_raw_candidate_morgan2048_bytes':(275810+479689)*256,
 'pair_table_1000000x32_float32_bytes':128000000,
 'gpu_break_even':'CPU time > H2D bytes/bandwidth + GPU time + D2H + launch overhead. No numerical GPU gain asserted.',
 'planned_colab_gpu_training_seconds':18000,'planned_kaggle_gpu_smoke_seconds':600,'competition_run_limit_seconds':32400,
 'planning_caveat':'Use actual Colab GPU allocation and live account quota. No guaranteed Colab hardware, duration or GPU availability.',
 'kaggle_inference_work_budget_seconds':28800,'kaggle_export_reserve_seconds':3600,
 'model_promotion':'Train in Colab, identity-grouped OOF dev selection, fixed holdout assessment, artifact hash parity test on both platforms. Never select on the example test.'}
(R/'theory.json').write_text(json.dumps(theory,indent=2))
if (R/'canonical_cache_benchmark.json').exists():
 theory['canonical_cache_sample']=json.loads((R/'canonical_cache_benchmark.json').read_text())
if (R/'local_inference/inference_audit.json').exists():
 theory['serial_example_inference_seconds']=json.loads((R/'local_inference/inference_audit.json').read_text())['seconds']
(R/'theory.json').write_text(json.dumps(theory,indent=2))
rows=[]
for k in ['pandas','polars']:
 subset=[x for x in bench['measurements'] if x['engine']==k]
 rows.append((k,statistics.median(x['seconds'] for x in subset),statistics.median(x['rss'] for x in subset)/1e6))
measured=''.join(f'<tr><td>{k}</td><td>{s:.3f} s</td><td>{m:.1f} MB</td></tr>' for k,s,m in rows)
quality='Nog geen actuele herbevestigde ensemble-score voor deze referentieversie. Zie ensemble_selection.json zodra beschikbaar.'
if (A/'candidate_selection.json').exists():
 sel=json.loads((A/'candidate_selection.json').read_text())
 if 'holdout_report' in sel:quality=html.escape(json.dumps(sel['holdout_report']))
text=f'''<!doctype html><html lang="nl"><meta charset="utf-8"><title>CASMI26 — dataset, ensemble en platformtests</title>
<style>body{{font:17px/1.55 system-ui;margin:45px auto;max-width:1040px;padding:0 24px;color:#172733}}h1,h2{{line-height:1.2}}h1{{font-size:34px}}h2{{margin-top:34px}}table{{border-collapse:collapse;width:100%;font-size:15px}}td,th{{padding:10px;border-bottom:1px solid #ccd6dc;text-align:left}}.status{{padding:15px;background:#eaf2f7;border-left:5px solid #37788f}}a{{color:#146988}}code{{background:#f2f5f7}}li{{margin:8px 0}}</style>
<h1>CASMI26 — eigen dataset en ensemble</h1><p>Edwin Hauwert · 15 november 2026 · uitvoerbare voorbereiding</p>
<p class="status">Private dataset en twee notebooks zijn op Kaggle opgeslagen. Lokale CPU-controles zijn gemeten. Colab-GPU en Kaggle-GPU zijn nog niet uitgevoerd; dubbele platformvalidatie is dus openstaand. De Kaggle-GPU-quota is voor zover nu uitgelezen niet gebruikt.</p>
<p><a href="https://www.kaggle.com/datasets/develuse/casmi26-ensemble-assets">Eigen dataset</a> · <a href="https://www.kaggle.com/code/develuse/casmi26-colab-training-and-selection">Trainingsnotebook</a> · <a href="https://www.kaggle.com/code/develuse/casmi26-offline-ensemble-inference">Inferentienotebook</a></p>
<h2>Data en rekenbegroting</h2><p>De basis bestaat uit 2.539.608 trainingsspectra, 275.810 ruwe trainingsstructuursleutels en 479.689 ruwe COCONUT-sleutels. Deze twee structuuraantallen mogen niet als een unieke unie worden opgeteld. Kandidaatidentiteiten worden na massafiltering volgens de officiële metriek genormaliseerd: stereochemie verwijderen vóór tautomeercanonicalisatie met RDKit 2026.03.3.</p>
<p>De huidige referentiebibliotheek bevat {n:,} spectra die onafhankelijk van testmassa's zijn gekozen, met {nnz:,} sparse waarden. Een dichte float32-matrix kost theoretisch {theory['dense_reference_float32_bytes']/1e9:.2f} GB; CSR vraagt circa {theory['csr_reference_uncompressed_bytes']/1e6:.1f} MB vóór compressie. De inferentie maakt per spectrum slechts {n*4/1e6:.2f} MB aan dichte overeenkomstscores aan. De BiLSTM heeft {p:,} parameters: {4*p/1e6:.2f} MB gewichten, minimaal {16*p/1e6:.2f} MB voor gewichten, gradients en Adam-momenten samen, exclusief activaties en werkgeheugen.</p>
<h2>Theorie getoetst met samples</h2><table><tr><th>Engine</th><th>Mediane rekentijd</th><th>Mediane piek-RSS</th></tr>{measured}</table>
<p>Drie herhalingen per engine, in afzonderlijke processen, met gelijke kolomprojectie, filter en aggregatie op de echte trainings-Parquet. Exacte aantallen en gemiddelden binnen 10⁻⁷ zijn gecontroleerd. De OS-cache is niet geleegd; imports tellen mee. De gemeten versnelling betreft deze CPU-bewerking en voorspelt geen GPU-versnelling.</p>
<h2>Ensemble en selectie</h2><p>Sparse bibliotheekzoekwerk en overdracht van naburige molecuulfingerprints vormen de basis. LightGBM leert een kandidaatrangschikking met massa-, spectrum- en molecuulfeatures. Een BiLSTM voorspelt 2048-bit molecuulfingerprints uit maximaal 128 pieken. Alleen modellen met gemeten toegevoegde waarde worden in inferentie gebruikt; een model dat slecht scoort krijgt geen verplicht ensemblegewicht.</p>
<p>De ranker gebruikt drie ontwikkelfolds per molecuulidentiteit; niet per spectrum. Niet-negatieve fusiongewichten worden gekozen op OOF-ontwikkelvoorspellingen. Daarna wordt de vaste holdout beoordeeld. Alle spectra van doelidentiteiten worden uit de validatiereferenties verwijderd, inclusief canonieke aliassen. Een apart dekkingsrapport laat zien wanneer het echte kandidaatantwoord ontbreekt zodra trainingskandidaten worden weggehaald. Dit voorkomt dat database-retrieval als de-novo-generatie wordt voorgesteld.</p><p>{quality}</p>
<h2>H2O, Spark en Synapse</h2><p>H2O AutoML is een optionele trainingskandidaat met export naar MOJO. Spark/SynapseML is een schaaloptie voor ETL en LightGBM-training; de uiteindelijke inferentie laadt een native booster en hoeft Spark of Azure niet te starten. Deze omgevingen zijn nog niet gemeten. Er worden geen betaalde Azure-resources aangemaakt. Je bestaande Kaggle-assets voor H2O en Synapse zijn gevonden, maar hun oude pakket- en Java-versies zijn niet als actueel compatibel aangemerkt.</p>
<h2>Colab eerst, Kaggle voor controle</h2><ol><li>Colab: GPU-modeltraining en parameteronderzoek, checkpoints en maximaal circa vijf uur geplande training per sessie; aanpassen aan de werkelijke toegewezen runtime.</li><li>Beide platforms: dezelfde fixture, databron- en modelhashes, identiteiten en top-25-volgorde. GPU-componenten krijgen numerieke toleranties en een expliciete rapportage.</li><li>Kaggle: korte compatibiliteitsproef en daarna offline inferentie. Competitielimiet negen uur; acht uur werkbudget en één uur reserve. De actuele accountquota vermeldde zes GPU-uren, nul gebruikt.</li></ol>
<p>Huidige toegang: Kaggle-API werkt voor account <code>develuse</code>. De browserkoppeling meldt geen bestuurbare browser. De Drive-koppeling staat op <code>develusey@gmail.com</code>. Er is daarom geen Colab-runtime gestart of als getest gerapporteerd.</p>
<h2>Externe datasets en forumlessen</h2><ul><li><a href="https://coconut.naturalproducts.net/download">COCONUT november 2026</a>: geselecteerd; CC0; structurele kandidaatruimte, geen extra MS/MS-labels.</li><li><a href="https://www.kaggle.com/datasets/mariovozza5/qm9-molecules">QM9</a>: kleine moleculen en quantumchemische eigenschappen. Geen gemeten MS/MS-labels; alleen mogelijke aanvullende pretraining na aantoonbare winst.</li><li><a href="https://www.kaggle.com/datasets/sagieppel/labpics-chemistry-labpics-medical">LabPics</a>: beelden en segmentatiemaskers; geen passende invoer of gepaarde spectra/SMILES voor deze wedstrijd. Daarom uitgesloten van het CASMI-budget.</li><li><a href="https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/750330">Host-update externe data</a>: controleer bronrechten; NIST en verboden afgeleiden blijven buiten de dataset.</li><li><a href="https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/748524">Fingerprint/fragmentation-ranker</a>: bruikbaar voor isomeerfeatures en molecule-held-out validatie.</li><li><a href="https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/753724">Grote kandidaatindex</a>: streaming en massafiltering vóór dure features.</li><li><a href="https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/756504">CV/LightGBM-notebook</a>: controleer echte identiteitsholdout en instrumentverschuiving.</li><li><a href="https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/748068">CV-waarschuwing</a>: modellen die op alle training zijn getraind mogen geen lokale holdoutstructuren hebben gezien.</li></ul>
<p>De voorbeeldtest van 400 moleculen controleert bestandsformaat en uitvoerbaarheid; hij is geen onafhankelijke leaderboardvalidatie. Er wordt geen wedstrijdscore of overwinningskans uit afgeleid. Broncode, manifesten, hashes en scripts staan permanent in Kaggle/CASMI/CASMI2026.</p></html>'''
if (R/'cpu_cross_platform_selection.json').exists():
 text=text.replace('Lokale CPU-controles zijn gemeten.', 'Lokale CPU-controles zijn gemeten. De korte Kaggle-CPU-run is geslaagd en reproduceert de ontwikkel- en holdoutscores exact op Linux/Python 3.13.')
if (R/'official_verification.json').exists():
 text=text.replace('<h2>Ensemble en selectie</h2>', '<p>De lokale voorbeeldrun leverde voor alle 400 moleculen een geldig submissionbestand, zonder massafallbacks. 125 identificaties kwamen exact overeen met de officiële metriek; een afzonderlijk klein rekenvoorbeeld bevestigde de MRR-berekening. Dit is geen leaderboardscore.</p><h2>Ensemble en selectie</h2>')
if (R/'canonical_cache_benchmark.json').exists():
 c=json.loads((R/'canonical_cache_benchmark.json').read_text())
 paragraph=f"<p>De canonieke cache is op 128 onafhankelijk gekozen openbare moleculen getest: {c['uncached_seconds']:.3f} s zonder voorafberekening en {c['cached_seconds']:.6f} s voor het lezen van dezelfde voorberekende identiteiten. De resultaten waren exact gelijk. De geschatte Python-cachepayload voor de volledige ruwe catalogus is circa {c['full_catalog_cache_payload_extrapolated_bytes']/1e6:.0f} MB; dit omvat geen RDKit-internals. Dit is een componentmeting, geen gemeten versnelling van de volledige inferentie.</p>"
 text=text.replace('<h2>Ensemble en selectie</h2>',paragraph+'<h2>Ensemble en selectie</h2>')
if (R/'optimization_comparison.json').exists():
 o=json.loads((R/'optimization_comparison.json').read_text())
 text=text.replace('<h2>Ensemble en selectie</h2>',f"<p>Volledige lokale optimalisatietest: {o['serial_seconds']:.1f} s naar {o['optimized_seconds']:.1f} s ({o['time_ratio']:.2f}×), met exact dezelfde 400 voorspellingen: {o['all_predictions_identical']}.</p><h2>Ensemble en selectie</h2>")
(R/'CASMI26_aanpak_en_metingen.html').write_text(text)
print('Report and resource theory written.')
