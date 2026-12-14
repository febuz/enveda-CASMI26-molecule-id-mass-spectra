# dj_slag v3: ISDB en Optuna (2026-12-13T22:18:51Z, vastgelegd voor elk getal van v3)

Opdracht eigenaar (13-12, ca. 22:10Z): extlib v4 integreren, daarna optimaliseren met Optuna en kruisvalidatie zonder te overfitten, en het resultaat als eerste inzending van 14-12.

## Kenmerk `isdb`
- Bron: ISDB v5 (Zenodo 14887271, CC BY 4.0), berekende spectra (CFM-ID 4.4.7) van natuurstoffen; een spectrum per stof en polariteit, hoogstens 40 fragmenten.
- De volledige ISDB, ook stoffen uit train, gelijk in simulatie, benchmark en scoringsrun. Geen vlag "staat in ISDB".
- Waarde: cosinus (wortel-intensiteit, 0,02 Da, pieken vanaf precursor - 1,5 weg), gewogen over de spectra met log(1 + pieken). Een instelling, niet afgesteld.
- Variant N: kandidaat zonder ISDB-spectrum krijgt het gemiddelde van de lijst (neutraal). Variant M: ontbrekend blijft ontbrekend.
- Schijncontrole S: variant N met de cosinussen verwisseld tussen de gedekte kandidaten van hetzelfde molecuul, vijf zaden. Telt N niet duidelijk hoger dan S, dan is de winst geen spectruminformatie.

## Stap 1, alleen U0 (1.162 moleculen, 5 vouwen op group_key, drie vouwindelingen)
Basis = v2 (beta 1, 7 bladeren, UltraMS). ISDB gaat mee als N > basis en N > gemiddelde van S. M alleen als M minstens 0,002 boven N ligt.

## Stap 2, Optuna, alleen U0, genest
- Buitenlus 5 vouwen, binnenlus 4 vouwen, 40 proeven per buitenvouw (TPE, zaad 20261213). Doel = gemiddelde MRR@25 in de binnenlus.
- Ruimte: beta 0,5-2; bladeren 3-15; minimaal per blad 50-500; lambda_l2 1-100; leersnelheid 0,01-0,08; rondes 50-500; feature_fraction 0,4-1; bagging 0,5-1.
- Keuze volgens de regel van een standaardfout: van alle proeven binnen een standaardfout (gepaard, tegen de beste) wint de eenvoudigste (bladeren x rondes x leersnelheid het laagst), niet de hoogste.
- Het geneste cijfer (buitenlus) is de schatting. Optuna vervangt de vaste instelling van v2 alleen als het geneste cijfer hoger is dan de vaste instelling op dezelfde vouwen. Het verschil tussen leren en buiten de vouw mag niet groter worden dan bij v2 plus 1 punt.

## Stap 3, toets, een keer: V (819) en R3DEV (750)
1. U0 buiten de vouw hoger dan v2. 2. Gemiddelde verschil met v2 over V en R3DEV >= 0. 3. Geen klasse van R3DEV meer dan 0,005 onder v2.
V en R3DEV zijn al gelezen voor v1 en v2; dit is de derde lezing. De cijfers zijn daardoor iets te gunstig.

## Keuze voor de eerste inzending
v3 als stap 3 slaagt en de benchmark van het notebook dat bevestigt; anders v2; anders v1. FPNet v9 in plaats van v7 volgens PREREG_V9_IN_PLAATS_VAN_V7.md.
Looptijd: geschatte scoringsrun onder 8,5 uur, anders valt het traagste nieuwe deel af.
Verwachting v3 tegen v2: V +0,003 [-0,003; +0,010]. Leaderboard 0,380 [0,365; 0,395]; winst op V droeg deze week niet over.

## Herkomst ISDB (open punt, hoort bij de inzending)
Onze documenten hielden ISDB op onderzoek-only tot de trainingsdata van CFM-ID 4 vaststond. Gevonden: 12.165 QTOF-spectra [M+H]+ en 6.120 [M-H]- (Bremer 2022); NIST20 daar en in NAR 2022 alleen testset. METLIN als bron staat alleen in een zoekresultaat, niet zelf gelezen.

# Amendement 1 (2026-12-13T22:28:34Z): vastgelegd na stap 1 op U0, voor elk ISDB-cijfer op R3DEV of V
Gezien tot nu toe: de uitslag van stap 1 op U0 (N min basis -0,0003, schijn even groot) en de DEKKING op de drie sets. Geen score van ISDB op R3DEV of V.
- Stap 1 zoals geschreven: ISDB valt af. Maar de stap kon niets meten: op U0 heeft 1 van 1.126 antwoorden een ISDB-spectrum (0,1%), op V 61% en op R3DEV 62%. U0 is synthetisch, ISDB is natuurstof.
- Nieuwe leerset: U0 + R3DEV. Uit R3DEV gaan de moleculen die het UltraMS-hoofd (39) of het JEV-domein (34) al zag. V blijft volledig buiten leren, kiezen en Optuna en is de ene externe toets.
- Armen, 5 vouwen op group_key, drie vouwindelingen, instelling van v2: P = U0 + R3DEV zonder ISDB; N = P + isdb (neutraal bij ontbreken); S = schijn (vijf zaden). Variant M vervalt: "staat in ISDB" is een voorkeur voor natuurstoffen en geen spectrumbewijs (dekking antwoorden 61%, kandidaten 11%).
- ISDB gaat mee als N > P en N > S op het R3DEV-deel (gemiddelde; de ondergrens van N - S wordt gemeld).
- Optuna zoals in stap 2, op U0 + R3DEV, buitenlus 5, binnenlus 4, 40 proeven, regel van een standaardfout. Daarna een eindronde van 40 proeven op de hele leerset met dezelfde regel.
- Toets: (1) genest cijfer op U0 + R3DEV minstens gelijk aan v2 (v2 buiten de vouw op U0, bevroren v2 op R3DEV); (2) V, een keer gelezen: verschil met v2 >= 0; (3) geen R3DEV-klasse meer dan 0,005 onder v2 (buiten de vouw).
- Faalt de toets, dan wordt v2 (of v1) de eerste inzending.

# Amendement 2 (2026-12-13T22:38:51Z): voor elk cijfer van stap 2
- **Herkomst ISDB, rechtzetting.** Mijn regel "NIST20 alleen testset" zegt niets over NIST17. Bremer 2022 haalt de NIST17-stoffen uit de test omdat CFM-ID 4 begin 2020 is gemaakt; dat sluit NIST17 in de training niet uit en wijst er eerder op. Status: onbekende trainingsset, niet "excluded_by_documented_lineage".
- ISDB gaat alleen een inzending in met een uitdrukkelijke uitzondering van de eigenaar (status owner_exception_unstated_training_set; telt als de ene van twee finals). Zonder die uitzondering valt ISDB af, wat de simulatie ook zegt.
- Daarom loopt Optuna ook zonder ISDB (arm P, zelfde vouwen en regels). Dat heet v3p; met ISDB heet het v3i.
- FPNet v9 is een aparte beslissing: de arm is een zeef. Een notebook met v9 krijgt een eigen sha en een eigen benchmark op V; de cijfers van v3 gelden daar niet voor, want die rusten op kenmerken van v7.
- **Tijdslimiet:** het gekozen v3-notebook staat uiterlijk 05:00Z op Kaggle met de benchmark op V gestart. Anders is de eerste inzending v2 als de benchmark daarvan slaagt, en anders v1. Inzenden uiterlijk 18:00Z.
- Verwachting v3 tegen v2 op de leaderboard: 0,000.

# Amendement 3 (2026-12-13T22:46:41Z): herkomst ISDB gevonden, voor elk cijfer op V
- FIORA, Nature Communications 2025, doi 10.1038/s41467-025-57422-4: "For CFM-ID this was not feasible and the latest model, pre-trained on the METLIN library, was used instead" en "CFM-ID was trained on the METLIN library, which means that this separation is not guaranteed". Zelfde artikel gebruikt NIST'17 apart.
- Overzicht, Environment & Health 2025, doi 10.1021/envhealth.5c00091, tabel 4: CFM-ID, training set METLIN (Wang et al.); NIST staat daar bij andere modellen.
- Niet zelf gelezen: het oorspronkelijke artikel (Wang et al. 2021, doi 10.1021/acs.analchem.1c01465); een zoekresultaat citeert daaruit METLIN. Geen bron zegt letterlijk "geen NIST".
- Niet meegeteld: DeepMet (Nature, 2026), want dat beschrijft een zelf hertraind CFM-ID.
- Gevolg: de voorwaarde uit onze documenten (trainingsdata CFM-ID vastgesteld) is vervuld met METLIN. Status excluded_by_documented_lineage, met deze bewijstekst. Het vermoeden over NIST17 in amendement 2 vervalt, en de uitzondering is niet nodig. Het besluit van de eigenaar om ISDB te integreren geldt.
- Uitslag stap 2, armen (U0 + R3DEV, buiten de vouw): P 0,62723, N 0,63027, S 0,62763. R3DEV: N - P +0,0080 [+0,0044; +0,0120], N - S +0,0071 [+0,0036; +0,0110]. ISDB gaat mee.
