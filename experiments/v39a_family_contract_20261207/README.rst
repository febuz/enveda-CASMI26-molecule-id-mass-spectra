V39a*: receptuurcorrectie en vrijgave
===================================

Eigenaar07-12, AgentBus1916: "Goed gevonden corrigeer dit nu voor alle v39a*
communiceer dit op de bus". Hoofdissue111. Dit betreft V39a en alle letter-
vervolgen V39aa,ab,ac,ad,ae,... inclusief toekomstige suffixen en kernels die
via hun model-label tot deze familie behoren.

De canonieke submit_own controleert nu, naast alle bestaande controles:

* een gehashte feature_recipe_contract.json naast de kandidaat-build;
* binding aan exact kernel/version/notebook_sha256;
* gelijke TRAIN- en runtime-receptuur, de echte volle incumbent en een vaste
  gehashte CSI-trainingsprior bij een nieuw daarop getraind model;
* gepaarde volledige productiereplay met numerieke/ontbrekende-waardepariteit,
  canonieke-identiteitssplits en cohortbronhash;
* een beslissing die geen kwaliteit of verborgen mengverhouding uit het
  voorbeeldtestbestand afleidt;
* geen hergebruik van de afgekeurde E1S-meta/gate-hashes17708097.../cf3a2cd2....

Ontbrekend, afwijkend of verouderd bewijs betekent weigeren vóór de
submission-API. Zowel dry-run als livepad zijn met de echte submit-main en
een volledig nep-API getest: oude controles slagen, nieuw contract ontbreekt,
API-submit-aanroepen blijven nul. Tests zijn functionele fixtures en geen
model- of Kagglekwaliteitsbewijs. Historische receipts blijven onaangetast.

Geen blinde wijziging van ongewijzigde ouders
--------------------------------------------
V39ab heeft volgens de bouwer geen nieuw geleerd onderdeel: hij behoudt de
V39s-stage en schrijft daarna een gelabelde diagnostische probe. De nieuwe
V39ac-UMS/Atlas-route gebruikt evenmin E1S. Die routes krijgen dus niet zomaar
de e5full-trainingsprior van E1S opgelegd.

Het expliciete mode=inherited_full_incumbent accepteert uitsluitend de gepinde
V39s-bron cec8cb82... met notebook0b50013f..., eventueel de beoordeelde
output-neutrale dump-patch11ba424e.... Het vereist onveranderde bron/asset-
binding, gepaarde numerieke parentstage-overeenkomst, dezelfde waargenomen
parentprior en runtime new_learned_meta_or_gate=false. Een nieuw E5/meta/gate-
model kan deze route niet gebruiken. Implementatie-overeenkomst op het
voorbeeldbestand is hier alleen bewijs van ongewijzigde implementatie,
nooit een kwaliteits- of verborgen-distributieclaim.

Contract voor builders
----------------------
Plaats de volledige JSON in de eigen kandidaatmap. build_manifest.json bevat::

  "feature_recipe_contract": {
    "path": "feature_recipe_contract.json",
    "sha256": "<SHA256 van de exacte contractbytes>"
  }

Het contract bevat schema_version=1, candidate={kernel,version,notebook_sha256},
purpose=model_candidate of diagnostic_probe, training_recipe en inference_recipe.
De receptuur bevat csi_prior={enabled,file_sha256,vector_sha256},
incumbent={kind:full_incumbent,source_sha256}, model_hashes en de volledige
input_features-lijst uit het getrainde model. Runtime bindt diezelfde lijst
via feature_recipe.feature_schema_sha256=recipe_digest(input_features).
recipe_sha256 is de SHA256 van de canonieke JSON van de receptuur:
json.dumps(recipe,sort_keys=True,separators=(',',':'),allow_nan=False).

submission_audit.json moet vanuit de daadwerkelijk uitgevoerde scorerstage
feature_recipe={recipe_sha256,incumbent_source_sha256} schrijven. Bij vaste
CSI-prior: csi_prior.status=loaded_fixed_training_prior met de echte file-
en vectorhash. Gebruik de geteste fixed_prior-loader uit PR109; pas alleen
recepten toe die overeenkomen met de echte TRAIN/OOF-inputs. Zelf een JSON
invullen is geen vervanging van bijpassende preprocessing/modeltraining.

feature_parity en decision_evidence zijn descriptors {path,sha256} van lokale
bewijs-JSONs, binnen dezelfde kandidaatmap. Pariteit bevat status=PASS,
scope=labelled_full_production_replay, placeholder=false, recipe_sha256,
cohort_manifest_sha256,pairs>0,missing_pairs=0,duplicate_pairs=0,
missing_value_mismatches=0,max_abs_error<=1e-6,features_checked en
canonical_identity_split=true. features_checked moet exact de volledige
input_features-lijst dekken; een gunstige subset volstaat niet. Gebruik de gepaarde checker uit PR109;
vergelijk niet alleen medianen of twee kopieën van hetzelfde proxypanel.

Beslisbewijs bevat recipe_sha256,cohort_manifest_sha256,protocol_sha256,
placeholder=false en uses_placeholder_mixture=false. Een modelkandidaat
vereist preregistered_gate_pass=true. Een expliciete diagnostische proef
vereist diagnostic_preregistered=true,promotable=false plus een PROBE-label
of runtime research_purpose=diagnostic_probe. Dat verleent geen promotie.

Voor de geërfde route bevat inherited_parent de gepinde kernel,notebookhash
en bronscript-hash. parent_stage_evidence bevat een gehashte parentreceipt:
status=PASS,scope=output_neutral_parent_stage,recipe_sha256,
parent_source_sha256,observed_driver_sha256,input_asset_bindings_unchanged=true,
paired_candidates>0,max_abs_score_error<=1e-6,missing_pairs=0,
missing_value_mismatches=0,parent_csi_prior. feature_parity mag naar diezelfde
parentreceipt wijzen. Runtime legt ook parent_source_sha256 en
new_learned_meta_or_gate=false vast. De beslissing blijft afzonderlijk nodig.

Toepassing
----------
Deze repositorywijziging corrigeert de centrale vrijgave voor alle suffixen.
Het betekent niet dat historische notebooks of alle bestaande gewichten
zijn hertraind. Varianten zonder passende receptuur/replay blijven geblokkeerd.
Zie inventory.json voor de feitelijk aangetroffen routes en bronstatus.
De gewone bron-, quota-, rol-, claim-, dedup- en uitvoercontroles blijven actief.


CI-status bij integratie
-----------------------
De CAS9-quarantainejob faalt op main6060b17 én op deze wijziging door exact
dezelfde21 actieve CAS9-paden. ci_baseline_comparison.json bindt de twee
GitHub-Actions-runs en de volledige padenlijst. Deze controle is niet
versoepeld of uitgeschakeld. De40 eigen contractcontroles zijn afzonderlijk
op node2CPU geslaagd; dat is geen kwaliteits- of live-submissievalidatie.
