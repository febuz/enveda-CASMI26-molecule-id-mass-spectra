# Casusindex CASMI26

Interne analysepagina. Je ziet per testgeval hoe het notebook tot zijn rangorde komt, vergelijkt twee versies, en zoekt op welke datasets, notebooks en code erbij horen.

**Niet openbaar maken.** De pagina noemt moleculen uit de trainingsdata. Regel 2.4b staat niet toe dat die buiten het team komen.

## Wat hier wel en niet staat

Wel: de pagina, alle scripts, en de grafen LightRAG, GitNexus, CodeGraph en ChemField.

Niet: de map `testcases15k/data/` (spectra, kandidaten en antwoorden), `testcases15k/kennis/moleculen.js`, de tabel met 455 oudere gevallen en de PDF-rapporten. `MANIFEST.json` noemt elk achtergebleven bestand met grootte, sha256 en reden.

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
- Wedstrijddata: `python3 toets_kopie.py <map>` op node2. De toets pakt ook de gecomprimeerde grafiekbestanden uit. Op deze map: geen trainingssleutels, geen gesloten sleutels, geen geheimen. Op de werkmap slaat hij wel aan, zoals het hoort.
- Sleutels die in verslagtekst van de kennisbank stonden, vervangt `kopieer.py` door `[sleutel]`; het aantal staat in `MANIFEST.json`.
- Rekenkern van de vergelijking: `node testcases15k/bouw/test_rekenkern.js`.
- CI: de CAS9-controle wijst `bouw_kennis.py` en `aanvulling.py` aan, omdat ze de naam van het model noemen. Of ze in het register mogen, beslist de reviewer.
- Gesloten gevallen: van testset U zijn alleen de vrijgegeven uitslagen te zien; testset V staat nergens in de pagina.
