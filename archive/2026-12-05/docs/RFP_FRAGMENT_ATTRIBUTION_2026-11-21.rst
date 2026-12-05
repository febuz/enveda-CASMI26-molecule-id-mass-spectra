Fragmentbewijs bovenop de huidige rangschikker
==============================================

Uitkomst op 21 november 2026
----------------------------

De eerder succesvolle fragmentregel op V5 geeft geen winst bovenop
R+fp met de PubChem-prior. De private Kaggle-CPU-run
develuse/casmi26-rfp-fragment-dev versie 2 is voltooid. Hij laadde
uitsluitend 300 NP-DEV-identiteiten uit de v4-panelen, gebruikte de drie
bevroren R+fp-rangschikkers en las de gereserveerde HOLDOUT niet.
De bronhash van de remote worker is gelijk aan de lokale bronhash.

==================  =======================  =========================
Variant             Schone primaire proxy    Verstoorde primaire proxy
==================  =======================  =========================
R+fp                 0,56051                  0,51613
R+fp + fragment      0,56078                  0,53271
R+fp + prior         0,62712                  0,60633
R+fp + prior + frag  0,62605                  0,60360
==================  =======================  =========================

De schone winst van de prior bovenop R+fp is +0,06660, terwijl de
fragmentregel bovenop de prior -0,00107 oplevert. Voor verstoorde spectra
zijn deze verschillen respectievelijk +0,09019 en -0,00272. De primaire
proxy combineert vooraf vastgelegde klassegewichten; het is geen officiële
Kaggle-score. De referentie R+fp + prior reproduceert exact de eerder
gerapporteerde primaire proxy in het onafhankelijke popdev-script.

De gepaarde klasse-2-MRR bij schone spectra gaat door de fragmentregel
van 0,61138 naar 0,60759 (verschil -0,00379, 95%-interval
[-0,01657; 0,00882], n=300). Klasse 1 stijgt van 0,69857 naar
0,69985 (+0,00128, interval [-0,00213; 0,00637], n=150). Bij
verstoorde spectra verschillen de klassen eveneens zonder overtuigend
positief interval. De klassetabellen, top-1, recall@25, alle gepaarde
intervallen en de drie alternatieve klasseproxies staan in het ruwe
rapport. Fingerprint-RMSE is hier niet gemeten omdat deze proef alleen
de eindrangschikking verandert.

Besluit
-------

De vooraf beschreven promotievoorwaarde faalt: de primaire proxy daalt
voor schoon en verstoord, en geen positieve ondergrens voor gepaarde
MRR is aangetoond. De fragmenttoevoeging wordt daarom niet
opgenomen in de finale kandidaat. Het positieve V5-resultaat
(+0,01175 op zijn oude DEV-panel) draagt niet vanzelf over op de
sterkere R+fp + prior-referentie. Dit is een negatieve
attributiemeting, geen weerlegging van het fragmentkenmerk in andere
modellen.

Een nieuwe onafhankelijke bron- of skelettoets blijft nodig. Deze
300 identiteiten zijn eerder voor methodeontwikkeling gebruikt;
herhaald gebruik geeft geen onafhankelijke bevestiging van de
generalisatie naar verborgen wedstrijdmoleculen. De officiële
publieke score van V5/V5b was bij laatste controle 0,284; voor
R+fp + prior of de fragmentvariant is hier geen officiële
inzending gedaan.

Artefacten: reports/rfp_fragment_dev/rfp_fragment_dev_report.json,
reports/rfp_fragment_dev/source_manifest.json,
experiments/rfp_fragment_dev/audit.py en de private Kaggle-run
https://www.kaggle.com/code/develuse/casmi26-rfp-fragment-dev.
