# Kunnen G27-categorieën of 27cat-bladen voor de verborgen test worden uitgesloten? (Claude, 10-12-2026 15:01Z)

**Vraag van de eigenaar.** Kunnen we G27, of de 27 categorieën met de klassenstructuur, uitsluiten nu we weten hoe en door wie
de dataset tot stand kwam? Kunnen we dat met de traindata alleen bewijzen, en kan hetzelfde voor de bladen?

**Data.** Alle 234.412 trainidentiteiten met een split_v4-hash TRAIN of DEV. De 41.398 HOLDOUT-identiteiten zijn op de
sleutelkolom gefilterd en daarna niet gelezen. Code: `provenance_signature.py` (§1), `exclusion_g27.py` (§2–4) en `g01_gain.py` (§2). Uitvoer: `results/*.json`.
De getallen in §1 komen uit `provenance_signature.py`. Daar zijn de HOLDOUT-identiteiten weggelaten: 211 np-examples en
155.607 enveda-180-identiteiten.

## 1. Herkomst van de verborgen test

Bronnen: de officiële databeschrijving van Kaggle en een eigen meting op train.parquet.

- **Zichtbare test.** test.parquet is volgens de host een plaatsvervanger, getrokken uit de trainingsdata. Daarom lijkt die
  op enveda-180: hetzelfde CE-schema en m/z op vier decimalen.
- **Verborgen test.** Alle spectra komen van een Bruker timsTOF. De host noemt tien adducten. Pieken boven precursor + 2 Da
  zijn verwijderd, er zijn 1–16 spectra per molecuul, de massa ligt tussen 157 en 1.159 Da en de focus ligt op natuurstoffen.

| Kenmerk | enveda-np-examples | enveda-180 |
|---|---|---|
| testadducten aanwezig | 10 van 10 (ook de H2O-verliesadducten) | 7 van 10; daarnaast 29% dimeren |
| spectra met pieken boven precursor + 2 Da | 0% | 24,5% |
| spectra per molecuul | 2–17 | tot 23 |
| neutrale massa | 138–1.109 Da | 235–499 Da |
| steroïde / terpenoïde / oligosacharide | 18,5% / 9,0% / 4,7% | 0% / 0% / 0% |
| gehalogeneerd / N-heterocyclisch | 3,8% / 7,1% | 30,6% / 28,5% |

**Conclusie (aangescherpt na review)**

- **Verwerking.** De verborgen test is verwerkt volgens het testrecept van de host. Dat recept zie je ook terug in
  np-examples, maar niet in de enveda-180-spectra van de training.
  - Adducten, de knip op precursor + 2 Da en de minimale base peak zijn filters die de host op de test toepast. Een
    enveda-180-stof die door dat recept gaat, voldoet er net zo goed aan.
  - De pijplijn van enveda-180 richt zich ook op [M-H2O+H]+, [M-H4O2+H]+ (= [M-2H2O+H]+) en [M-H2O-H]-. Toch bevat de
    Zenodo-release geen H2O-verliesadducten. Dat is zwak bewijs.
  - De rijen 1–4 van de tabel zeggen dus iets over de verwerking, niet over de herkomst van de stoffen. De chemische rijen
    vergelijken np-examples met enveda-180, niet de test met enveda-180.
- **Herkomst: direct bewijs.**
  1. De host geeft massa's tot 1.159 Da op, terwijl enveda-180 bij 499 Da ophoudt. Een deel van de test is dus zeker geen
     enveda-180.
  2. De host noemt een focus op natuurstoffen en daarop lijkende stoffen.
  3. Sinds de Zenodo-release (mei 2026) heeft elke enveda-180-stof publieke spectra. Zo'n stof zou klasse 1 zijn, met spectra
     van hetzelfde platform in train.
- **Wat de traindata niet kan laten zien.** Het aandeel enveda-180 in de test is uit train niet te meten.
- **Mijn oordeel, geen berekend getal.**
  - Bij een standaard willekeurige publiek/privé-splitsing (circa 34/66) van dezelfde circa 400 moleculen heeft het privé-deel
    dezelfde samenstelling als het publieke deel.
  - Dat het privé-deel vooral uit enveda-180-stoffen bestaat, acht ik onwaarschijnlijk: minder dan 5%.
  - Hetzelfde timsTOF-platform staat vast; de host zegt dat zelf.

## 2. Bewijsbaar uitsluitbaar met de traindata alleen: invarianten van de labelpijplijn

| Invariant | Training (n = 234.412) | np-examples | Kandidaten in de R3-pools |
|---|---|---|---|
| meercomponentig ("." in de SMILES; G01) | **0** | 0 | top-100: 8,3% (R3DEV), 7,5% (R3TRAIN) |
| element buiten H B C N O F Si P S Cl Se Br I | 10 (alleen publieke bibliotheken) | 0 | – |
| netto geladen / permanent kation | 431 / 391 (publiek, vooral [M]+) | 0 / 0 | 0,25% van de unieke top-100-SMILES |

- De juiste kandidaat is in **0 van de 3.341** R3-gevallen G01 of meercomponentig.
- De host vermeldt [M]+ niet als testadduct, dus een permanent kation kan geen testlabel zijn.
- **Wat "bewijsbaar" hier betekent.** Het is een invariant van de traininglabels, samen met de verklaring van de host dat de
  labels op dezelfde manier met RDKit zijn gestandaardiseerd.
- **De officiële metric.** `metric_key` (src/fragment_inference.py; AGENTS.md) verwijdert stereochemie, canonicaliseert
  tautomeren en neemt dan de IK14. Een grootste-fragment- of neutralisatiestap zit er niet in.
  - Een mengsel-SMILES krijgt daardoor een andere IK14 dan elk molecuul uit één component. Het kan dus nooit scoren:
    weglaten is veilig.
  - Een carboxylaat of ammoniumion deelt de IK14 met de neutrale vorm, omdat de protonering buiten het eerste InChIKey-blok
    valt. Voor geladen kandidaten is de juiste actie neutraliseren en dedupliceren, niet weglaten.
- **Basis van de meting.** Gemeten op de rank_e5-volgorde, niet op de V39ag-volgorde die in het notebook draait.

**Gemeten effect van weglaten (base = rank_e5, bootstrap over identiteiten):**

| Groep | Δ MRR@25 [95%-BI] | Views beter / slechter |
|---|---|---|
| R3DEV klasse 2/3 | +0,0008 [0,0002; 0,0017] | 10 / 0 |
| R3TRAIN klasse 2/3, alleen meercomponentig | +0,0014 [0,0006; 0,0024] | – / 0 |
| R3TRAIN klasse 2/3, meercomponentig of geladen | +0,0022 [0,0010; 0,0037] | – / 0 |

- In 14–20 R3TRAIN-views stond een mengsel op rang 1.
- De winst is klein maar kost nergens iets. Dit is een veilige filter, geen hefboom van +0,03.

## 3. Niet bewijsbaar: chemische categorieën en de klassenstructuur

- **Aanwezige categorieën.** De 211 testachtige np-examples dekken 19 van de 27 categorieën.
- **Afwezige categorieën.** De volgende acht komen in np-examples niet voor:
  - G01 (zie §2);
  - glycerofosfolipide (2,9% van de pool);
  - sfingolipide (0,7%);
  - vetzuur-acyl (0,4%);
  - organofosfor (0,3%);
  - monosacharide (0,1%);
  - alifatische en aromatische koolwaterstoffen (~0%).
- **Risico van uitsluiten.**
  - Good-Turing (2 singletons op 211) schat de totale kans op een onbekende categorie op **0,95%**, ongeveer 4 van de 400
    testmoleculen.
  - De eenzijdige 95%-bovengrens per afwezige categorie is 1,4%, ongeveer 5,6 moleculen.
- **Waarom dit geen bewijs is.** Alle np-examples zijn klasse-1-achtig: alle 250 hebben spectra in andere publieke
  bibliotheken. Over de categorieverdeling van klasse 2 en 3 zegt de traindata niets.
- **Uitsluiten per categorie × klasse kan dus niet.** Hooguit is een zachte prior verdedigbaar: log p(c) met krimp, te
  evalueren met herweging naar het testachtige profiel.

## 4. Bladen en knopen: nee

De taxonomie telt precies 100.000 bladen. Met 5.395 L3- en 545 L2-knopen erbij zijn dat circa 105.940 knopen.

Good-Turing missing mass, oftewel de kans dat een nieuwe testachtige structuur in een nog niet geziene knoop valt:

| Niveau | np-examples (n = 211) | publieke steekproef (n = 5.000) |
|---|---|---|
| G27 | 0,95% | 0,02% |
| L2 | 30% | 0,5% |
| L3 | 59% | 26% |
| blad | **89%** | **75%** |

- Wie niet-geziene bladen uitsluit, gooit het merendeel van de waarheden weg.
- Bruikbaar als zachte prior is hooguit L2: elke L2-knoop van np-examples komt ook in de publieke steekproef voor.

## 5. Gevolgen

1. **Filter in het notebook.**
   - Meercomponentige kandidaten weglaten; geladen kandidaten neutraliseren en dedupliceren op de metric-sleutel.
   - De winst is klein en er is geen verliezer.
   - Er geldt een freeze, dus dit vraagt een besluit van de eigenaar.
2. **Herwegen naar het testachtige categorieprofiel alleen beschrijvend.**
   - De np-examples zijn allemaal klasse 1, dus het profiel dekt klasse 2 en 3 niet.
   - Achteraf herwegen om de drempel van +0,030 te halen is een forking path en telt niet als gate.
   - R3 bevat 0 timsTOF-spectra en heeft een andere categoriemix.
3. **Referentiespectra harmoniseren** met het testrecept: pieken boven precursor + 2 Da knippen en base peak < 1.000 laten
   vallen. Bij enveda-180 heeft 24,5% van de spectra zulke pieken.
4. **Extra features.** Niet bouwen op de chemie van enveda-180, want dat is de verkeerde populatie. Wel bouwen op het
   platform (timsTOF bij 20/40/60 eV), het testrecept (H2O-verliesadducten) en testachtige priors.
