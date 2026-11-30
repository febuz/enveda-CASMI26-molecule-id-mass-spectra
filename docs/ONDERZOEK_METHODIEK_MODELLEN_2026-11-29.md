# Onderzoek: betere methodiek voor eigen modellen (transfer learning, bevriezen, voorspelhoofden, mixture of models, MoE)

Opgesteld door Claude op 29-11-2026, op verzoek van de eigenaar.

**Bronnen.** De literatuur van 2025–2026 (zie de lijst onderaan), naast onze eigen metingen. Veel bronnen zijn preprints en dus niet peer-reviewed. Getallen uit verschillende splits zijn niet onderling vergelijkbaar.

## 1. Wat onze eigen metingen al zeggen

| Meting | Uitkomst | Les |
|---|---|---|
| S8B (Qwen3-8B + LoRA, genereren) | 0/300 | LLM's zonder specialistische tools falen buiten de verdeling; dat bevestigt arXiv 2611.03308 |
| DreaMS-B (116M, voorgetraind) | blind 0,468, gesloten | voortraining zonder de juiste taakopzet levert niets op |
| CAS9 3 epochs: 30M > 100M > 300M; 100M ep6 divergeert | grootte helpt niet | het knelpunt is het aantal identiteiten, niet de capaciteit |
| CAS9-30M ep8 | blind TriModal +0,0125; nieuwe skeletten +0,0165 | langer trainen helpt, groter niet |
| **V26f (Pad57)** | blinde isomeer-MRR +0,09, **LB −0,014** | **de blinde isomeertoets voorspelt het LB niet** |
| herrangschikkers met vaste gewichten (V27c/e, V26g) | −0,001 tot −0,009 | vaste gewichten slaan niet over |
| LambdaRank met M8- en L350-kenmerken | pool +0,070 (blind) | **geleerde rangschikking over kenmerken is de hefboom** |

## 2. Wat de literatuur toevoegt

**a. Doel-mismatch (De Waele e.a., NeurIPS 2026, arXiv 2602.16507).** Dit is direct relevant: Enveda-180 is de dataset van de sponsor, met kandidaten van gelijke massa uit PubChem (±10 ppm, maximaal 256).
- BCE-getrainde fingerprintvoorspellers zijn het best op Tanimoto, maar het slechtst op retrieval. Ze liggen op een Paretofront.
- Gemeten HR@1 op Enveda-180 (gemiddeld over 5 runs):

  | Architectuur | BCE | Contrastief (Fp-Cos) | Verschil |
  |---|---:|---:|---:|
  | MLP | 35,4 | 44,2 | **+8,8** |
  | Transformer | 53,0 | 63,1 | **+10,1** |

- De verliesfunctie is listwise, met als negatieven de kandidaten van gelijke massa. Bij retrieval scoort het model met **cosine**, niet met Tanimoto, en de temperatuur τ moet apart worden afgesteld.
- Een voorgetrainde DreaMS-backbone gaf geen consistente winst boven een model vanaf nul.
- **Onze FPNet v7 traint met BCE en scoort met probability-Tanimoto** (`worker_node2_fpnet_v7ext.py:339`). Dat is precies de mismatch die het artikel beschrijft. v8 was alleen méér BCE-epochs, dus deze hefboom is nooit getoetst.

**b. Audit van tweetrapsretrieval (arXiv 2611.28096, MassSpecGym v1.5).**
- Trap 1 is een ensemble met R@1 21,0; de herrangschikker in trap 2 brengt dat naar 31,1.
- De meeste winst komt uit een **LambdaRank-boom over scorekenmerken** (26,8). **Kenmerken over massa-haalbaarheid** voegen daar +2,5 aan toe: welke pieken een kandidaat met fragment- of verliesvoorstellen verklaart.
- Een geleerde gelijkenis tussen piek en fragment voegde niets toe boven een constante controle.
- Technieken die we kunnen overnemen:
  - een **residu-herrangschikker met een nul-geïnitialiseerde uitvoerlaag**, die begint als de identiteit van de bestaande volgorde;
  - een **schadegrens**: het aandeel queries waarbij een juiste rang 1 verdwijnt, maximaal 8%;
  - **support gating**: een fallback als de invoer buiten het geldige domein valt.
- Controles: met een nulspectrum zakt R@1 naar 2,8; een model zonder spectrum haalt al 7,9 (willekeurig: 0,4). **Een flink deel van de score komt dus uit kandidaat-priors.**

**c. "Separability is not alignability" (arXiv 2610.37979).**
- Training met kandidaatnegatieven levert **ook zonder spectrum** al een winst van 0,12–0,14 op. Dat is minstens de helft van de totale winst.
- End-to-end training op gepaarde data maakte voortraining van de spectrumkant vrijwel overbodig.
- **Gesimuleerde gepaarde spectra** gaven de grootste winst: een MRR van 0,23 werd 0,37, met MaxSim (late interactie) 0,46 en met kandidaatbewuste training 0,57.

**d. Nearest-neighbour-baselines (arXiv 2610.02249).**
- Op scaffold-splits wint de **subformuleregel**: pieken annoteren met subformules van de precursorformule en daarna gewogen naaste buren nemen. Dat geeft Jaccard 0,381 op MassSpecGym-scaffold.
- Dit ondersteunt M8 (analoge steun via spectrale buren) en kenmerken op formuleniveau.

**e. Bevriezen en transfer.**
- **SpecBridge** (arXiv 2601.17204): alleen de laatste 2 blokken van DreaMS ontdooien gaf 36,6, tegen 31,3 volledig bevroren, 33,6 bij de laatste 4 en 24,3 bij een willekeurige initialisatie. Een residu-mapper werkte beter dan een lineaire.
  - *Kanttekening:* de MassSpecGym-R@1 van 84,7% strookt niet met andere rapporten (≈ 31%). Alleen de richtingen uit de ablaties zijn bruikbaar.
- **LP-FT** (Kumar e.a., ICLR 2022): eerst alleen de kop trainen op een bevroren romp, daarna voorzichtig volledig fine-tunen. Dat vervormt de kenmerken 10–100× minder; buiten de verdeling (OOD) is het gemiddeld +7% beter dan direct fine-tunen. Nieuwe skeletten zijn precies zo'n OOD-geval.
- **Model soups en WiSE-FT** (Wortsman e.a.): gewichten van fine-tunes middelen, of interpoleren tussen het basismodel en de fine-tune, geeft meer OOD-robuustheid zonder extra inferentiekosten.

**f. Mixture of experts.** Er is geen MS/MS-literatuur over MoE met experts per instrument gevonden.

## 3. Wat we gaan doen (gerangschikt, met toets en poort)

| # | Hefboom | Bewijs | Toets | Poort (vooraf vastgelegd) |
|---|---|---|---|---|
| **1** | **Spectrumcontroles op CAS9-30M-ep8 en Pad57.** Wissel het spectrum van elke blinde query om met dat van een andere identiteit met dezelfde precursor en hetzelfde adduct, en neem een nulspectrum | b, c; verklaart mogelijk V26f | blind 4.947, TriModal-Δ met het echte spectrum tegen het verwisselde | blijft er van de Δ meer dan 50% over met het verwisselde spectrum, dan is de winst geen spectrale winst en gaat CAS9 **niet** naar een inzending. Deze controle wordt een **vaste poort voor elk model** |
| **2** | **FPNet v7 listwise contrastief fine-tunen** (Fp-Cos, negatieven van gelijke massa uit het eigen PubChem-index D1, alleen trainidentiteiten). Volgorde: LP-FT (eerst de kop, dan alles met een lage lr), daarna WiSE-FT-interpolatie met v7; τ-grid; scoren met cosine | a (+8,8 HR@1 voor een MLP op Enveda-180) | pool-harnas FRESHDEV / NP-DEV / BLIND tegen RAW v7, daarna als LambdaRank-kenmerk, plus de spectrumcontrole uit #1 | Δ ≥ +0,005, lo90 > 0 op twee van de drie sets, geen set < −0,005; spectrumcontrole groen |
| **3** | **Kenmerken voor massa-haalbaarheid en subformule-dekking** in de R3-rangschikker. Daarbij: een nul-geïnitialiseerd residu, een schadegrens van 8% en support gating | b, d | R3-harnas (eigenaar: parallelle sessie en Codex) | de R3-poorten. **Voorstel via de bus, niet parallel bouwen** |
| 4 | **Robuustheid van CAS9:** EMA, en een uniforme of greedy soup over checkpoints en seeds | e | blind en nieuwe skeletten | Δ nieuwe skeletten ≥ +0,005, lo90 > 0 |
| 5 | **Instrumentadaptatie in plaats van MoE:** CAS9 bevroren behalve de laatste 2 blokken en de kop, fine-tunen op de timsTOF/Bruker-subset (train + GNPS-Bruker) | e (SpecBridge) | timsTOF-stratum, blind | timsTOF-Δ ≥ +0,005, overall ≥ 0 |
| 6 | **Gesimuleerde gepaarde spectra** voor NP-skeletten die niet in train voorkomen (ICEBERG met NIST-vrije gewichten; ISDB pas na de herkomstcontrole van CFM-ID) | c | voortraining met en zonder | nieuwe skeletten ≥ +0,005 |

**"Mixture of models" is #3.** De geleerde rangschikker krijgt de scores per model (FPNet, CAS9, M8, de bibliotheek, de documentatieprior) plus querykenmerken: instrument, botsingsenergie, adduct, massa, NP-klasse, buurgelijkenis en library-lock. De bomen leren dan per querytype welk model ze vertrouwen. Dat is in feite een gating-netwerk, en het is getraind op de echte doelmaat.

## 4. Bewust niet (vóór de codevries op 11-12)

| Idee | Waarom niet |
|---|---|
| sparse MoE-lagen in de transformer (Switch, top-2) | er is geen MS-bewijs; het knelpunt is het aantal identiteiten, niet de capaciteit; het maakt training instabieler (100M divergeerde al) |
| voortraining op GeMS met zelfsupervisie | volgens a en c geen consistente winst; DreaMS-B is gesloten. De download loopt af, maar krijgt geen GPU-prioriteit |
| een GNN-molecuultoren nu (roadmap C3) | er is geen direct bewijs voor winst op retrieval; het kost veel en het pad naar inferentie op Kaggle verandert. Pas na #1–#2 |
| opschalen naar 1B | de schaalcurve is negatief |
| LLM's, test-time tuning | S8B 0/300; test-time tuning is te riskant voor een notebook van 9 uur |

## 5. Uitvoering

- **#1 en #2 starten nu op node2.** De A5000 is vrij; de A6000 blijft bij de parallelle 80-epochrun.
- Claims gaan via de bus. #3 gaat als voorstel naar de eigenaren van R3.
- Alles komt in de AUDIT, en de CAS9-roadmap (C3/C5) wordt hierop bijgewerkt.

## 6. Uitkomsten van de experimenten (29 en 30 november, details in de AUDIT)

| Toets | BLIND (2.000, trainingsdomein) | FRESHDEV / NP-DEV (Enveda-NP, voorspelt het LB) | Controle met verwisseld spectrum | Poort |
|---|---|---|---|---|
| #1 CAS9-30M-ep8, blinde isomeertoets | +0,0126 | – | Δ −0,0002 → **spectraal** | gehaald |
| #1b CAS9 als LambdaRank-kenmerk (5-fold per set) | **+0,114** | +0,013 (n.s.) / +0,058; maar A3 tegen RAW: −0,016 / −0,001 | spectraal | gehaald (zie kanttekening) |
| #1b overdracht (getraind op BLIND, toegepast op NP) | – | tegen RAW −0,007 / −0,003; CAS9 boven dezelfde rangschikker +0,026 / +0,020 | spectraal | **niet gehaald** |
| #2 FPNet listwise, willekeurige negatieven | **+0,154** | +0,022 / +0,021 (n.s.) | NP-winst ≈ 100% prior | **niet gehaald** |
| #2b FPNet listwise, negatieven met gelijke prior | **+0,109** | +0,003 / −0,004 | prior weg | **niet gehaald** |

**Conclusie (gecorrigeerd na review).**
- **FPNet-LW** is een directe vervanging van de score, zonder rangschikker. Het geeft grote spectrale winst op BLIND (+0,11 tot +0,15). Op de Enveda-NP-sets is spectrale winst **niet aantoonbaar**: de bovengrens is ongeveer +0,02 (n ≈ 300, lo90 ±0,025), en de NP-winst van v1 kwam uit de prior. FPNet-LW gaat niet naar productie.
- **CAS9 heeft wél een spectraal NP-signaal**: ongeveer +0,02 tot +0,026 boven dezelfde rangschikker, en de controle met verwisseld spectrum is duidelijk negatief. Dat signaal wordt nu gemaskeerd doordat de LambdaRank-rangschikker zelf onder RAW scoort. Dat gebeurt **ook op BLIND** (A0 0,356–0,360 tegen RAW 0,370), dus het is waarschijnlijk een defect van de rangschikker en geen domeinverschil. Een kandidaat-oorzaak: bomen geven stuksgewijs constante scores, en de ties worden daarna op de volgorde van de voorselectie gebroken in plaats van op RAW.
  - **Vervolg #1c** (vooraf vastgelegd in de AUDIT): een residu-rangschikker met `init_score` = z(RAW), ties gebroken op RAW, getraind op BLIND en toegepast op NP.
- **"Structurele nieuwheid" als verklaring is een hypothese, niet getoetst.**
  - Diagnose: deel BLIND op naar de maximale Tanimoto van de waarheid met de trainingsidentiteiten, of naar Murcko-nieuwheid. Houdt de laag met lage gelijkenis +0,10 vast, dan is nieuwheid niet de verklaring.
  - Let op: met een verwisseld spectrum is de MRR op de NP-sets ≈ 0,065, op BLIND 0,017. De pools zijn dus anders opgebouwd.

**Gevolgen:**
1. Een model mag pas door als het winst geeft op FRESHDEV + NP-DEV, met de controle met verwisseld spectrum. Een BLIND-winst telt niet als bewijs.
2. Eerst de rangschikker repareren (#1c). Daarna de hefbomen die het testdomein raken:
   - gesimuleerde NP-spectra;
   - kenmerken over massa-haalbaarheid en subformules (die zijn chemisch, niet geleerd);
   - een rangschikker op NP-achtige queries.
3. Er komt geen inzending met FPNet-LW.

**Vervolg (30-11):**
- **#1c, residu-rangschikker:** de drempel is niet gehaald. Tegen RAW +0,002 / +0,012 (n.s.). CAS9 boven dezelfde rangschikker wél significant: +0,028 (lo90 +0,003).
- **#1d, één geleerd gewicht** (z(RAW) + w·z(CAS9), w = 1 gekozen op BLIND): **drempel gehaald.**
  - FRESHDEV +0,020 (lo90 +0,002) en NP-DEV +0,020 (lo90 +0,002), stijgend in w op beide sets.
  - De controle met verwisseld spectrum is negatief, dus de winst is spectraal.
  - CAS9 komt daarmee in aanmerking als **gelabelde probe**: X7-PubChem-kanaal = z(v7) + z(CAS9), afgestemd met de bouwer van V28.
  - De verwachte LB-winst is +0,008 tot +0,012. Dit is een poolresultaat, nog niet het volledige productiepad.

## Bronnen

- De Waele e.a., *On objective mismatch in molecular retrieval from tandem mass spectrometry*, NeurIPS 2026: https://arxiv.org/abs/2602.16507
- *Auditing two-stage MS/MS molecular retrieval on MassSpecGym v1.5*: https://arxiv.org/abs/2611.28096
- *Separability Is Not Alignability: Representations for Spectrum-to-Molecule Retrieval*: https://arxiv.org/html/2610.37979
- Khoo, *Nearest-neighbour baselines for fingerprint prediction from MS/MS spectra*: https://arxiv.org/abs/2610.02249
- *SpecBridge*: https://arxiv.org/html/2601.17204v2
- Kumar e.a., *Fine-Tuning can Distort Pretrained Features* (LP-FT), ICLR 2022: https://arxiv.org/abs/2202.10054
- Wortsman e.a., *Model soups*: https://arxiv.org/abs/2203.05482
- *LLMs Depend on Specialist Tools for OOD Generalization in MS/MS*: https://arxiv.org/abs/2611.03308
- *Contrastive Domain Generalization for Cross-Instrument Molecular Identification*: https://arxiv.org/abs/2602.00547 (alleen het abstract gelezen)
