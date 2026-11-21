Ringskeletblootstelling van de natuurlijke-producten-ontwikkelset
=================================================================

De private Kaggle-CPU-run develuse/casmi26-scaffold-exposure versie 2
vergeleek metadata van 300 NP DEV-identiteiten met de 1.117 werkelijk
gebruikte NP TRAIN-identiteiten van de bevroren v4-rangschikker. Het
ruwere TRAIN-paneel bevat 1.200 identiteiten; 83 groepen zonder juiste
structuur in de kandidatenlijst vielen vóór de ranker-training af. De uitkomst is een
ontwerpcontrole voor volgende validatie, geen nieuwe modelscores.
De gereserveerde HOLDOUT en verborgen wedstrijdlabels zijn niet gelezen.

* Exacte InChIKey14-identiteitsoverlap: 0.
* 256 DEV-moleculen hebben een niet-leeg Murcko-ringskelet. Daarvan
  delen 80 een skelet met een NP TRAIN-molecuul; 176 hebben binnen die
  trainingsgroep een ongezien ringskelet.
* 44 DEV-moleculen zijn volgens deze methode acyclisch; ze zijn niet
  kunstmatig als één gezamenlijke skeletgroep behandeld.
* De maximale Morgan-radius-2-Tanimoto-overeenkomst met een
  NP TRAIN-molecuul heeft mediaan 0,437; 179/300 liggen onder 0,5
  en 55/300 op of boven 0,7.

Een hoge Tanimoto-waarde bewijst geen identieke structuur: dezelfde
vingerafdruk kan verschillende isomeren en connectiviteit hebben.
De bronverdeling telt bibliotheeklidmaatschappen; één molecuul kan
in meer dan één bron voorkomen, dus de brongetallen tellen niet tot
300 op. De vergelijking gaat over de gerapporteerde ranker-training;
zij certificeert niet dat elke externe kandidaatbron of elk extern
voorgetraind model vrij is van deze moleculen.

De vervolgmeting develuse/casmi26-scaffold-performance versie 3
gebruikte die drie groepen als vaste strata. De vergelijking tussen
de bevroren V4 en R+fp + prior op schone spectra laat zien:

=======================  ==========  ===========  =============  ===================
Stratum                  Klasse      V4 MRR       R+fp+prior     Verschil (95%-BI)
=======================  ==========  ===========  =============  ===================
Gezien ringskelet        1 (n=41)    0,659        0,627          -0,032 [-0,115; 0,038]
Gezien ringskelet        2 (n=80)    0,391        0,581          +0,191 [0,115; 0,273]
Gezien ringskelet        3 (n=80)    0,386        0,578          +0,192 [0,121; 0,272]
Ongezien ringskelet      1 (n=93)    0,677        0,732          +0,055 [-0,009; 0,120]
Ongezien ringskelet      2 (n=176)   0,457        0,635          +0,178 [0,126; 0,232]
Ongezien ringskelet      3 (n=176)   0,456        0,621          +0,165 [0,116; 0,218]
Acyclisch                1 (n=16)    0,638        0,688          +0,050 [0,000; 0,150]
Acyclisch                2 (n=44)    0,314        0,570          +0,256 [0,161; 0,355]
Acyclisch                3 (n=44)    0,317        0,558          +0,242 [0,126; 0,352]
=======================  ==========  ===========  =============  ===================

De intervallen zijn 4.000 gepaarde bootstrap-herhalingen over
identiteiten binnen elk stratum. De gemeten terugval bij bekende
klasse-1-ringskeletten is onzeker: het interval omvat ook winst.
Zij geeft wel aanleiding om de directe-bibliotheekroute als
beschermde vergelijking in de volgende toets mee te nemen.
Er is geen gewicht of drempel op deze resultaten geselecteerd.
De schone klasse-3-winst op ongeziene skeletten toont verbetering
binnen dit NP-DEV-paneel, geen onafhankelijke bevestiging of
officiële Kaggle-score. Voor verstoorde spectra, top-1 en
recall@25 staan alle waarden in het machineleesbare rapport.
Een volledig nieuwe bron- of skelet-holdout blijft nodig.

Bronnen: experiments/scaffold_exposure/audit.py,
reports/scaffold_exposure/scaffold_exposure_report.json en
reports/scaffold_exposure/dev_scaffold_exposure.parquet;
de prestatiebestanden zijn
reports/scaffold_exposure/scaffold_performance_report.json
en reports/scaffold_exposure/scaffold_per_identity_scores.parquet.
