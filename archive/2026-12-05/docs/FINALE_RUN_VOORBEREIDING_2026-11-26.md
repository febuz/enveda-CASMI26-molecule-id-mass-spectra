# Voorbereiding van de finale run: 9 uur optimaal benutten

Claude, 26-11-2026, 22:15 UTC. Vraag van de eigenaar: hoe bereiden we de finale run zo voor dat we binnen het tijdslimiet de beste score halen, alle relevante technieken en data meenemen en geen tijd verliezen aan downloads en datavoorbereiding? En is het 9 + 9 = 18 uur, of 9 uur parallel?

## 1. Wat de regels zeggen

De competitiepagina's (*Code Requirements* en *Data*) zijn op 26-11 gelezen met headless Chrome (`render-page`).

* **CPU-notebook ≤ 9 uur, GPU-notebook ≤ 9 uur.** Een inzending is één notebook op één machine. Je kiest CPU óf GPU, en die machine heeft maximaal 9 uur wandkloktijd. Er is dus **geen 18 uur**. Wie een GPU-notebook kiest, krijgt de GPU én de CPU-kernen van die machine tegelijk binnen dezelfde 9 uur. Méér dan 9 uur rekenwerk kan alleen door CPU en GPU parallel te laten werken.
* **Internet staat uit.** Downloads tijdens de run zijn onmogelijk. Alle data en modellen komen als gekoppelde datasets of kernel-outputs mee, en dat koppelen kost geen runtijd.
* **Externe data is toegestaan** als ze vrij en openbaar beschikbaar is, inclusief voorgetrainde modellen. Ons eigen zero-trust-beleid blijft wel van kracht.
* **De verborgen testset** telt ±1.500 spectra van **±400 moleculen**, met 1–16 spectra per molecuul (mediaan 3). Alles is gemeten op een Bruker timsTOF, met massa's van 157 tot 1.159 Da. De zichtbare `test.parquet` is "approximately the same size". Een proefrun op de zichtbare test heeft dus de echte omvang.
* **Tien adducten in de test:** [M+H]+, [M+NH4]+, [M-H2O+H]+, [M-2H2O+H]+, [M+Na]+, [M+K]+, [M-H]-, [M-H2O-H]-, [M+CH2O2-H]-, [M+Cl]-. Oplosmiddeladducten zoals [M+ACN+H]+ komen dus níet als gelabeld adduct voor.
* **Belangrijk gevolg.** Bij een Kaggle-codewedstrijd draait de rerun bij elke inzending meteen op de hele verborgen set, publiek en privé samen. Er komt aan het eind geen aparte "finale run". **Elke inzending ís een finale run.** Op 14-12 kies je er twee uit die al gescoord zijn. De voorbereiding moet dus zorgen dat elk notebook dat we inzenden de 9 uur optimaal benut.

## 2. Waar de tijd nu heen gaat (gemeten)

* **Opstarten kost vrijwel niets.** In de V24b-commit-run waren de inputs geladen na 34 s en alle modellen na 77 s (FPNet-ensemble, H2e, R4, M1). Laden en datavoorbereiding kosten nu ±1,3 minuut, minder dan 0,3% van 9 uur. Er wordt niets gedownload.
* **Het rekenwerk per molecuul is de bottleneck.**
  * De V24b-commit-run duurde 11.000 s voor 400 moleculen. Daarvan liepen er maar 24 volledig; de andere 376 liepen via het goedkope pad (alleen de bibliotheekscore).
  * Alleen al de bibliotheekscore op de CPU, tegen ±1 miljoen referentiespectra, kost dus ±25 s per molecuul.
  * Dezelfde commit van V21 duurde 8.879 s op een GPU-notebook en 11.699 s op een CPU-notebook (−24%).
* **De rerun** stuurt alle 400 moleculen door het volledige pad. V22–V24 zijn binnen de tijd gescoord, maar **hoeveel marge er is weten we niet**: de verborgen run geeft geen log.
  * Het driverbudget is 28.000 s. Daarna valt de staart stil terug op het goedkope pad. Dat kost score zonder dat iemand het ziet.
  * De runtimecheck van `submit_own.py` rekent met een gemiddelde over volledige en goedkope moleculen, en zegt dus weinig over het volledige pad.

**Conclusie:** niet downloads of datavoorbereiding kosten tijd, maar het rekenwerk per molecuul. Hoe dat verdeeld is, weten we niet. Eerst meten.

## 3. Voorbereidingen, op volgorde

### V0. Meten: generale repetitie op ware grootte (eerst, deze week)

* **Een profielkernel:** de V24b-notebook met `FULL_LIMIT=400`, zodat alle 400 zichtbare testmoleculen het volledige pad nemen, zoals in de rerun.
* **Tijd per blok per molecuul:** PubChem-venster, expansie en T2, fingerprints, fragmenten v1/v2, bibliotheekscore, FPNet en rangschikker.
* **Meten zonder de driver te veranderen:** in de profielnotebook worden de driverfuncties alleen met timers omwikkeld. De submission-SHA moet dan gelijk zijn aan dezelfde run zonder timers.
* **CPU- én GPU-variant.** De GPU-push vraagt een expliciet akkoord van de eigenaar.
* **Uitkomst:** de echte rerunduur, de marge, en de top 3 van tijdvreters.
* **Regel:** een inzending is klaar binnen 7 uur, dus met 2 uur marge.

### V1. Alles vooraf berekenen wat niet van het spectrum afhangt

Dit gebeurt op de eigen server, op Colab of als Kaggle-job, en komt als dataset mee in het definitieve formaat. Tijdens de run wordt dan alleen nog opgezocht en gematcht.

* **Kandidatenopslag per bron** (COCONUT/eigen NP, expansies, T2-producten, PubChem-laag):
  * per kandidaat: exacte massa, formule, InChIKey14, canonieke SMILES, gepakte fingerprints, priors (pop, NP-likeness, koninkrijksmasker);
  * gesorteerd op massa, met een index. Het massavenster wordt dan een `np.searchsorted` op memory-mapped arrays, zonder RDKit-parsing tijdens de run.
* **In-silico fragmentlijsten per kandidaat.**
  * Het breken van bindingen (fragmenten v1/v2) hangt niet af van het spectrum; alleen het matchen wel.
  * Bewaar de fragmentmassa's als CSR-arrays (offsets + float32). Tijdens de run is dat gevectoriseerd matchen; naar verwachting de grootste winst. Dat moet V0 bevestigen.
* **Bibliotheek:**
  * als gebinde, genormaliseerde sparse matrix (CSR, float16) met een precursor-index;
  * scoring als één sparse matrixvermenigvuldiging per batch queryspectra, met torch-sparse op de GPU of scipy-sparse op de CPU.
* **Fingerprints van de kandidaatkant** staan klaar. Live draait alleen de spectrumkant van FPNet.
* **Achtergrondfilter.** Gebruik de lijst van vandaag (`experiments/instrument_domain_20261124/gases/`) met lock-mass-, kalibrant- en siloxaanpieken, en toets die eerst op DEV-panelen. Toegepast wordt hij pas als de toets slaagt.
* **Randvoorwaarden:**
  * alles gekoppeld als dataset of kernel-output en gepind in de registry (zero-trust);
  * geen `pip install` tijdens de run. Wat niet in het Kaggle-image zit, komt als wheel-dataset mee.

### V2. Parallel binnen de 9 uur

* **GPU-notebook:** de GPU doet de bibliotheekscore, FPNet en TF, en eventueel V6 of SetRank. Tegelijk bouwt de CPU-pool kandidaten en matcht fragmenten.
* **Een pijplijn** (lookahead zit al in de driver) houdt GPU en CPU tegelijk bezig.
* **Let op:** GPU en CPU geven niet bit-gelijke scores (V21). Een GPU-variant is een eigen hypothese, met een eigen pariteitstest.

### V3. "Anytime" in plaats van stille staartdegradatie

* **Ronde 1:** alle 400 moleculen snel (bibliotheek + basisrangschikker). Er staat dan binnen ±1 uur een geldige `submission.csv`.
* **Ronde 2:** elk molecuul wordt verrijkt met alle technieken, en per molecuul overschreven, tot een vaste deadline van 8 uur.
* **Volgorde in ronde 2:** eerst de moleculen waar de verwachte winst het grootst is, zoals klasse-3-achtige queries zonder sterke bibliotheektreffer.
* **Gevolg:** geen molecuul blijft leeg. Extra technieken draaien zolang er tijd is, en een tijdtekort kost alleen de laatste verrijkingen.

### V4. Alle technieken en data de revue laten passeren

* **Eén catalogus** van elke techniek en databron, met per item:
  * de gemeten winst (FRESHDEV/HOLDOUT, per klasse);
  * de kosten (s/molecuul uit V0, geheugen, datasetgrootte).
* **Kandidaten voor de catalogus:** PubChem-K, T2, expansies, het FPNet-ensemble (prod/v5/V6), H2e/H2h/E5, SetRank, T1-cc, M1-taxonomie, het achtergrondfilter en adduct-/verliesregels voor de 10 testadducten.
* **Keuze:** maximale verwachte winst binnen 7 uur (knapsack). Een techniek zonder gemeten winst gaat er niet in, hoe goedkoop ook.

### V5. Bevriezen en controleren

* **Pinnen:** datasets, modellen en driver gepind in de registry, met een pariteitstest per vlag.
* **Volledige runtimetest:** 400/400 met marge, gemeten met V0.
* **Kalender:** codevries op 11-12, op 12–13 december alleen bevestigen, op 14 december de twee definitieve inzendingen kiezen.

### V6. Waar het rekenwerk gebeurt

Op de eigen server, op Kaggle of op Colab-GPU's. De laptop alleen voor code (eigenaarsbesluit 26-11).

## 4. Eerste stappen

1. **De V0-profielkernel bouwen (CPU)** op basis van V24b, en vooraf vastleggen in de AUDIT: alleen meten, niet indienen. De GPU-variant pas na akkoord van de eigenaar.
2. **Een fragment-precompute voorbereiden** voor COCONUT, de expansies en T2, als Colab-/serverjob, met een pariteitstest: dezelfde fragmentmatches als de live berekening.
3. **De techniekcatalogus (V4)** vullen met de bestaande AUDIT-uitslagen en de V0-kosten.
