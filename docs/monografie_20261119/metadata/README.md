# Versiebeheer van feiten in de monografie

`version_facts.json` is de gegenereerde bron voor actuele scorevelden en de klassementgrafiek. Bron is een opgeslagen API-momentopname met hash, officiële referenties en ophaaltijd. Public, DEV, forecast en runtime zijn afzonderlijke bereiken. Een null is nooit score nul.

`chapter_version_index.json` indexeert alle hoofdstukbestanden, hun SHA-256 en iedere V-token met regel/context. Een V-token kan ook een featurefamilie aanduiden; de index is een reviewlijst, geen bewijs dat iedere V4 dezelfde semantiek heeft. De index bewaart ook welke hoofdstukken automatisch beheerde actuele feiten bevatten.

## Updatepad

1. `uv run --with kaggle --with six --with matplotlib python docs/monografie_20261119/version_sync.py --refresh --write --figure`
2. Controleer `metadata/version_facts.json`: nieuwe referentie, juiste score/status, nullreden en bereik.
3. Gebruik `metadata/chapter_version_index.json` om alle getroffen hoofdstukken te vinden. Werk historische verwachtingen niet achteraf bij alsof ze vooraf bekend waren. Beoordeel causale of generalisatieclaims handmatig tegen gepaarde metingen.
4. Bouw DOCX/PDF via `build_monografie.py`; controleer de scoretabel en figuur visueel.
5. Commit de bron/registry/index/grafiek en een updateverslag. Archiveer de onderliggende officiële receipt en API-snapshot.

Alleen de gemarkeerde `VERSION_FACTS`-blokken en het gegenereerde voorwerk worden automatisch herschreven. Paragraaf 47.5 en figuur 1 gebruiken hetzelfde register. De figuur wordt ook in hoofdstuk 49 gebruikt; de captions noemen daarom geen verouderde verwachting of medalgrens. Een lopende V14 krijgt geen scorebalk.

## Verwijzingscontract voor nieuwe tekst

Registreer bij een resultaatclaim: `claim_id`, hoofdstuk/sectie, `version_id`, `scope` (official_public/development/historical_forecast/runtime/theory), `baseline_id`, `source_ref`, `observed_at`, `metric_definition`, noemer, onzekerheid en reviewstatus. Een nieuwe onafhankelijke claim vereist nieuwe bijbehorende effectgegevens; het bijwerken van een getal vervangt die niet. Nieuwe actuele tabellen krijgen een beheerd blok; historische bespreking een expliciete peildatum.

Voorbeeld: een officiële V14-score kan automatisch in tabel en figuur verschijnen. Een zin dat het prefilter oorzakelijk beter is, blijft reviewplichtig, ook bij een hoger leaderboardgetal. De notebooknaam en papereditie zijn andere versienummers dan een inzendings-ID.

## Definities, lint en kennisgraaf (sinds 2 december)

`definitions.json` is het canonieke register van formules, constanten en beslisregels. Elke ingang heeft een verplicht bereik en een verplichte eenheid; zie hoofdstuk 128. Na stap 1 hierboven, of los daarvan:

```
docs/monografie_20261119/refresh_paper_graph.sh            # lint + GitNexus + KG-export + hoofdstuk 128 + LightRAG
docs/monografie_20261119/refresh_paper_graph.sh --gither   # idem, plus een gedateerde Gither-CodeGraph
```

- **`lint_report.json`** bevat de bevindingen. De linter rapporteert alleen en herschrijft geen tekst. Een fout in een scoreclaim wordt in de bron-.md hersteld, nooit door de officiële waarde aan te passen.
- **`official_scores.json`** is de geauthenticeerde Kaggle-uitlezing waartegen de linter controleert.
- **`kg/`** bevat de afgeleide graaf: de LightRAG-payload, de ondertekende ChemField-staging en de theoriecontrole. Publicatie naar de openbare ChemField-repository vraagt akkoord van de eigenaar.
