# Netwerkscores op Colab-CPU (12-12-2026)

De scripts waarmee de netwerkscores voor "Architectuur samenstellen" op 12-12-2026 op drie Colab-CPU-machines zijn gerekend, zoals ze toen zijn gebruikt. Een script `blokken_colab.sh` heeft nooit bestaan; dit is de werkelijke gang van zaken.

| Stap | Script |
|---|---|
| 1. Pakket maken op node2 | `python3 blokken_node2.py pakket --set U,R --out DIR` (in `testcases15k/bouw/`) |
| 2. Machine starten, pakket en shards uploaden, scoring starten | `colab_start.sh NR TAR...` |
| 3. Extra shards bijleveren of hervatten | `colab_bij.sh`, `colab_vervolg.sh` |
| 4. Voortgang en verschil met het notebook bekijken | `colab_stand.py`, `colab_diff.py` |
| 5. Uitkomsten ophalen en op node2 zetten | `colab_haal.sh NR` |

## Let op

- De scripts bevatten vaste paden naar een tijdelijke map van die sessie en een vaste controlesom van het pakket. Pas beide aan voor een nieuwe ronde.
- Ze hebben nooit als één geheel gedraaid. Gebruik ze als voorbeeld, niet als knop.
- De uitkomsten van Colab zijn niet gelijk aan die van het notebook. Shards die op node2 zijn gerekend komen exact overeen; bij shards van Colab loopt het verschil in de rangschikkerscores op tot ongeveer 1,0. Bij 258 van de 1.229 gevallen wijkt de nagerekende basisvariant af, bij 43 met meer dan 0,05.
- De scores staan op de RAM-schijf van node2 (`/dev/shm/index15k_20261212/blokken`) en verdwijnen bij een herstart. Kopie van 12-12-2026 18:39Z met controlesommen: `/media/knight2/claude-data/knight1/casusindex_blokken_20261212/`.
