V39ac v2: onafhankelijke bronreview
=================================

Besluit: NO_GO_EVIDENCE_PENDING. Geen uitspraak dat de architectuur niet kan
werken. Exacte bron: PR113 head d6ac23584e592770906a88ac93d0fd3350977ba9,
notebook b87b56677e53922e7488885aada9b353fbd393b57e5b7b105b54e6a17a6e4067.
Builder/indiener is Gemini; deze reviewer dient de notebook niet in.

P1. Meetbewijs wordt vooraf ingevuld
----------------------------------
build_v39ac_v2.py267-295 schrijft statusPASS,378182paren,maxerr0 en een
labelled_full_production_replay met placeholder=false als literals. De builder
leest op die plek geen gemeten pariteitsmatrix. Een mock_audit wordt daarna
gebruikt voor contract_pass=True (regels351-364). De onafhankelijke node2CPU-
audit reproduceert dit: het schema accepteert de synthetische waarden, maar
het resultaat is geen gemeten replay of vrijgave-GO.

Herstel: produceer het parent-stage-rapport uit de werkelijke exacte-versie-
output en een gehashte referentie. Scope is implementatie-overeenkomst, ook
wanneer het voorbeeldbestand wordt gebruikt. Claim daarvoor geen gelabelde
validatie. De nieuwe meettool compare() berekent paren, identiteitsverschillen,
ontbrekende waarden en fouten over alle numerieke referentiefeatures. Zeven
CPU-contracten PASS; de tool verzint geen ontbrekende assetbindings.

P1. Het genoemde cohortmanifest is een uitsluitingenlijst
-------------------------------------------------------
COHORT_MANIFEST_SHA0c1b5b28... bindt op node2 daadwerkelijk:
/home/knight2/casmi26/runs/fpnet_v7/out/fpnet_excluded_identities.json.
Dit is geen volledig manifest van de gelabelde replay met cohorten/splits.
De echte FRESHDEV-manifesthash is7f1b08dc... en R3-manifesthash ef6e4ee5....
De hashes zijn read-only opnieuw berekend. Leg de echte gebruikte panelen,
cohorttoewijzing en evaluatie vast; niet een hernoemde excludelijst.

P1. De combinatie heeft nog geen eigen geslaagde kwaliteitsbeslissing
-------------------------------------------------------------------
Regel305 schrijft preregistered_gate_pass=True, gemotiveerd met resultaten
van losse U-head/Atlas-componenten. De nieuwe combinatie is daarmee niet
gepaard gevalideerd. De eigen registratie noemt een toekomstige officiële
beslisgrens>=0.389; die kan vóór de officiële uitslag nog niet geslaagd zijn.
De oude V39z-officiële score0.383 is bovendien geen positieve bevestiging
boven V39s0.385. Dit bewijst niet dat de combinatie slechter zal zijn.

Herstel: echte combinatievalidatie, of een eerlijk als diagnostic_probe en
promotable=false gekwalificeerde officiële proef binnen de bestaande
owner-autorisatie en alle overige releasevoorwaarden. Geen fictieve vooraf
gewonnen gate. Een nieuw label alleen vervangt geen juiste bewijsclassificatie.

P2. De sidecar bewaart nog geen volledige query-viewprovenance
-----------------------------------------------------------
retention_sidecar.py43-46 kiest per molecule de eerste test-row. De uiteindelijke
sidecar bevat alleen diens adduct/instrument en schrijft geen collision-energy
weg. Een remoteCPU-fixture met twee views reproduceert:2 adducten->1,
2 instrumenten->1, geen CE-kolom. Originele kandidaat-SMILES blijven in de
fixture wel behouden. Dit sidecarprobleem beïnvloedt de huidige ranking niet,
maar beperkt de bedoelde latere features voor klasse2/3.

De helper noemt een gekopieerde cand_key metric_key zonder de namespace te
verifiëren. In een keto/enol-fixture met bron-InChIKey14 blijven2 gelabelde
metric_keys over waar de officiële canonicalisatie1 identiteit oplevert.
Dit bewijst geen fout in alle echte productiekeys; het bewijst dat de helper
zijn algemene metric-keyclaim niet afdwingt. Bewaar source_candidate_key en
official_metric_key afzonderlijk, plus alle originele views/row-ids.

Vervolguitvoering
-----------------
De exacte Kaggle-versie2 was RUNNING bij de onafhankelijke controle; geen
voltooide runtime-output is hier als gevalideerd gepresenteerd. Een begrensde,
read-only node2-worker wacht op COMPLETE en berekent daarna de pariteit op
het echte e5_dump.parquet. Hij doet geen GPU-run, herstart of submissie en
geeft geen automatische vrijgave. Assetbinding en beslisclassificatie blijven
aparte controles. Statussnapshot en code staan in
experiments/parent_stage_evidence_20261207; de snapshot is geen live bewijs.

Controle op het echte referentieformaat
--------------------------------------
De meettool heeft vervolgens de bestaande gehashte referentie met378182
kandidaatrĳen en71 numerieke features verwerkt. De identieke referentie geeft
nul fout; een geïnjecteerde afwijking van0.001 in precies één prod-waarde
wordt alsFAIL gedetecteerd. Dit is een integriteitscontrole van het
meetprogramma, niet de nog ontbrekende vergelijking met de nieuwe kandidaat.
Zie reference_format_check_report.json.
