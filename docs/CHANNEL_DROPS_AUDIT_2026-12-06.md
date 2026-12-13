# Kanalen-audit: wat hebben we laten vallen, en was dat volledig getest? (zcode, 06-12)

Aanleiding: eigenaarsinstructie 06-12 — "UltraMS moet in zijn volledigheid worden getest, anders kan het nooit de maximale score bewijzen … We kunnen nooit het kanaal laten vallen voor het volledig te zijn. Kijk met welke andere technieken en aanpakken we het kanaal hebben laten vallen in het verleden, waarschijnlijk zonder volledig te zijn."

## Nieuwe procesregel (eigenaar 06-12)

Een kanaal mag **niet** worden laten vallen zolang niet elke vooraf definieerbare been is gemeten (panel én ten minste één LB-probe van de beste panelconfiguratie), of tot er een mechanisme-gebaseerde reden is (bijv. regelovertreding). Een enkele LB-probe van één configuratie is **geen volledige test** van een techniek met meerdere onafhankelijke configuratie-assen.

## De audit: wat is gemeten, wat niet

| kanaal / techniek | gemeten (bewijsvorm) | uitslag | NIET gemeten → volledig? |
|---|---|---|---|
| **UltraMS (U-kanaal)** | frozen embeddings, hoofd ep4, één LB-probe V39z (pending); panel: NP-DEV +0,038, BLIND +0,105, FRESHDEV +0,015 | pending | **onvolledig**: (1) UltraMS **niet fine-tuned op competitiedata** (alleen frozen); (2) alleen RAW als hoofdproxy met vaste RRF; (3) zoekprojectie (512-d UltraAtlas) nooit getest; (4) per-stratum/per-klasse kanaal-activering nooit; (5) Iona-backbone-variant nooit. → **blijft in beslag tot de ladder uit is** |
| **DreaMS (ssl_model.ckpt)** | 3× panel, allemaal als analoog-embedder (Proof 1, DreaMS-B, C6 D2) | 3× negatief vs binned cosine | **onvolledig**: nooit fine-tuned op onze train-split; nooit als paired-scorer; nooit als hoofd-rugvervanger. Enige niet-gedropte leg: geen LB-probe van de beste panelconfig |
| **Eigen FPNet engine 2 (issue #56)** | 1 LB-probe (V39w, RRF 0,6, Sv) −0,039; dev-bewijs top-1 0,53/0,51 | negatief | **sterk onvolledig**: single-model stopte op stap 18.000/24.000 (cosinus afgekapt); **merged-model is nooit getraind** (crash); ranker nooit getraind; her-samenvoeging (view-selectie) nooit gevarieerd |
| **CAS9** | 1 LB-probe (V28b) −0,007; panel +0,020 | negatief | onvolledig-midden: 100M-variant gestopt vóór epoch 1; geen tweede configuratie |
| **ICE+GL** | V35a 0,000 (λ vast, vóór overlay, GL [M+H]+); V36e ICE-only −0,001 | neutraal/negatief | **onvolledig**: de goudlijn toont dat plaatsing (ná overlay) en GL-invoer (AS355 incl. [M+Na]+) het verschil maken (+0,003/+0,001) — die configuratie hebben wij nooit geprobeerd |
| **Knownness K2** | 2 LB-probes −0,031/−0,032 | negatief | waarschijnlijk volledig-negatief (twee varianten, mechanisme plausibel), maar alleen met library-lock-variant gemeten |
| **Raw-FP vingerafdrukken (V39m)** | 1 LB-probe −0,009; **geen panel** | negatief | **onvolledig**: geen offline diagnose waarom; V39o was geconfounderd; V39u heeft de confounder later gescheiden, maar de FP-vraag zelf heeft maar één configuratie gezien |
| **FP-only shortlist** | V39u −0,007 op schone basis | negatief | **volledig** (schone één-knop met populatie-tegenhanger bevestigd door de goudlijn-overlay) |
| **M2-uitzetting** | V39y −0,004 op schone basis | negatief | **volledig** (vastgelegd leesregel, grensgetal exact geraken) |
| **Crossencoder (issue #47)** | panel NO-GO | negatief | **alleen panel** — nooit een LB-probe van de beste panelconfig |
| **JESTR** | panel NO-GO | negatief | **alleen panel** |
| **MARINA-DB adapter** | V39o-readback: 0 rang-1-wijzigingen | neutraal | één configuratie; adapter-strength nooit gevarieerd |
| **Buurnetwerk binnen test (goudlijn +0,004)** | **nooit door ons gemeten** — nu P2 van codex | — | was onvolledig-bestaand; wordt nu gemeten ✓ |
| **Virtuele dekkingstier (47,7M-recept)** | nooit | — | wordt niet gedaan; grootste enkel bewezen hefboom van de goudlijn (+0,009) |

## Conclusies

1. **Van de veertien rijen zijn er vijf duidelijk "volledig negatief"** (FP-only, M2, knownness, ICE-only, raw-FP-deels); **de rest is op onvolledig bewijs gestopt** — met name DreaMS (alleen panel), engine-2 (geen merged model, geen ranker), CAS9, crossencoder en JESTR (alleen panel), en UltraMS (één configuratie van minstens vijf).
2. **Het patroon dat de goudlijn laat zien geldt ook voor ons**: dezelfde techniek kan 0,000 zijn in configuratie A en +0,003 in configuratie B (hun ICE+GL vóór/ná overlay; GL-invoer [M+H]+ vs AS355). Verschillen tussen configuraties zijn groter dan de meeste onze gemeten effecten.
3. **Voor UltraMS betekent dit een testladder** vóór het kanaal ooit "gevallen" mag worden:
   - L1 (panel): fine-tune van de UltraMS-encoder (LoRA/volledig) op competitiedata, zelfde proofprotocol als het engine-2-bewijs;
   - L2 (panel): zoekprojectie (UltraAtlas) als analoogkanaal tegen binned cosine en tegen DreaMS-fine-tuned;
   - L3 (panel): per-stratum kanaal-activering (sterke vs zwakke groep), en λ-scan van de fusie;
   - L4 (LB): pas na L1-L3 de beste configuratie als één-knop-probe op de beste basis;
   - alleen als L4 én de panelen negatief zijn, is het kanaal volledig getest.
4. **Dezelfde ladder telt retroactief**: engine-2 mag pas "gevallen" heten na training van het merged-model en de ranker (de training draait immers opnieuw met de geharde code), en DreaMS pas na een fine-tune-op-competitiedata-leg.

## Ladder-update 07-12: L2 gemeten (zcode)

- **L2 UltraMS-Search projectie (512-d) als analoogkanaal: gemeten-negatief.** Kernel casmi26-l2-search-proof-20261206 v3, 9.933 s CPU, checkpoint sha `b5975a24...` (eerste team-pin). SEARCH top-1 0,6555/MRR 0,7437 vs COSINE 0,6993/0,7742 → Δ −0,0438 (lo90 −0,0572); MCOS wint ook (+0,0237 vs SEARCH). SEARCH is informatief vs toeval/shuffle (de embedding is echt), maar onze cosine is op onze data sterker. De zoekleg is gesloten; open legs: L1 fine-tune op competitiedata, per-stratum-activering.
- **P1 APRIOR (vooraf vastgelegde conditioning): gemeten-negatief.** AP alleen top-1 0,0868 < toeval 0,1578; LLR+0,5·AP vernietigt LLR (−0,3635). Zie bus #1847 en reports/zcode_p1_aprior_20261206/.
