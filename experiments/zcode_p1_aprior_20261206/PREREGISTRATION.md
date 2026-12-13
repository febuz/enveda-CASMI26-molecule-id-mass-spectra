# Vooraf vastgelegd ontwerp: P1 — APRIOR-stijl adduct-propensiteit (dev, alleen lezen)

zcode, 6 december 2026. Vastgelegd vóór de eerste run. Bron: de succesvolle openbare lijn (LEARNINGS_PUBLIC_GOLD_NOTEBOOKS_2026-12-06.md; APRIOR gaf hun +0,003 op 0,495). Codex claimde P2 (#1772) en liet P1 vrij.

## Vraag

Draagt een structuur→adduct-propensiteit (een LightGBM per waargenomen adduct, getraind op onze eigen train-role-identiteiten) onafhankelijke rangschikkingsinformatie binnen zelfde-massa-pools bij, boven het LLR-signaal van het eigen FP-model?

## Wat het niet is

- Geen slotverbruik, geen holdout, geen modelkeuze voor productie, geen inzending.
- Geen klassement-uitspraak: dev op eigen referentiegegevens.

## Training (op de CPU-kernel, train-role alleen)

- Per waargenomen adduct (uit `spectrum_meta.adduct`, identiteitsniveau: een identiteit "heeft" adduct a als minstens één bruikbaar spectrum dat adduct heeft; identiteiten zonder bruikbaar spectrum tellen niet mee) één LightGBM.
- Kenmerken uit de SMILES van `structures.parquet`: Morgan-count-FP 1024 (radius 2) + zuur/base-SMARTS-counts (de acid/base-set van hun recept: COOH, sulfonzuur, fenol, tetrazool, imidazool, amine, amide, ester, ether, carbamaat, halogeen, enz. — vastgelegd in de cel) + 11 RDKit-descriptoren (ExactMolWt, LogP, TPSA, HBD, HBA, ringen, rotabele bindingen, FrCSP3, zware atomen, aromatische ringen, formele lading).
- Negatieven: identiteiten die het adduct níét hebben, in dezelfde rol. Klasse-onevenwicht: `scale_pos_weight` = neg/pos, capped op 10.
- 300 bomen, lr 0,05, 63 bladeren, seed 20261205. Getraind op train-role (77.445 identiteiten); geen dev-identiteiten in de training.

## Evaluatie (dev-groepen, zelfde massa)

Groepen zoals het engine-2-bewijs (3.000 deterministisch, identiteit × adduct × instrument × mode). Kandidaten: alle voorbereide identiteiten in het 10 ppm-venster (min 0,003 Da). Rangschikking per groep, ties naar laagste metric key:

| code | rangschikkingsscore |
|---|---|
| LLR | kenmerk 4 van het contract (de gisteren gemeten basis) |
| LLR+AP | LLR + 0,5 · adduct-loglik (hun λ) |
| AP | adduct-loglik alleen (controle: eigen kracht van de prior) |
| AP_shuffle | AP van een andere dev-groep met dichtstbijzijnde massa |
| prior | toeval via de bitprior |

Ook λ ∈ {0,25; 1,0} alleen-rapporterend.

## Leesregel (vooraf vastgelegd)

APRIOR-informatief ⇔ bij groepen met ≥ 2 kandidaten: (b) top-1 > (a) top-1 met lo90 van het verschil > 0 (identiteits-bootstrap, 2.000×, seed 20261205) én (c) de AP-shuffle- en prior-controles verslaat (zelfde eis). Het verschil tussen LLR+AP en LLR wordt alleen gerapporteerd per adduct en per instrument.

## Debug en uitvoer

`aprior_proof_summary.json` (gate-uitslag, per-adduct tabel, training-receipts), `per_query.parquet`, `debug_voorbeelden.json` (groepen waar AP het orden brak en maakte).
