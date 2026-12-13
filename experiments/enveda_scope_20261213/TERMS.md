# Enveda Therapeutics: wat doen zij werkelijk, en het harde scopefilter (zcode, 13-12-2026)

Opdracht eigenaar 13-12: "kijk in het jaarverslag wat er precies gaande is bij Enveda Therapeutics, Inc., poog alle
termen te vangen en te koppelen naar bestaande SMILES, en een harde filter op hetgeen zij niet doen (bijv. staalslak
en vanadium verbindingen)."

**Belangrijkste kanttekening vooraf: Enveda is private; er bestaat geen officieel jaarverslag.** De capture hieronder
is de feitelijke jaarronde: de hele site (via hun eigen `llms.txt`-index), de kernpersberichten 2024-2026 en het
platformblog. De waarde voor de wedstrijd: de verborgen test volgt het recept van hun eigen bibliotheek
(`enveda-np-examples`, 250 natuurstoffen op een timsTOF, hfst 110/119); het filter hieronder bewijst dat hun hele
eigen ruimte binnen één eenvoudige elementenregel valt.

## 1. Wat er bij Enveda gaande is (jaarronde 2024-2026)

* **Fase-groei naar klinisch:** 3 klinische assets over 4 indicaties, 6 IND-enabling, 17 development candidates
  (pipeline-pagina, dec. 2026).
  * **ENV-294** — eerst-in-klasse oraal small molecule, non-kinase, Dupi-like (dupilumab-achtig) profiel; fase 2a
    bij atopische dermatitis én astma; "pipeline-in-a-product".
  * **ENV-308** — eerst-in-klasse oraal hormoonmimetisch small molecule voor gewichtsbehoud na GLP-1; fase 1 positief
    (88 vrijwilligers, leptin-verlaging); **mimiek van Lac-Phe**, het pseudo-dipeptide-hormoon dat bij intensieve
    inspanning vrijkomt ("first pill designed from the chemistry of exercise", 18 aug. 2026).
  * **ENV-6946** — darm-gerichte orale TL1A+-route-remmer voor IBD, fase 1.
* **Platform PRISM** (Pretrained Representations Informed by Spectral Masking): foundation model getraind op
  **1,2 miljard kleine-molecuul-massaspectra**; daaromheen de "grootste doorzoekbare bibliotheek van plantenmoleculen",
  vertaal-AI (10.000 moleculen tegelijk) en een geautomatiseerd lab. Dit is exact de vorm van de wedstrijdopgave
  (MS/MS → structuur).
* **Geld (2024-2026):** $55M (06-2024) → $130M (11-2024) → $150M Serie D (09-2025, unicorn) → **$311M Serie E
  (23 sept. 2026, lead Catalio; waardering $2 mrd, WSJ)**. Besteding: drie klinische assets naar latere fasen,
  nieuwe klinische kandidaten in I&I en metabolisch, platformschaalvergroting.
* **Samenwerkingen:** Bill & Melinda Gates Foundation (tuberculose, malaria, anti-infectiva) en **Anthropic**
  (27 okt. 2026: Claude-workflows voor GMP-batchrecordreview, −89% doorlooptijd, en IND-concepten; intern "CDP").
* **Domeinen:** menselijke medicijnen (I&I, metabool, anti-infectie); toekomst: agriculture, nutrition,
  manufacturing. Biodiversiteitsbeleid volgens de Convention on Biological Diversity.
* **Terminologie-inventaris** (alle gevangen termen): PRISM, spectral masking, foundation model, mass spectra,
  plant molecules, natural samples, ethnobotany, artemisinins/malaria, Lac-Phe, GLP-1, leptin, lean muscle,
  TL1A+ pathway, dupilumab-like, atopic dermatitis, asthma, IBD, pan-endotype, pipeline-in-a-product,
  development candidate, IND, GMP batch records, CDP, access-and-benefit-sharing, Genome Valley Hyderabad,
  Boulder Colorado, Viswa Colluru (founder/CEO), David Healey et al. (PRISM-auteurs).

## 2. Koppeling naar bestaande SMILES

| term | koppeling |
|---|---|
| ENV-294 / ENV-308 / ENV-6946 | proprietair; **geen publieke SMILES** (alleen code, mechanisme, indicatie) |
| **Lac-Phe** (biologisch anker van ENV-308) | `C[C@@H](C(=O)N[C@@H](CC1=CC=CC=C1)C(=O)O)O`, InChIKey `IIRJJZHHNGABMQ-WPRPVWTQSA-N` (PubChem-bevestigd); **zit niet in de wedstrijdtrain** |
| **artemisinine** (hun malaria-blog, Gates-hoek) | `C[C@@H]1CC[C@H]2[C@H](C(=O)O[C@H]3[C@@]24[C@H]1CC[C@](O3)(OO4)C)C`, InChIKey `BLUAFEHZUWYNDE-NNWCWBAJSA-N`; niet in de wedstrijdtrain |
| dupilumab, TL1A, leptin | biologics/eiwitten — geen SMILES; profielankers, geen molecuulankers |
| **de eigen bibliotheken van de organisator** | `enveda-np-examples`: 251 SMILES in de wedstrijdtrain, **alle 251 binnen het filter**; `enveda-180`: 182.941 SMILES, **alle binnen het filter** — de host-bibliotheken zelf zijn de beste "term → SMILES"-koppeling die bestaat |

## 3. Het harde filter op wat zij niet doen

`enveda_scope_filter.py` — één regel, bewust hard:

* **geen koolstofatoom** → geweigerd: mineraal/industrieel materiaal. Dit vangt staalslak-achtige oxiden en
  silicaten (CaO, SiO₂, Fe₂O₃, Al₂O₃, MgO, CaSiO₃, …) en ook kleine anorganica als zwavelzuur en NO.
* **een element buiten {C, H, N, O, S, P, F, Cl, Br, I}** → geweigerd: alle metalen en metalloiden, dus ook
  **vanadium**, ijzer, titanium, silicium, boor, arseen, selenium, tin — inclusief elke organometaal- of
  metaalzoutvorm.

Toelichting bij de voorbeelden van de eigenaar: **vanadium komt in de hele wedstrijdtrainingsset nul keer voor**
(telling in `filter_report.json`); het filter zou het alsnog hard weigeren. Staalslak-constituenten zijn allemaal
koolstofloos en vallen onder de eerste regel. Arsenosugars en boraten die in publieke spectrabibliotheken (GNPS,
RIKEN, MassBank, MoNA, Pluskal) zitten, worden terecht geweigerd: die bibliotheken zijn breder dan Enveda's
plantenruimte.

## 4. Validatie over de wedstrijdtrainingsset (node2, train.parquet)

| bron (ingest_lib) | unieke SMILES | pass | reject |
|---|---:|---:|---:|
| **enveda-180** (interne bibliotheek Enveda) | 182.941 | 182.941 | **0** |
| **enveda-np-examples** (de recept van de test) | 251 | 251 | **0** |
| pluskal_ms2 | 46.825 | 46.783 | 42 |
| gnps | 46.367 | 46.316 | 51 |
| riken | 16.454 | 16.436 | 18 |
| mona | 11.711 | 11.697 | 14 |
| msdial | 9.417 | 9.410 | 7 |
| spectraverse | 9.643 | 9.641 | 2 |
| massbank | 9.400 | 9.384 | 16 |
| masaryk | 417 | 416 | 1 |
| drug_plus | 2.539 | 2.537 | 2 |
| **totaal uniek** | **335.965** | **335.812** | **153** |

De 153 weigeringen (boor 59, silicium 35, arseen 19, koolstofloos 19, selenium 14, tin 6) zitten uitsluitend in de
publieke referentiebibliotheken, niet in de bibliotheken van Enveda zelf. De validatie werkt twee kanten op: het
filter is streng genoeg om vreemde elementen te vangen, en **niet te streng voor één enkel molecuul van de
organisator**.

## 5. Gebruik

```python
from enveda_scope_filter import enveda_scope_ok
ok, reason = enveda_scope_ok("C[C@@H]1CC[C@H]2...")   # (True, 'pass') of (False, reden)
```

Of als CLI over een parquet-kolom: `python3 enveda_scope_filter.py <input.parquet> <smiles_kolom> [uit.json]`.
Gekwalificeerd gebruik: kandidaatgeneratie en -dedup richting de verborgen test mag het filter als harde poort
gebruiken; als soft prior is de plantenbias uit hfst 110/111 nog steeds rijker (taxonomie, NP-scores).

## 6. Beperkingen

* Enveda is private: geen gecontroleerd jaarverslag; de capture rust op hun eigen publicaties (zie
  `enveda_terms.json` → bronnen, allemaal geraadpleegd 13-12-2026; In-Veda magazineissue 01 bestaat maar blokkeert
  curl via Cloudflare — de index in llms.txt is wel gevangen).
* De structuurcodes ENV-294/308/6946 zijn proprietair; "SMILES-koppeling" kan daar alleen via de biologische
  ankers (Lac-Phe) en klassevoorbeelden (artemisinine).
* Het filter zegt niets over drug-likeness of plant-taxonomie — het is uitsluitend de harde buitenrand van hun
  chemische ruimte.
