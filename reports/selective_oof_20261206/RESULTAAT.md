# Selectieve ranking — remote DEV-replay, 6 december 2026

Kaggle `develuse/casmi26-selective-oof-20261206/1`: COMPLETE. De geauthenticeerd
teruggelezen bron is byte-identiek aan `replay.py`, SHA-256
`ee8d8342b893c57225a96becb1b0df30b78f66dd741a820969b1765f2cfba9db`.
Het rapport heeft SHA-256
`fb7b0c50b351883ea6021e5f82bc2ab8a43c869fb25902bd479432cfde89a91b`.
De preregistratie en code zijn vóór de run vastgelegd in commit `fd7367d`.

Op hergebruikte V26e-dev, 108 non-MSG exact-key-identiteiten per klasse,
zijn klasse 1 en onafhankelijke alias-/trainingsuitsluiting niet vastgesteld.
De 5 folds groeperen beide klassen per identiteit, niet per scaffold.
90%-intervallen zijn gepaarde identiteit-bootstrapintervallen, descriptief
op dit eerder gebruikte paneel. Dit is geen V39s-replay of releasebewijs.

| Grootheid | Klasse 2 | Klasse 3 |
|---|---:|---:|
| Waarheid buiten top 60 | 18/108 | 38/108 |
| Baseline recall@25 | 85/108 | 62/108 |
| Baseline MRR@25, alle queries | 0,50352 | 0,23151 |
| Baseline MRR@25, gegeven aanwezigheid top 60 | 0,60422 | 0,35719 |
| Geleerde OOF-combinatie, delta MRR@25 | +0,00255 [-0,00393; +0,01214] | +0,00014 [-0,00058; +0,00110] |
| Rang 1 altijd beschermd, delta MRR@25 | -0,00208 [-0,00512; -0,00005] | +0,00014 [-0,00058; +0,00110] |

Geleerde rangschikking had respectievelijk 2 winst/4 verlies en 3 winst/3
verlies; het rapport bevat geen afzonderlijk gepaard interval tegen de shuffle.
De vaste gap-uitzondering resulteerde op dit paneel in dezelfde score als de
geleerde arm. De methode gebruikt bestaande ICE/GL-cosines, geen nieuwe
modelinferentie. De pool is vast: recall@60 verandert per definitie niet.
Niet promoveren of hyperparameters op dit paneel aanpassen.

Werkelijke ontbrekende onderdelen: expansie van kandidaten buiten top 60 in een
productiegetrouwe retrieval-run; klasse 1; OOF op PubChem/COCONUT/analoge panelen
en onafhankelijke canonieke/scaffoldgescheiden bevestiging. De
reachability-proef op eigen DEV vond 2.590/2.705 waarheden binnen 10 ppm,
2.618/2.705 binnen 20 ppm en 2.626/2.705 binnen 50 ppm, maar mat geen
productiepipeline of leaderboardeffect (zie
`reports/reachability_dev_20261206/RESULTAAT.md`).

De later afgeronde eigen-FP-trainingsrun v2 leverde het single-checkpoint
stap 11.409 (`TRAINED_UNPROMOTED`). Een aparte, vooraf geregistreerde Kaggle-CPU
meting met echte piekarrays van een andere identiteit (zelfde adduct,
instrument en mode; dichtstbijzijnde beschikbare massa) is nu afgerond op
2.534 eigen DEV-groepen. S1 top-1 was 49,37%, tegenover 14,56% voor de
wrong-spectrum-arm en 17,36% voor nul pieken. De paired 90%-intervallen voor
S1 minus wrong en S1 minus zero waren respectievelijk [+32,72; +36,97] en
[+29,82; +34,37] procentpunt. Dit toont spectraalsignaal op de eigen DEV-pool,
maar is geen klassepanel, geen production-PubChem-retrieval en geen
leaderboardeffect; de controle liet geen maximumafstand voor de donor toe
(zie `reports/matched_spectrum_control_20261206/RESULTAAT.md`).

De eerste uitvoering gebruikte de Kaggle-standaardomgeving. Een tweede CPU-run,
`develuse/casmi26-selective-oof-isolated-20261206/1`, herhaalde dezelfde
bron in een apart interpreterpad zonder pandas, met numpy 2.2.6, polars 1.35.2
en scipy 1.15.3. Beide rapporten zijn byte-identiek (SHA hierboven); ook de
queryrijen zijn byte-identiek. Dit is omgevingsreproductie, geen nieuwe cohort-
of modelvalidatie.
De A2/A4 CAS9-hermetingen op node2 faalden met een pandas-assertie en zijn geen
kwaliteitsbewijs. De Kaggle-own-FP-training v2 draait nog; wacht op beide
checkpoints en een volledig rapport voordat de apart gepreregistreerde engine-2
ranker met zijn spectrumshuffle en verdere controles wordt uitgevoerd.
