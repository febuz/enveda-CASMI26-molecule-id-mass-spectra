# Kruistoets: onze set V tegen tanakaai24's 790-moleculenset

Status 15-12-2026: **voorbereid, niet uitgevoerd.** Doel: nagaan of hun lokale set onze
eigen inzendingen in dezelfde volgorde zet als de privé-uitslag (zij: +0,962; wij op
set V: +0,944).

## Gedaan
- Hun `spectra.parquet` heeft hetzelfde schema als de wedstrijdtest (`ms2_mzs`,
  `ms2_normalized_intensities`, `adduct`, `precursor_mz`, ...): in principe drop-in.
- **Lekkaart.** Exacte InChIKey14-overlap tussen hun 790 antwoorden en
  - `train.parquet` (275.810 sleutels): **0** van 790;
  - onze `develuse/casmi26-extlib-v3` (MassBank 2026.11, GNPS-multiplex, MSnLib):
    **108 van 790 (13,7%)**, waarvan **107 van de 114** MassBank-2026.11-moleculen.
  Per molecuul: `tanakaai24_overlap_with_our_extlib.csv`. **Schone subset: 682.**
- Beperking: alleen exacte sleutelovereenkomst; verschillen in tautomeer-canonicalisatie
  kunnen overlap missen, dus 13,7% is een ondergrens.

## Waarom dit niet zomaar draait
Onze eindnotebooks (`dj_slag_v5_safe`, `riskon`) zijn geen losse scripts: `safe` heeft
**14 kernel-bronnen en 11 datasets** als keten. Op hun spectra draaien betekent die
keten opnieuw doorrekenen, per variant. Dat past niet in 26,6 uur Kaggle-GPU, in 30%
van de node2-GPU, en node2 heeft nu 6,5 GB vrij (norm: 20 GB).

## Opties
A. **Volledige keten per eindinzending** op de 682 schone moleculen. Eerlijkste toets
   van de eigenlijke vraag, maar niet haalbaar binnen het budget.
B. **Componenten** (bijv. E5-retrieval, CAS9-25m, FPNet) afzonderlijk op de 682. Toetst
   of hun set onze modelfamilies rangschikt als set V, niet of hij de privé-uitslag
   voorspelt. Goedkoper; haalbaarheid per component nog niet geverifieerd.
C. **Alleen rapporteren** wat nu vaststaat (hun claim nagerekend, lekkaart gemaakt) en
   de toets als open punt laten staan.

## Uitvoering (15-12-2026, na preregistratie f1816677)
- Gekozen: optie **A**. Substituut-dataset `develuse/casmi26-xtest-tanaka680` (privé, 680
  moleculen, 1.119 spectra, geen antwoorden).
- Patch per notebook = twee regels: `TEST = next(INPUT.rglob("xtest_test.parquet"))` en
  `_sample_sub_files = []` (volgorde dan uit het substituutbestand; het audit-bestand
  meldt `export_order_source: dedup_test_parquet`). Hashes in `xtest_manifest.json`.
- Trouw: de 15 codecellen van het lokale `safe/notebook.ipynb` zijn cel-voor-cel
  identiek aan het live Kaggle-notebook. De bytehash komt niet overeen met de in H135
  genoemde (395.476 byte) omdat de JSON-serialisatie verschilt; de code is gelijk.
- Scorer: `score_xtest.py`, gevalideerd op node2 (RDKit 2026.03.3): alle 680
  antwoordsleutels reproduceren en synthetische posities [1,2,25,0] komen exact terug.
- Kaggle staat maximaal 5 gelijktijdige CPU-sessies toe; V39cz wacht op een vrije plek.
- TB531 (GPU, andere structuur) volgt apart.
