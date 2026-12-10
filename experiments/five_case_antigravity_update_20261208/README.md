# Actualisatie vijf-casussen-PDF na Antigravity-review

Eigenaarsopdrachten: bestaande `CASMI26_vijf_casussen_NL.pdf` bijwerken en
twintig modelverbeteringen voorstellen voor gevallen zoals C1-01.

## Uitvoer en scope

Doelbestand, op verzoek op dezelfde locatie bijgewerkt:
`/Users/develuse/Kaggle/CASMI/CASMI2026_wt_claude/output/pdf/CASMI26_vijf_casussen_NL.pdf`.
De oude PDF en HTML zijn bewaard in `archive/voor_antigravity_update_20261208/`.
De bijgewerkte versie telt 41 pagina's: zes pagina's actualisatie en de
historische uitwerking, met nieuwe statusblokken bij alle vijf casussen.

Er is geen modeltraining, complete kandidaat-hergeneratie, GPU-push of
competitiesubmissie uitgevoerd. Er zijn geen nieuwe referentierangen
geconstrueerd uit de bekende waarheid. Het document houdt historische E0,
historische E1U en de reeds gemeten geleerde C104-route gescheiden.

## Nieuwe berekening

`mass_diagnostic.py` is op node2 CPU uitgevoerd met alleen gemeten
precursor-m/z, adduct, instrument en bronrij. De ingangs-JSON bevat geen
labels, SMILES, referentiemassa of ware rang. De bestaande pinned
`numeric_contract` levert de ion-naar-neutraalomrekening. Het script gebruikt
verklaarde instrumentprecisiepriors en een robuust anker; die priors zijn
niet op deze vijf gelabelde voorbeelden gefit.

C1-01: drie nominale QQ-metingen worden uitgesloten tegenover de nauwkeurige
QFT-meting. De massaschatting wijkt na evaluatie -0,101 ppm af, tegenover
-220,397 ppm voor de oude mediaan. Dit toont venstercompatibiliteit aan;
ophalen, standaardiseren, filteren en scoren van kandidaten is nog nodig
voordat nieuwe pool-recall of rang kan worden gemeld.

C1-04: nieuwe massadiagnose -0,025 ppm tegenover -0,391 ppm. k350 en k500
hebben dezelfde formule, zodat deze verbetering hun volgorde niet kan
verklaren. De eerder gemeten C104-route brengt de waarheid 2 -> 1.

## Verwerkte besluiten en bronnen

- Alle twintig Antigravity-punten hebben een expliciete huidige meetstatus.
- Pop-demping (#14) en brede spec-herweging (N1) zijn niet aanbevolen op basis
  van Kaggle CPU `develuse/casmi26-pop-coconut-test` v1, prereg bfaf1e27.
- De orakelcijfers van de human-review-v3 worden niet als modelprestatie gebruikt.
- Safe-finalist live status ERROR en pop-kernel COMPLETE zijn tijdens deze
  actualisatie via de Kaggle CLI gecontroleerd; geen nieuwe run gestart.
- `strategies.json` bevat twintig nieuwe R01-R20 onderzoeksvoorstellen,
  met concrete doelen, prioriteit en meetcriteria. Primaire bronnen:
  MIST-CF, SIRIUS, MSNovelist, DiffMS, ICEBERG en CANOPUS; links in de PDF.
- Chemische klasse, biologisch organisme, benchmarkklasse en
  identificatiezekerheid blijven afzonderlijke begrippen.

## Reproductie

`build_update.py` leest de bestaande kleine bewijsbestanden van de
Claude-casusuitwerking plus de massabon en ablatiebon. Het wijzigt geen
Claude-buildercode en neemt geen ongecommit bronbestand van een andere
agent over in deze commit. De HTML en PDF blijven op de gevraagde locatie.
Alle gebruikte bronpaden en hashes staan in `update_receipt.json`.

Print de bijgewerkte HTML met een geïsoleerde headless-Chrome-context en
`--no-pdf-header-footer`. Controleer daarna tekst, paginatelling, behoud
van de oorspronkelijke rekencellen, beide PDF-hashes en de gerenderde
pagina's. `qa_receipt.json` legt de uitgevoerde controle vast.
