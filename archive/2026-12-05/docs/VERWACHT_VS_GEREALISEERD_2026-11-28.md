# Verwacht tegen gerealiseerd: fingerprintfout (RMSE) en MRR@25

Bijgehouden door Claude; laatste stand 28-11-2026, 14:05 UTC. Elke regel krijgt zijn realisatie zodra de meting binnen is. Bronnen: de AUDIT, de verdict-JSON's op node2 en het officiële Kaggle-klassement.

**Drie meetniveaus, niet onderling vergelijkbaar:**

- **(A) Fingerprintmodel:** bit-RMSE (lager is beter) en isomeer-MRR@25 op achtergehouden identiteiten.
- **(B) DEV-pijplijn:** de E5-route op FRESHDEV, uitgedrukt in dLB.
- **(C) Publiek klassement:** MRR@25, op een van de 5.843 teams.

## A. Fingerprintmodellen (gepaard, K ≤ 3)

| Model | Bit-RMSE | Δ RMSE | Isomeer-MRR@25 | Δ MRR@25 | Verwacht | Gerealiseerd |
|---|---:|---:|---:|---:|---|---|
| prod (V23a) | 0,0822 | – | 0,635 | – | – | basis |
| FP4 (prod + v5) | 0,0817 | −0,0005 | 0,647 | +0,012 | – | gemeten |
| V6 | 0,0790 | −0,0027 | 0,712 | +0,065 | – | gemeten |
| **v7** (TF 12 rondes) | **0,0778** | **−0,0012** t.o.v. V6 | **0,735** | **+0,023** t.o.v. V6 | lo90 > 0 | **gehaald** (lo90 +0,019) |
| v8 (TF 24 rondes) | 0,0765 | −0,0013 t.o.v. v7 | 0,762 | +0,027 t.o.v. v7 | FRESHDEV ≥ +0,003 | **niet gehaald:** FRESHDEV −0,001 / −0,007 (overfit op het keuzecohort) |
| **DreaMS-B b1** (7 lagen, onderste 4 bevroren, Bruker-adaptief) | – | – | 0,468 (blind) | −0,270 t.o.v. v7 | ≥ +0,010, lo90 > 0 (schone blinde set) | **niet gehaald** (NO-GO) |
| DreaMS-B b1x (+ publieke sets, onderzoek) | – | – | 0,479 (blind) | +0,012 t.o.v. b1 | b1x − b1 | gemeten; onderzoek-only, gescheiden (besluit eigenaar open) |
| **S8B** (Qwen3-8B LoRA, generatief) | n.v.t. | – | hit@25 = 0 | – | ≥ 3% exacte treffer@25 | **niet gehaald** (98% geldige SMILES, 0,5% juiste massa; NO-GO) |

Kanttekening: v7 en v8 kozen hun ronde op hetzelfde cohort. Daarom geldt de FRESHDEV-kolom (B) als beslissend.

## B. DEV-pijplijn (FRESHDEV, E5_M1, gepaard)

| Wijziging | dLB verwacht | dLB gemeten | lo90 |
|---|---:|---:|---:|
| V25c (V6 TF/MLP) t.o.v. de E5-basis | – | +0,0102 | +0,0020 |
| + CSI-log-odds (S1d) t.o.v. V25c | – | +0,0048 … +0,0052 | −0,0006 |
| V25c, V6 → v7 | ≥ +0,003 | **+0,0037** | −0,0027 |
| S1d, V6 → v7 | ≥ +0,003 | **+0,0065** | +0,0013 |
| S1d-v7 t.o.v. de E5-basis | – | +0,0215 | +0,0123 |
| v8 i.p.v. v7 (S2a1) | > 0 | −0,0013 | −0,0083 |

## C. Publiek klassement (MRR@25)

| Inzending | Verwacht (venster) | Gerealiseerd | Δ t.o.v. de vorige beste |
|---|---|---:|---:|
| V23b | – | 0,359 | – |
| V25d | – | 0,365 | +0,006 |
| V25c v2 | – | 0,371 | +0,006 |
| V26a (+ CSI) | [0,365; 0,381], verwacht ≈ 0,372 | **0,377** | **+0,006** (overdracht ≈ 1,15× DEV) |
| V26c (S2a1 + v7) | [0,35; 0,40] | **0,377** | 0 (gelijk aan V26a) |
| **V26e** (V26a met v7) | [0,371; 0,389], verwacht ≈ 0,381–0,384 | **0,381** | **+0,004** (venster geraakt; dagdoel 0,3784 gehaald) |

## D. Kandidatenruimte (L350 / Q350)

| Meting | Verwacht | Gerealiseerd |
|---|---|---|
| L350 regeneratie, 1 stap | – | 46,7% |
| L350 regeneratie, 2 stappen | ≥ +5 pp t.o.v. 1 stap | **58,0%** (+11,3 pp) |
| L350 kandidaten totaal | 350 M | **361,5 M** |
| Q350: recall@1000 bij sparse 4096-opslag | gelijk aan exact | **gelijk** (0,801), 22× sneller |
| L350-F regeneratie (FRESHDEV + NP-DEV achtergehouden) | – | 24,1% (1 stap) / 29,9% (2 stappen) |
| L350-F voorfilter, waarheid aanwezig in de laag | – | 93,9% (PubChem 92,3%, alleen gegenereerd 1,7%) |
| **L350 effect op voorfilter-MRR@25 (FRESHDEV)** | positief | **≤ −0,052** (0,256 met, ≥ 0,308 zonder gegenereerde rijen); max. winst +0,001 |

## E. Schatmethode: van ontwikkelwinst naar klassementswinst (28-11, 10:30 UTC)

**Model:** $\Delta LB = t_{type}\cdot\Delta DEV + \varepsilon$. De factor $t$ is per type hefboom geschat met kleinste kwadraten door de oorsprong, over paren uit het verleden. $\varepsilon$ is de meetruis van één gepaarde klassementsvergelijking.

| Type | Paren | $t$ | ± | Restruis $\sigma$ |
|---|---|---:|---:|---:|
| Scoreterm of herordening binnen bestaande kandidaten | H2h, E5-op-V24, CSI, S2a1+v7 | **0,38** | 0,33 | 0,0035 |
| Kandidatenbron (nieuwe structuren erbij) | PubChem-kanaal, NP-uitbreiding | **0,15** | 0,11 | 0,013 |

**Ketens voor modelverbeteringen:** isomeer-MRR → FRESHDEV-dLB met factor 0,16–0,29 (V6: 0,16; v7: 0,16–0,29), daarna × $t_{score}$.

**Schatting per onderdeel bij inbouw in de pijplijn** (90%-interval: $\pm1{,}645\sqrt{(\sigma_t\Delta DEV)^2+\sigma^2}$):

| Onderdeel | Gemeten ontwikkelwinst | Verwachte LB-winst | 90%-interval | Status |
|---|---|---:|---|---|
| v7 in V26a (= V26e) | FRESHDEV +0,0065 | +0,0025 | −0,004 … +0,009 | **gerealiseerd +0,004** (t = 0,62 voor dit paar) |
| Pad 5+7 als blendterm | isomeer +0,093 t.o.v. V6 (≈ +0,07 t.o.v. v7) → FRESHDEV ≈ +0,011 … +0,020 | +0,004 … +0,008 | −0,003 … +0,020 | FRESHDEV-screen nodig |
| L350 als kandidatenbron | voorfilter FRESHDEV: ongewogen ≤ −0,052; met perfecte bronprior ≤ +0,001 | **≈ 0** (eerdere +0,008 … +0,018 ingetrokken) | – | eerst NP-DEV-meting; geen 1-miljardbouw zonder positief NP-DEV-resultaat |
| S8B-generator | hit@25 = 0 (blind, 300 identiteiten) | 0 | – | afgewezen |
| DreaMS-B | blind −0,27 t.o.v. v7 | negatief | – | afgewezen |

**Inzet van de ene echte kalibratiesubmissie.** Een meting is pas informatief als het verwachte effect duidelijk boven de ruis ($\sigma$ ≈ 0,0035) ligt en $t$ onzeker is. Daarom gaat de submissie naar **Pad 5+7 als blendterm op de beste lijn**:

- het is vandaag bouwbaar;
- het is het grootste gemeten DEV-signaal;
- het is een tweede scoreterm-punt met een groot effect.

Daarna wordt $t$ opnieuw geschat. L350 en S8B, de kandidatenbronnen, worden geschat met $t_{cand}$, en die schatting verbetert pas met hun eigen inzending.

## F. Validatie van de FRESHDEV-controle tegen echte inzendingen (28-11, 16:44 UTC)

Zes inzendingen uit dezelfde pijplijnfamilie zijn gemeten met hetzelfde FRESHDEV-harnas (E5_M1-basis, cand_lb 0,30566). Bronnen:

- `s1v7/out/s1_verdict.json` op node2;
- `reports/v26b_s2a1_refs_validation_20261127/s2a1_refs_verdict.json`;
- `reports/fpnet_v8_freshdev_20261128/fpnet_v8_freshdev_verdict.json`;
- de Kaggle-API.

| Inzending | Arm | ΔFRESHDEV | LB | ΔLB t.o.v. V23b |
|---|---|---:|---:|---:|
| V23b | E5_M1-basis | 0 | 0,359 | 0 |
| V25c v2 | V25c_Tanimoto_V6TF_MLP | +0,0102 | 0,371 | +0,012 |
| V25d | V25d_N128_with_lib | +0,0113 | 0,365 | +0,006 |
| V26a | S1d_Blend_Tan_LogOdds | +0,0150 | 0,377 | +0,018 |
| V26e | S1d_v7_Blend | +0,0215 | 0,381 | +0,022 |
| V26c | S2a1_v7_TriBlend | +0,0241 | 0,377 | +0,018 |

**Uitkomst**

- **Helling** ΔLB / ΔFRESHDEV: **0,91** (door de oorsprong); OLS 0,87 met intercept +0,0008.
- **Correlatie:** Pearson r = 0,90, Spearman 0,84.
- **Fout:** restspreiding 0,0040 LB; leave-one-out-RMSE 0,0047.
- **Richting:** goed in **11 van 11 paren met |ΔF| ≥ 0,004**, maar in maar 1 van 3 paren met |ΔF| < 0,004. De twee fouten zijn V25c tegen V25d (ΔF +0,0011) en V26e tegen V26c (ΔF +0,0026).
- **Vensters:** alle drie de vooraf vastgelegde vensters zijn geraakt (V26a, V26c, V26e).

**Oordeel**

- FRESHDEV voorspelt richting en grootte **goed voor verschillen vanaf ongeveer 0,004** (≈ 1,5 molecuul op het LB). Onder 0,004 is het een muntworp.
- De schatmethode uit §E onderschatte de overdracht voor scoretermen: **t ≈ 0,9 (0,6–1,2) in plaats van 0,38**. Dat getal kwam uit kleine, losse stappen, waarin de ruis overheerste.

**Regels vanaf nu**

1. Kleine hefbomen (verwacht < 0,004, zoals UNIQ, APRIOR en MASS) worden niet los ingediend, maar **gebundeld**. Een bundel gaat pas naar het LB bij ΔFRESHDEV ≥ +0,004 met lo90 > 0.
2. Voor fijnere beslissingen: het grotere FRESHDEV-panel van Codex (train-only, 1.000 identiteiten, 10k cluster-bootstrap) als tweede meting.
3. **Correctie (16:55 UTC).** FRESHDEV bestaat uit 300 **natuurstof-identiteiten** (subset NP) uit de enveda-uitsluitingsset van 3.110, en die zijn uitgesloten van alle modeltraining (v7, Pad57). FRESHDEV lijkt dus op de test en lekt niet.
   Wat FRESHDEV wel mist:
   - hoe de echte test over klassen en catalogus is verdeeld;
   - methoden die op de hele testset tegelijk werken;
   - effecten die alleen bij timsTOF spelen.
   Voor kandidaatbronnen blijft NP-DEV de tweede meting.
4. **Beperkingen:** n = 6, allemaal uit één familie (de E5-lijn), en de inzendingen zijn mede op FRESHDEV gekozen, dus de helling kan licht optimistisch zijn.

## G. Inzendingen 28-11 (avond) en de les over kandidaatpools

| Inzending | Wijziging | Venster | Gerealiseerd | Δ t.o.v. de ouder |
|---|---|---|---:|---:|
| V27c v3 (Codex) | testnetwerk N-1c op V26a | [0,372; 0,387] | 0,376 | −0,001 t.o.v. V26a |
| **V26g** (Claude) | X7-PubChem-kanaal met de Pad57-fusie (A2) | [0,371; 0,411] | **0,372** | **−0,009** t.o.v. V26e |

**Les.** De voorfilterwinst van A2 (+0,047 venster-MRR, lo90 +0,030) werkte niet door: het LB ging −0,009. De validatie FRESHDEV→LB (helling 0,9, §F) geldt voor scoretermen op vaste pools. Een wijziging in de kandidaatpools moet eerst door een end-to-end FRESHDEV-screen, met nieuwe panelen door de eindranker, voordat ze een slot krijgt.
