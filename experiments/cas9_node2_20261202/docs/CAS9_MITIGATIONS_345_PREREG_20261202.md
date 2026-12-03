# Voorregistratie CAS9-mitigaties 3, 4 en 5 (Claude, 2-12-2026 ~20:30, vóór enige uitkomst van deze armen)

Aanvulling op `CAS9_DOSE_PREREG_20261202.md`. Dezelfde meting en dezelfde beslisregel als bij elke arm tot nu toe:
CAS9-solo MRR@25 op de OOS-pooltests (`src/cas9_pool_test.py`: FRESHDEV 297, NP-DEV 324, BLIND 2.000), verschil per set.
**Een arm wint als het gemiddelde verschil over FRESHDEV, NP-DEV en BLIND ≥ +0,005 is en geen enkele set meer dan 0,01 slechter is.**
dev_sel wordt alleen gerapporteerd, nooit gebruikt om te kiezen. Geen export en geen inzending zonder akkoord van de eigenaar.
Alle waarden hieronder zijn vooraf vastgezet, zijn niet op de testsets gekozen en krijgen geen tweede waarde. Eén run per arm, geen seedherhaling: een verschil rond 0,005 is op deze kleine sets niet van steekproefruis te scheiden (zie het ruisvoorbehoud in het CAS9-hoofdstuk).

## Maatregel 3: trajectgemiddelde van de GROK-run (geen training)

**Idee (H):** de EMA-gewichten van de laatste epochs van een lange run met sterk gewichtsverval liggen in één bekken; het gemiddelde ervan dempt epoch-ruis (zelfde principe als de soups, maar over één traject). Geen verwachting van een groot effect.
**Kandidaten, vooraf vastgelegd (twee, geen derde):** `TRAJ_10_20` (EMA-gewichten van epoch 10 t/m 20, 11 bestanden) en `TRAJ_15_20` (epoch 15 t/m 20, 6 bestanden), gelijke gewichten, float64-gemiddelde, zelfde sleutelset (`src/trajectory_average.py`, uit het idee van `make_soup.py` dat 100% base exact reproduceerde). Uitvoer `eds1/casmi26_runs/soups/TRAJ_<bereik>.pt`; pooltest-uitvoer `runs/L350F/cas9_pool_abl_TRAJ_<bereik>.json`.
**Regel:** een kandidaat wint van **base** (cas9_30M_ep80) volgens de regel hierboven. Gerapporteerd (niet beslissend): verschil met het GROK-eindmodel en met de GROK-tussenepochs (het gemiddelde moet iets toevoegen aan het eindmodel). Twee kandidaten op dezelfde drie sets: een winnaar telt als hypothese, bevestiging vraagt een verse hold-out of BLIND apart. Als GROK is afgebroken of mislukt (operationele afbreekconditie in de GROK-voorregistratie), worden geen gemiddelden gebouwd en telt dit als "niet uitgevoerd".
**Verwachting (H):** laag, hooguit enkele procenten kans op winst: een gemiddelde van punten die allemaal onder base liggen, ligt zelden erboven. Het is vooral een diagnose van de trajectruis.

## Arm TW: instrumentgewicht timsTOF 6 in plaats van 3

**Implementatie (F):** het gewicht bestond al als env-vlag `P57T_TIMSW` (standaard 3, logregel `TIMS_W=3`; `cas9_pilot_cont.py` regel 74). Per epoch worden de timsTOF-rijen `TIMS_W-1` keer extra in de trekking opgenomen en daarna op de epochlengte afgekapt (regel ~576). Er is dus geen code gewijzigd.
**Arm TW:** exact het C0-recept (basis-trainingsset, EMA 0,9995, LR ×0,3, 6 epochs, geen mining, listwise of regularisatie, zelfde startgewichten) met alleen `P57T_TIMSW=6`. Eén vooraf gekozen waarde: het dubbele van de huidige; geen scan.
**Effect in getallen (F, uit het C0-log: 1.119.949 van 2.320.687 spectra = 48,3% timsTOF):** effectief timsTOF-aandeel per epoch stijgt van 73,7% (w=3) naar 84,9% (w=6); het niet-timsTOF-aandeel zakt van 26,3% naar 15,1%.
**Regel:** TW wint van **C0** volgens de regel hierboven; het verschil met base wordt gerapporteerd. **Risico (H):** de hoofdtest bevat ook niet-timsTOF-spectra; minder dekking van die klasse kan FRESHDEV/NP-DEV schaden. Dat is precies wat de "geen set > 0,01 slechter"-voorwaarde vangt. Verwachting: klein effect in beide richtingen, kans op winst ongeveer 15%.

## Arm MT: regularisatie van alleen de molecuultoren

**Hypothese (H, niet gemeten):** de molecuultoren (`mol_in`, `mol_res`, `mol_out`) onthoudt de 272.700 vaste molecuulkenmerkvectoren uit de training (ruwweg 0,95 train-MRR tegen 0,71 dev_sel in de A4-log) in plaats van een vloeiende afbeelding te leren, wat de rangschikking van onbekende kandidaten schaadt.
**Nieuwe env-vlaggen in `cas9_pilot_cont.py` (standaard uit, achterwaarts compatibel):** `CAS9_MOL_NOISE` (standaardafwijking van Gaussische ruis op de molecuulkenmerken, alleen tijdens training, in de hoofd-CLIP-stap; evaluatie, mining en listwise ongemoeid) en `CAS9_MOL_LR` (LR-vermenigvuldiger voor de molecuultoren, via twee AdamW-groepen; de scheduler houdt de verhouding). Hulpfuncties in `src/cas9_mt_lib.py`, CPU-unittest `src/test_cas9_mt_lib.py`.
**Arm MT (één vaste instelling): `CAS9_MOL_NOISE=0.05`, `CAS9_MOL_LR=0.1`, verder exact C0.**
**Onderbouwing van de waarden (F, gemeten op de kenmerkcache van 272.700 moleculen):** de invoer is 6.323-dimensionaal: 6.311 bits (0/1; per molecuul gemiddeld 44,9 aan-bits in R2, 59,5 in R3 en 49,5 in MACCS) plus 12 descriptoren met standaardafwijking 0,04 tot 0,69 (mediaan ≈ 0,25). Het signaal heeft per molecuul ongeveer 157 energie-eenheden. Ruis σ = 0,05 voegt 6.323 × 0,0025 ≈ 15,8 toe: ≈ 10% van de energie (amplitudeverhouding ≈ 0,3), 20% van een typische descriptor-σ en 5% van een bit. Dat is zacht: een vingerafdruk blijft herkenbaar, maar de exacte vector is geen vast punt meer. Een grotere σ zou de aan-bits zelf uitwissen; die regularisatie bestaat al apart als bit-dropout (A3) en wordt hier niet herhaald. LR-factor 0,1 (piek 3e-4 × 0,3 × 0,1 = 9e-6 voor de molecuultoren) remt het verder inprenten zonder te bevriezen; de spectrumtoren, de JEPA- en fingerprint-koppen behouden de C0-LR. Beide waarden zijn conservatief gekozen en niet getuned; er komt geen tweede instelling.
**Regel:** MT wint van **C0** volgens de regel hierboven; het verschil met base wordt gerapporteerd. Omdat ruis en LR-factor tegelijk veranderen, zegt een uitkomst niets over welke van de twee werkt; een ablatie volgt alleen bij een winst. Verwachting: kans op winst ongeveer 15 tot 20%; de hypothese zelf blijft onbewezen ook als MT wint.

## Planning (schatting, op basis van A4 ≈ 37 min/epoch op de A6000 en de AD-start 20:03)
- GPU0: A4 klaar ≈ 22:20, GROK (20 epochs) daarna, ruwweg 10 tot 12 uur plus vier pooltests; `run_cas9_traj_chain.sh` start na `[grok] all done`, bouwt de twee gemiddelden en doet twee pooltests (circa 1 uur).
- GPU1: AD ≈ 00:30 plus pooltest; `run_cas9_arms_chain.sh` start daarna: TW (6 epochs, ruwweg 3,5 tot 4 uur) + pooltest, daarna MT (idem). Verwachte uitkomsten: TW ≈ 05:00 en MT ≈ 09:30 op 3-12.
