# Voorregistratie CAS9 extra-data dosisproef (Claude, 2-12-2026, vóór de training)

**Vraag.** Verbetert CAS9 out-of-sample als het met dezelfde recept als C0 wordt getraind op méér identiteiten (publieke spectra van nieuwe moleculen), en groeit de winst mee met de hoeveelheid? Eigenaar 1-12: data-uitbreiding met proportionele winst, gericht op klasse 3.

**Data.** `src/build_cas9_extra.py`:
- GNPS ALL_GNPS_NO_PROPOGATED (CC0-deposito's) + MassSpecGym (MIT-compilatie).
- Uitgesloten: GNPS-bibliotheken met NIST, HMDB, MASSBANK, MONA, RESPECT, MMV, NC of DRUGS-OF-ABUSE in de naam.
- Alleen **nieuwe identiteiten**: niet in de competitietrainingsset, niet in de 3.110 FPNet-uitsluitingen, niet in FRESHDEV/NP-DEV/BLIND, en geen fpval-hash 0–2. Daardoor blijven dev_sel en blind exact gelijk aan C0.
- Dosis p: identiteit zit erin als h64(key+'dose') % 100 < p. De sets zijn genest.
- Manifest met sha256 per bestand: `research_ext/cas9_extra/manifest.json`.

**Bijstelling vóór training (2-12, 01:05).** Alleen GNPS-NO_PROPOGATED + MassSpecGym leverde maar 1.362 nieuwe identiteiten op (990.452 van 994.471 records zaten al in train; archief `cas9_extra/archive_noprop_only_20261202`). Daarom zijn de afzonderlijke GNPS-bibliotheken toegevoegd: MULTIPLEX-SYNTHESIS-FILTERED 1–4 (CC0; annotaties uit het syntheseontwerp, kwaliteitskanttekening), CONJUGATED-METABOLOME, UM-NPDC, XANTHONES, PYRROLIZIDINE, PRESTWICK-PHYTOCHEM, FAULKNER, REFRAME, XENORHABDUS, AASDB, ECRFS, lipidenbibliotheken. Download-manifest met sha256: `eds1/casmi26_data/gnps_extra/MANIFEST.txt`. De beslisregel is ongewijzigd. Er was op dat moment nog geen arm getraind of geëvalueerd.

**Armen.** D100 (A6000), D50 en daarna D25 (A5000). Recept identiek aan C0: start vanuit cas9_30M_ep80 'last', 6 epochs, LR ×0,3, EMA 0,9995, geen mining/listwise/regularisatie.

**Beslisregel (vooraf).** Arm Dp wint van C0 als:
- het gemiddelde CAS9-solo MRR@25-verschil over FRESHDEV, NP-DEV en BLIND **≥ +0,005** is, en
- geen enkele set **meer dan 0,01** verliest.

dev_sel wordt alleen gerapporteerd. Daarnaast wordt de dosis-responscurve gerapporteerd. Script: `src/dose_report.py`, uitvoer `logs/cas9_dose_report.json`.

**Lange armen (toegevoegd 2-12 ~01:30, vóór enige uitkomst).** Na de dosisarmen draaien L100 (D100-data, 20 epochs, A6000) en L0 (alleen de basistrainingsset, 20 epochs, A5000) als gelijkwaardig paar. Daarvoor geldt dezelfde regel: L100 wint van L0 als het gemiddelde OOS-verschil ≥ +0,005 is en geen set meer dan 0,01 verliest.

**Data-uitkomst van de bouw.** 81.676 nieuwe identiteiten met 218.155 spectra (D25: 20.587 identiteiten).

**Kanttekening.** MassSpecGym overlapt sterk met FRESHDEV en NP-DEV. Die identiteiten zijn hier volledig uitgesloten. Er is geen inzending of export zonder aparte poort en akkoord.

---

## Wijziging 2-12 ~17:15 (na de D50/D100-uitkomst, vóór enige soup-uitkomst)

**Dosisuitkomst (CAS9-solo MRR@25, verschil met C0; FRESHDEV / NP-DEV / BLIND / gemiddelde):**
- D50: −0,0184 / −0,0175 / +0,0046 / **−0,0104**
- D100: −0,0295 / −0,0192 / −0,0039 / **−0,0175**
- Beide armen halen de regel niet (gemiddelde < +0,005). De schade groeit met de dosis. D25 loopt nog en sluit de curve.

**Oorzaak (F, uit het manifest):** 211.000 van de 218.000 extra rijen (97%) komen uit GNPS-MULTIPLEX-SYNTHESIS (labels uit het syntheseontwerp, niet geverifieerd) en 99,7% is Orbitrap. Het timsTOF-aandeel van de training zakt van 48% (C0) naar 44% (D100). Geverifieerde bibliotheken leveren samen ongeveer 6.000 rijen. Meer data uit deze bronnen wordt daarom **niet** gedownload.

**Geannuleerd, vóór enige uitkomst:** de lange armen L100 en L0 (20 epochs). Reden: de dosisuitkomst geeft geen steun meer aan 20 extra epochs op deze data. De arm L100 had de D100-data.

**Nieuwe lijn: gewichtsmiddeling (geen training, WiSE-FT/model soup).** Referentie is `base` (cas9_30M_ep80), want base ligt +0,004 boven C0 op de OOS-sets (FRESHDEV +0,020, NP-DEV −0,010 ten opzichte van C0).
- Kandidaten, vooraf vastgelegd: lineaire mix α·C0 + (1−α)·base met α ∈ {0,25; 0,5; 0,75} en één uniforme soup van base, C0, A1 en A2.
- A3 en alle D-armen zijn vooraf uitgesloten: A3 heeft een ander doel (clip-loss 0,66 tegen 0,02) en de D-armen zijn getraind op de data die het OOS-resultaat verslechterde.
- Controle: een soup met 100% base moet de base-getallen reproduceren.
- Regel: een kandidaat wint van base als het gemiddelde OOS-verschil ≥ +0,005 is, geen set meer dan 0,01 verliest, en bij de lineaire mix minstens één aangrenzend punt op het pad (α ± 0,25, waarbij α = 0 de base zelf is) ook een positief gemiddeld verschil heeft. Het mag dus geen enkele piek zijn.
- Selectierisico: er zijn 4 kandidaten op dezelfde drie sets. Een winnaar telt als hypothese; bevestiging komt uit een verse hold-out of uit BLIND apart.
- dev_sel is geen selectiecriterium (A3: hoogste dev_sel, slechtste NP-DEV).
- Geen export en geen inzending zonder akkoord van de eigenaar.

### Uitkomst gewichtsmiddeling (2-12, 17:55; verschil met base, CAS9-solo MRR@25)
Controle: de soup met 100% base reproduceert base exact (verschil 0,000000 op alle drie de sets).

| Kandidaat | FRESHDEV | NP-DEV | BLIND | gemiddeld | slechtste |
|---|---:|---:|---:|---:|---:|
| 25% C0 | −0,0061 | +0,0028 | +0,0045 | +0,0004 | −0,0061 |
| 50% C0 | −0,0008 | +0,0066 | +0,0036 | +0,0031 | −0,0008 |
| 75% C0 | −0,0092 | +0,0100 | +0,0025 | +0,0011 | −0,0092 |
| uniform (base, C0, A1, A2) | −0,0063 | +0,0091 | +0,0064 | +0,0031 | −0,0063 |
| C0 zelf | −0,0204 | +0,0098 | −0,0016 | −0,0041 | −0,0204 |

**Verdict: geen winnaar.** Het hoogste gemiddelde is +0,0031 (drempel +0,005). De mixen ruilen winst tussen sets en voegen weinig toe; de verschillen liggen binnen de meetruis van deze sets. Er is geen kandidaat voor export.

---

## Arm A4: A2-recept + L2-SP-anker (2-12 ~18:30, vóór enige uitkomst; eigenaar: kies de regularisatie-arm met de beste OOS-voorspelkracht)

**Keuze (F):** A2 (mined harde blokken + listwise 0,3) is de beste bestaande arm op OOS (verschil met C0 gemiddeld +0,0020, geen set slechter dan −0,0004); A1 (−0,0024) en A3 (−0,0091) zijn slechter. De mix-uitkomst laat zien dat C0 (ver afgedreven van het startpunt) FRESHDEV verliest. De regularisatie die daarbij past is een straf op het afdrijven.

**Arm A4:** exact het A2-recept (EMA 0,9995, LR ×0,3, 6 epochs, uit dezelfde startgewichten) plus `λ · Σ(θ − θ_start)²` over alle parameters, λ = 1e-5 (CAS9_ANCHOR). λ is vooraf gekozen: bij het afdrijven van C0 (‖θ−θ_base‖² ≈ 2275) is de straf ongeveer 0,02, vergelijkbaar met de clip-loss. Er is niet op de OOS-sets gestemd en er komt geen tweede λ.

**Regel:** A4 wint van base als het gemiddelde OOS-verschil (CAS9-solo MRR@25, FRESHDEV / NP-DEV / BLIND) ≥ +0,005 is en geen set meer dan 0,01 slechter is. Daarnaast wordt het verschil met A2 gerapporteerd (het anker moet iets toevoegen). dev_sel wordt gerapporteerd, niet gebruikt. Eén kandidaat op drie sets, dus geen selectierisico; wel enkele run (geen seedherhaling).
Geen export en geen inzending zonder akkoord.

---

## Arm AD: trainen op de adducttypen van de test (2-12 ~19:30, vóór enige uitkomst; eigenaar: domeininbakening, gasfase-ion terugrekenen naar het neutrale molecuul)

**Aanleiding (F):** de test bevat alleen [M+H]+ (79,1%), [M-H]- (15,9%), [M+CH2O2-H]- (2,6%), [M+Na]+ (1,8%), [M+NH4]+, [M+K]+ en [M+Cl]-. In de training is 15,3% van de rijen (388.137 van 2.539.608) van een type dat in de test niet voorkomt, vooral dimeren: [2M+Na]+ 190.033, [2M+H]+ 92.041, [2M-H]- 56.172. Slechts 6.342 van 275.810 identiteiten (2,3%) hebben geen enkel spectrum van een testtype.

**Arm AD:** het C0-recept (EMA 0,9995, LR ×0,3, 6 epochs, dezelfde startgewichten, geen mining of listwise) op een trainingsset met alleen de zeven testadducttypen. Bestand: `research_ext/cas9_extra/train_adduct_matched.parquet` (2.151.471 rijen, sha256 962754f4…4376), identiteiten en volgorde ongewijzigd, rijen met andere adducten verwijderd. Uitsluitingen (3.110 identiteiten) en dev/blind-splitsing zijn identiek aan C0. dev_sel is niet vergelijkbaar (andere rijen) en wordt alleen gerapporteerd.

**Regel (vooraf):** AD wint van C0 als het gemiddelde CAS9-solo MRR@25-verschil over FRESHDEV, NP-DEV en BLIND ≥ +0,005 is en geen set meer dan 0,01 slechter is. Het verschil met base wordt gerapporteerd. Eén run, geen herhaling; een verschil rond 0,005 is op de kleine sets niet van steekproefruis te scheiden (zie het ruisvoorbehoud in het CAS9-hoofdstuk). Geen export of inzending zonder akkoord van de eigenaar.

---

## Domeininbakening: kader en uitkomst stap 1 (2-12 ~19:50; eigenaar: het kandidaatdomein verkleinen zonder de waarheid te verliezen)

**Drie inbakeningen, één maat.** (1) Eindig domein: de kandidaten volgen uit de precursor en het adduct; dekking van de waarheid in de pools is 99,0% (FRESHDEV 294/297), 98,8% (NP-DEV 320/324) en 99,4% (BLIND 1.988/2.000). De beperking is dus de rangorde, niet de dekking. (2) Natuurlijk of synthetisch stabiel (RDKit: sanitisatie, element- en stabiliteitscontrole, SA-score, NP-likeness). (3) Gasfase-ion terugrekenen naar het neutrale molecuul: in de test is het adduct bekend ([M+H]+ 79,1%, [M-H]- 15,9%), de neutrale massa volgt uit precursor min adduct; de trainingsdata bevat 15,3% rijen met adducten die in de test niet voorkomen (arm AD, hierboven).

**Poort stap 2 (model-vrij, vóór CAS9-tests):** toegestane elementen (aanwezig bij ≥0,05% van de trainidentiteiten) en drempels (SA ≤ q-kwantiel óf NP ≥ (1−q)-kwantiel) zijn uitsluitend op een steekproef van 30.000 trainidentiteiten vastgezet, nooit op de testsets. Gemeten op de L350-F-pools (`src/domain_filter_probe.py`, `logs/domain_filter_probe.json`):

| q (drempel op train) | train-identiteiten die passeren | waarheid behouden (FRESHDEV / NP-DEV / BLIND) | kandidaten verwijderd (idem) | RAW-MRR@25 verschil (idem) |
|---|---:|---|---|---|
| 0,99 | 99,96% | 100% / 100% / 100% | 1,1% / 1,0% / 0,2% | 0 / 0 / 0 |
| 0,90 | 99,96% | 100% / 100% / 100% | 1,1% / 1,0% / 0,2% | 0 / 0 / 0 |
| 0,80 | 99,63% | 100% / 100% / 99,6% | 1,1% / 1,0% / 0,3% | +0,0001 / 0 / −0,0015 |
| 0,70 | 97,52% | 100% / 100% / 96,9% | 1,3% / 1,1% / 1,4% | +0,0001 / 0 / −0,0131 |

**Uitkomst:** het filter verwijdert in elke stand slechts 0,2 tot 1,4% van de kandidaten en verbetert de rangschikking niet. Bij de strengste stand verliest BLIND 3,1% van de waarheid en daalt de RAW-MRR met 0,0131. De PubChem-kandidaten zijn al realistisch (de voorfilter-top-300), dus "natuurlijk óf synthetisch haalbaar" scheidt ze niet van de echte moleculen. **Besluit: als harde uitsluiting is dit geen hefboom; geen CAS9-test.** Een zachte prior (SA en NP als kenmerken in de rangschikker) blijft een open, niet-geteste optie (H).
Beperking: het filter is na het voorfilter gemeten; vóór het voorfilter, op het volledige kandidaatuniversum, is niet gemeten.

---

## Arm GROK: grokking-regime (2-12 ~20:30, vóór enige uitkomst; eigenaar: "poog transfer learning op grok", gekozen betekenis: grokking-regime)

**Bron en voorbehoud (L):** Power, Burda, Edwards, Babuschkin, Misra, *Grokking: Generalization Beyond Overfitting on Small Algorithmic Datasets*, arXiv:2201.02177 (2022; alleen de abstract gelezen). Het verschijnsel is beschreven voor kleine transformers op algoritmische datasets (modulaire rekenkunde), waar de validatieprestatie lang na het overfitten ineens stijgt, met sterke regularisatie zoals weight decay als begunstigende factor. Er is geen aanwijzing dat het optreedt bij een groot, ruizig, echt dataset als de onze (H). De verwachting is daarom laag; dit is een gecontroleerde proef, geen aanbeveling.

**Arm GROK:** C0-recept (zelfde startgewichten uit `cas9_30M_ep80` 'last', LR ×0,3, EMA 0,9995, geen mining of listwise, basis-trainingsset) met twee wijzigingen: **gewichtsverval 1,0** (AdamW, losgekoppeld van de gradiënt; C0 gebruikt 0,05) en **20 epochs**. EMA-gewichten worden na elk epoch opgeslagen (`cas9_ep<k>_ema.pt`) zodat het traject achteraf te meten is.

**Meting en regel (vooraf):** OOS-pooltests (CAS9-solo MRR@25, FRESHDEV / NP-DEV / BLIND, per-query-rangen niet beschikbaar) op epoch 5, 10, 15 en op het eindmodel (epoch 20). **De beslisregel geldt alleen voor het eindmodel** (geen keuze van het beste epoch, om selectie te vermijden): GROK wint van base als het gemiddelde verschil ≥ +0,005 is en geen set meer dan 0,01 slechter is. De tussenliggende epochs worden alleen gerapporteerd (trajectvorm). Grokking zou zichtbaar zijn als een late stijging naar epoch 15–20 na een eerdere dip; één enkel epoch met winst telt niet als bewijs.

**Operationele afbreekconditie (gewichtsverval 1,0 kan het model laten instorten):** stop de run als de dev_sel na epoch 3 onder 0,65 ligt of als de clip-loss divergeert (verdubbelt ten opzichte van epoch 1). Dat is een veiligheidsstop op de GPU-tijd en geen uitkomst; een afgebroken run telt als "gefaald, niet gegrokt" en wordt zo gerapporteerd.

Geen export of inzending zonder akkoord van de eigenaar. Planning: start na de A4-pooltest op GPU0, ongeveer 12 uur, uitkomst morgenmiddag.
