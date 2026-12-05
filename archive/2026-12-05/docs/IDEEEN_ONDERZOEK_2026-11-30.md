# Onderzoek naar nieuwe ideeën (Claude, 30-11-2026)

Opdracht van de eigenaar: "ga verder en kom na onderzoek met betere ideeën die nog niet in de planning staan". Code staat in `experiments/ideas_20261130/` en `experiments/runtime_fastpath_20261129/`; uitvoer op node2 in `runs/ideas/`.

## 1. Gemeten bevindingen

### Runtime (issue #2)

- **GPU versnelt de V26e-driver niet.** CPU 306 s, GPU 314 s (12 moleculen, 4 kernen).
  - Het library-zoeken neemt minder dan 1% van de tijd.
  - De GPU-uitvoer is bovendien niet byte-gelijk.
- **F1a: één regel in `official_key`.** Die kijkt nu eerst in de bestaande structuur-cache.
  - Resultaat: **40% sneller** (driver 182 s tegen 304 s) en **byte-gelijke uitvoer** (6b0f422a).
  - Cache-dekking 9.970 van 9.970.
  - Een V26e-run gaat daarmee naar naar schatting 2 uur in plaats van 3,4 uur.

### Verworpen ideeën (label-vrij gemeten op de test, of eerder getoetst)

| Idee | Meting | Oordeel |
|---|---|---|
| I7: biosynthetische buren binnen de test (aglycon/glycoside, methyl …) | 66 van 103 niet-gelockte moleculen hebben een massaverschil-buur, maar **0** paren met gemodificeerde cosinus ≥ 0,5 (mediaan ≈ 0,05; willekeurig 0,035) | toeval, verworpen |
| I1: scaffold-prior uit zekere co-test-identificaties | NN-Tanimoto van gelockte rang-1's: mediaan 0,30, tegen 0,27 voor willekeurig COCONUT; 0% ≥ 0,7 | de test is divers en niet geclusterd, verworpen |
| Formule-annotatie (SIRIUS-achtig) | AUDIT: 98% van de foute winnaars deelt de formule | weinig waarde |
| Volledige library (2,54M) | AUDIT (vroege V4): meer lokvogels; "multi" wint | al getoetst |

**Gevolg.** De test is een gecureerde, diverse set. Transductieve trucs (testnetwerk, scaffolds, buren) hebben weinig ruimte; dat past bij V27e (−0,003).

### Ruis in testspectra (nieuw)

- **92,6%** van alle testpieken ligt onder 1% van de base peak. Voor GNPS is dat 63%, MoNA 66%, MassBank 31% en enveda-np-examples 80%.
- Boven 1% heeft een testspectrum mediaan **18** pieken, vrijwel gelijk aan GNPS (20) en MoNA (20,5).
- Kenmerken die tellen, zoals piekdekking (`cut_peak_coverage`, `v2_peak12w`, `rep_*`) en de top-64 van FPNet, zien op de test dus een andere verdeling dan in de trainingspanelen.

### ⚠️ Correctie (30-11, later): de populariteitsconclusie hieronder is ingetrokken

- **Wat de controle liet zien.**
  - Alle 297 gelockte testmoleculen matchen **enveda-180**-identiteiten.
  - Test- tegen library-spectrum: cosinus **1,0**, op alle pieken en op alleen signaalpieken. Massagematchte enveda-180-lokvogels: mediaan 0,05.
- **Gevolg.**
  - De locks zijn echte klasse 1 (rang 1 is al goed).
  - Hun lage pop beschrijft enveda-180 (synthetisch, per constructie obscuur), niet de NP-waarheden van klasse 2/3.
  - P1–P3 vervallen.
- **Belangrijker.** Alle resterende winst zit in de **103 niet-gelockte moleculen** (klasse 2/3, samen 75% van het gewicht).
- **Testnetwerk.** Van de randen tussen gelockte paren verbindt maar **3,4%** structuuranalogen; met het signaalfilter 3,1%. Het netwerk verspreidt vooral ruis, wat V27e (−0,003) verklaart.
- **N2** (E5-gewichten gekruist hergefit op FRESHDEV): **+0,012 [+0,006; +0,018]**, klasse 2 −0,022 en klasse 3 +0,030. Opgenomen in **V27f** (issue #14).

### Populariteit: groot domeinverschil (ingetrokken, zie hierboven)

Pseudo-labels: de 297 gelockte testmoleculen, waarvan rang 1 een zekere library-identificatie is (dmax ≥ 0,7).

| Waarheid van… | pop (ln SID + ln PMID), mediaan | 10%–90% | met PubMed | rang van de waarheid in het ±10 ppm-venster op pop |
|---|---:|---|---:|---|
| **test (297 gelockt)** | **1,61** | 1,10 – 2,30 | **2,7%** | nooit top-25; mediaan 1.741 van ongeveer 11.000 |
| FRESHDEV (300) | 7,01 | 2,56 – 13,21 | hoog | mediaan top 0,3%; 24% op rang 1 |
| enveda-np-examples (250, train) | 13,26 | 7,71 – 17,22 | hoog | 65% op rang 1; MRR@25 op alleen pop 0,78 |

- **Lezing.** De testmoleculen zijn obscure verbindingen: een paar depositie-SID's en vrijwel nooit literatuur. FRESHDEV-waarheden en de enveda-voorbeelden in train zijn juist goed gedocumenteerd.
- **Gevolg voor de pijplijn.** Onze populariteitspriors zijn afgesteld op een domein waar populariteit sterk helpt: X7-voorfilter `z(fp) + 0,3·pop` en E5 `+ 0,15·pop`. Op de test duwen ze bekende isomeren naar voren, terwijl de waarheid daar nooit staat.
- **Mogelijke verklaring van de mismatch tussen FRESHDEV en de LB.**
- **Kanttekening (protocol).** Dit is een analyse van testcovariaten (geen labels; onze eigen rang-1 als pseudo-label). `AGENTS.md` zegt dat de downloadbare test voor uitvoeringscontroles is en niet voor modelselectie. Een hefboom die hierop steunt heeft dus een expliciet besluit van de eigenaar nodig. Bij voorkeur wordt hij gebouwd als runtime-stap die op de verborgen test zelf rekent.

## 2. Nieuwe ideeën (nog niet in de planning)

1. **F1 fast driver** (#2, klaar om te bouwen): V26e plus de `official_key`-cacheregel; pariteit tegen 065b8767 in een Kaggle-run. Ongeveer 40% kortere runs, dus ook slots later op de dag bruikbaar.
2. **P1: prior op obscuriteit in plaats van populariteit.**
   - Vervang `+w·pop` door een dichtheidsverhouding p_waarheid(pop) / p_venster(pop): kandidaten met een "testachtig" documentatieniveau (enkele SID's, geen PMID) krijgen voorrang, bekende isomeren niet.
   - Runtime-variant: schat p_waarheid op de verborgen test zelf uit de gelockte rang-1's (transductief, label-vrij).
3. **P2: X7-voorfilter zonder populariteit.** popw 0,3 → 0, of alleen een documentatievloer. Te toetsen met de pseudo-labels: recall@300 van de gelockte identiteit bij popw ∈ {0; 0,3; negatief}.
4. **P3: LB-probe V26e met w_pop = 0** (vaste pools, één knop): de goedkoopste directe meting van het populariteitseffect op de echte test.
5. **NOISE-1: ruisfilter op queryspectra** (pieken < 1% van de base peak weg, alleen de query). Toetsen op TIMSDEV (idee 6) met de bestaande `PURIFY`-hook.
6. **TIMSDEV: in-domein dev-set.** De 110 fold-veilige enveda-np-examples-identiteiten (S1-DEV van harness v4, in de v5/v7-exclusies), met timsTOF-query's, en precies dezelfde harnas als FRESHDEV.
   - Let op: de enveda-voorbeelden zijn bekend (pop 13), de test niet.
   - TIMSDEV is daarom een instrument- en ruis-screen, geen prior-screen.

## 3. Nog lopend

- N2: E5-gewichten opnieuw gefit (gekruist, FRESHDEV).
- R3: panelen (5 van 8 delen klaar).
