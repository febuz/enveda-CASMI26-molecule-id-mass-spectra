# Waarom ons eigen plafond op 0,38–0,386 lag (14-12-2026, ~15:45Z, claude casusindex)

Eigen inzendingen: V39cb 0,385 · V39co 0,384 · V39cu 0,383 · V39cp 0,381 · dj_slag-v3 0,381 (precies de vooraf gegeven verwachting). Set V leest voor dezelfde lijn 0,54–0,556. De openbare stapels van 0,53 laten we buiten beschouwing (eigenaar: overfit, niet relevant).

## 1. Waar de MRR blijft (dj_slag v3, benchmark op set V, n = 819, MRR 0,549)
| Waar staat het antwoord | Moleculen | Aandeel | Verlies aan MRR |
|---|---|---|---|
| Op plaats 1 | 344 | 42,0% | 0 |
| Op plaats 2–3 | 189 | 23,1% | 0,126 |
| Op plaats 4–25 | 139 | 17,0% | 0,145 |
| In de pool, maar buiten de top 25 | 35 | 4,3% | 0,043 |
| **Niet in de kandidatenpool** | 112 | 13,7% | 0,137 |

- **Binnen de pool** is de MRR 0,636 (natuurstofachtig 0,616, synthetisch 0,708).
- **Antwoord in ISDB:** MRR 0,653. Niet in ISDB: 0,437, waarvan 28,6% niet in de pool.
- **Afgeschermde lijsten** (31% van V): MRR in de pool 0,535 tegen 0,685, en vaker fout op plaats 1 (36,5% goed tegen 54,5%).
- **Lage massa (< 300)** is het zwakst: 0,486, met 18,4% niet in de pool.
- Script en tabel: node2 `casusindex_nbextra_20261214/plafond/decomp.py` en `decomp_v3_V.parquet`.

## 2. Oorzaken, op volgorde van gewicht
1. **De pool mist veel meer antwoorden op de verborgen test dan op V.**
   - LB 0,381 met een MRR binnen de pool van 0,58–0,70 betekent dat maar 54–66% van de verborgen antwoorden in de pool staat. Er ontbreekt dus 34–46%, tegen 13,7% op V.
   - 106 van de 112 ontbrekende V-antwoorden staan niet in ons PubChem-uittreksel of in COCONUT. 94% ligt wel één bewerking van een PubChem-structuur af.
   - Generatoren als M7S, KOPPEL en HELFT halen op V verborgen waarheden terug, maar dat droeg niet over: V39db scoorde 0,371.
   - Bron: geheugen ontbrekende-stoffen, rainbow, bus #3197 en #3202.
2. **De verborgen test is anders dan alles waarop we leren en meten.**
   - De verborgen test is 100% timsTOF, overwegend natuurstoffen, en lijkt minder op de trainingsset.
   - FPNet zakt op V van 0,55 (Tanimoto ≥ 0,9) naar 0,09–0,13 (< 0,5); E5 van 0,64 naar 0,37.
   - U0 is volledig synthetisch, met gemaskeerde bibliotheken en geen antwoorden in de CAS9-trainingsset. R3DEV heeft geen timsTOF.
   - De ijkfactor LB/V is 0,69–0,72; vandaag 0,381 / 0,549 = 0,69.
3. **Alle eigen finalisten delen dezelfde plaats 1 (E5).**
   - Plaats 1 levert 0,42 van de 0,549. Sinds V39co blijft plaats 1 vast op E5, ook in dj_slag v3.
   - De LB kan daardoor alleen bewegen via plaats 2–25, waar een treffer 1/2 tot 1/25 telt. Variaties binnen ±0,005 waren dus te verwachten.
   - Waar plaats 1 wél loskwam (V39cz zonder schild), zakte de LB naar 0,357.
4. **Winst door anders rangschikken op V draagt niet over.**
   - Rangcorrelatie V~LB over zes inzendingen: −0,26. De winst is kennis van de bronnen, niet van de verborgen test.
   - Bij perfect rangschikken binnen de top 25 is het plafond 0,81 op V, ofwel ≈ 0,58 op de LB. Rangschikken alleen haalt de grote stap dus niet.
5. **Het meetvenster is grof.**
   - De publieke LB telt ongeveer 125 moleculen (1 molecuul ≈ 0,008); de ruis is ±0,04.
   - 0,381–0,385 is dus één punt, geen helling. Elke commit-run is blind voor het rangschikken, want de zichtbare test staat 400/400 in de bibliotheek.

## 3. Wat na de deadline te verhelpen is
- **Recall (oorzaak 1):**
  - een kandidatengenerator met één bewerking rond PubChem, geselecteerd op timsTOF-bewijs in plaats van op bekendheid;
  - (COCONUT 12-2026 getoetst 15:30Z: 0 nieuwe stoffen, valt af; zie POORT_SECTIE3_BRONNEN_20261214.md);
  - meten per bak: in de pool / verborgen / ontbrekend.
- **Domeinverschuiving (oorzaak 2):**
  - leren en meten op timsTOF-natuurstoffen: de 1,15 M enveda-180-spectra in train.parquet (TIMS-Bench REFRAME/plant voegt niets toe: alle stoffen staan al in train, getoetst 15:30Z);
  - training over instrumentcondities heen (arXiv 2609.14360);
  - een leerset zonder de U0-vertekeningen.
- **Plaats 1 (oorzaak 3):** een wisselmodel dat buiten de vouw op natuurstoffen is geleerd; v4-wissel is de eerste stap (V +0,0067, 181 wissels).
- **Meten (oorzaken 4 en 5):** een gesloten V-deel als enige selectie, met ijking per gelijkenisbak.

## 4. Betekenis voor de twee finales van vandaag
- Alle eigen kandidaten liggen binnen ruis op 0,38 ± 0,04, omdat ze dezelfde pool en dezelfde plaats 1 hebben.
- Spreiding win je dus alleen met een **andere plaats 1**. Kies daarom:
  - **SAFE:** de E5-lijn (V39cb of V39co), zonder ISDB;
  - **RiskOn:** een finale die plaats 1 echt verandert (v4-wissel), of dj_slag-v3 als de eigenaar geen extra risico wil.
- Een hogere verwachting dan ≈ 0,38–0,39 is met de huidige pool niet te onderbouwen.
