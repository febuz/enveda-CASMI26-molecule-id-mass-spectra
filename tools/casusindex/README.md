# Casusindex CASMI26

Interne analysepagina. Je ziet per testgeval hoe het notebook tot zijn rangorde komt, vergelijkt twee versies, en zoekt op welke datasets, notebooks en code erbij horen.

**Niet openbaar maken.** De pagina noemt moleculen uit de trainingsdata. Regel 2.4b staat niet toe dat die buiten het team komen.

## Wat hier wel en niet staat

Wel: de pagina, alle scripts, en de grafen LightRAG, GitNexus, CodeGraph en ChemField.

Niet: de map `testcases15k/data/` (spectra, kandidaten en antwoorden), `testcases15k/kennis/moleculen.js`, de tabel met 455 oudere gevallen en de PDF-rapporten. `MANIFEST.json` noemt elk achtergebleven bestand met grootte, sha256 en reden.

Sinds 14-12 ook niet:
- `testcases15k/node2-u.js`: rangen per U-geval en kandidaatsleutels.
- `testcases15k/v39dj/index.js` en `shard_*.js`: set V per geval. De V39dj-weergave meldt dan "Gegevens niet gevonden".
- de submappen `bestanden/` van V39dj en dj_slag, behalve `.md`, `.json`, `.log` en `.txt`. De code noemt het encodermodel en staat op node2 en op de tak `claude/dj-slag-20261213`.
- de tien moeilijke gevallen in `testcases15k/dj_slag/data.js`, want daar staat de juiste SMILES bij.
- `testcases15k/kennis/smile.js`, `evidence.js` en `molgang.js`: ingepakte grafen met moleculen, nog niet getoetst.
- de nieuwere `testcases15k/kennis/chemfield.js`, die SMILES van trainingsmoleculen noemt. `kopieer.py` laat de getoetste versie uit PR #187 staan (`BEHOUD`).
- `bouw/nb_invoer.py` en `bouw/sim_edit.py`: noemen het encodermodel in code en zijn niet beoordeeld.

## Weergaven V39dj en dj_slag

- `#v39dj=alle&knoop=lgbm`: de V39dj-architectuur, met de voorspellingen per model per geval. Werkt alleen lokaal, met `index.js` uit `export_dash.py`.
- `#djslag=ontwerp&versie=riskon&knoop=h2o`: de dj_slag-architectuur met de varianten v3, v4, SAFE en RiskOn, H2O AutoML naast LightGBM, de nul-toetsen van 14-12 en de PR's per onderdeel. Getallen staan in `dj_slag/data.js` (rapporten van node2, geen gegevens per geval).

## De pagina opnieuw bouwen

| Stap | Opdracht | Waar |
|---|---|---|
| 1. Testgevallen ophalen en verwerken | `bash testcases15k/bouw/ververs.sh` | Mac, met ssh naar node2 |
| 2. Moleculenrelaties | `python3 kennisgraaf/mol_graaf.py` | node2 |
| 3. Kennisbank aanvullen en laden | `python3 kennisgraaf/aanvulling.py`, daarna `python3 kennisgraaf/lightrag_ingest.py --rebuild` | Mac |
| 4. Code-index | `gitnexus analyze --skip-agents-md --name casmi26-20261212 .` in een schone worktree | Mac |
| 5. Tabs Data en notebooks en Kennisgrafen | `python3 testcases15k/bouw/bouw_kennis.py` | Mac |
| 6. Deze map bijwerken | `python3 tools/casusindex/kopieer.py` | Mac |

Open daarna `00_index.html` in de browser. Een server is niet nodig.

Zonder stap 1 werken alleen de tabs Data en notebooks en Kennisgrafen.

## Controle

- Twintig vaste vragen aan de kennisbank: `node kennisgraaf/toets20.mjs testcases15k`. Stand 12-12: 19 van 20 in de top 3. De misser vraagt naar een tabel die niet zo heet.
- Wedstrijddata: `python3 toets_kopie.py <map>` op node2. De toets pakt ook de gecomprimeerde grafiekbestanden uit. Op deze map: geen trainingssleutels, geen gesloten sleutels en geen wachtwoorden of tokens. Op de werkmap slaat hij wel aan, zoals het hoort.
- 14-12: `/dev/shm` op node2 was na de herstart leeg, dus de vrijgegeven U-moleculen waren niet op te zoeken. De toets is gedraaid met `uitsluiting.ids = lambda: []`, waardoor elke U-sleutel als gesloten telt. Dat is strenger dan normaal. Uitslag: geen trainingssleutels, geen gesloten sleutels, geen SMILES uit train, geen V-casusnummers. Alle genoemde U-casusnummers zijn vrijgegeven (klasse 0).
- Sleutels die in verslagtekst van de kennisbank stonden, vervangt `kopieer.py` door `[sleutel]`; het aantal staat in `MANIFEST.json`.
- Rekenkern van de vergelijking: `node testcases15k/bouw/test_rekenkern.js`. Werkt pas na stap 1: de test leest `testcases15k/data/index.js`, en dat bestand staat niet in deze kopie.
- CI: `bouw_kennis.py` en `aanvulling.py` noemen het CAS9-model alleen in tekst en laden het niet. Ze staan na review in `docs/issue10/reviewed_source_uses.json`.
- Gesloten gevallen: van testset U zijn alleen de vrijgegeven uitslagen te zien; testset V staat nergens in de pagina.

## Wat de toets wel meldt

Gevonden bij de review van PR #187 (kop `e2ce34e5`, toets gedraaid op node2):

- `testcases15k/kennis/lightrag.js` bevat in geciteerde verslagtekst vijf keer de naam van de projecteigenaar.
- Hetzelfde bestand noemt zes casusnummers van testset U (U5K_0007, 0014, 0018, 0049, 0116 en 0136). Alle zes zijn vrijgegeven. Bij U5K_0007 staat één precursormassa.
- Scripts en `testcases15k/kennis/catalogus.js` bevatten thuispaden van de Mac en van node2.
- De eerste commit van PR #187 (`e1d72a9e`) bevatte in `lightrag.js` zeven trainingssleutels en zes gesloten sleutels. De PR is samengeperst gemerged en de tak is verwijderd, dus die commit zit niet in `main`.

## Netwerkscores voor "Architectuur samenstellen"

`ververs.sh` pakt de netwerkscores alleen in; het rekent ze niet uit. Ze staan op node2. Hoe ze op Colab-CPU zijn gerekend, en waar de kopie staat, lees je in `colab_20261212/LEESMIJ.md`.
