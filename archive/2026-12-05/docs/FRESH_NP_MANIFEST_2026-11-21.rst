Nieuwe toetsgroep voor natuurlijke producten
=============================================

Een private Kaggle-CPU-run heeft vóór nieuwe modelscoring een
metadata-only manifest bevroren. Versie 2 koos 1.000 DEV-identiteiten
en 200 gesloten CONFIRM-identiteiten uit 22.014 geschikte natuurlijke
producten met publieke spectra. Geen ranglijsten, modelscores of
verborgen wedstrijdantwoorden zijn gebruikt voor de keuze.

De 200 CONFIRM-identiteiten hebben ieder een uniek Murcko-ringskelet.
Geen van deze skeletten komt voor bij de 1.117 werkelijk gebruikte
R+fp-trainingsidentiteiten of in de nieuwe DEV-groep. De vijf
querybibliotheken RIKEN, GNPS, MassBank, MoNA en MS-DIAL leveren
elk 40 CONFIRM-identiteiten. Uit de historische v4-groepen zijn
1.910 identiteiten uitgesloten; 120 apart geauditeerde en 156
oorspronkelijke validatie-identiteiten zijn eveneens uitgesloten.

De DEV-groep is 1.000 identiteiten groot. De bronverdeling is
RIKEN 200, GNPS 261, MassBank 200, MoNA 200, MS-DIAL 85,
Spectraverse 53 en Masaryk 1. De bronspreiding is vooraf gekozen,
met een vaste hash voor de rest. Versie 1 had een scheve
CONFIRM-bronverdeling en is vóór enige scoring vervangen. De
selectiehash is bij de wijziging gelijk gehouden.

De huidige vingerafdruknetwerken kunnen deze nieuwe identiteiten
in hun voortraining hebben gezien. Het meegeleverde bestand met
1.200 sleutels moet daarom worden uitgesloten bij een volgende
training, in alle architectuurzoektochten en eindtrainingen.
Pas na controle van die exclusie en na één bevroren keuze kan
CONFIRM als nieuwe bevestiging worden gebruikt. Ook dan test
deze selectie bron- en skelettransfer binnen de bestaande
COCONUT-kandidatenruimte: zij bewijst geen herkenning van
structuren buiten de catalogus.

Artefacten: reports/fresh_np_manifest/fresh_np_manifest.parquet,
reports/fresh_np_manifest/fresh_np_exclude_keys.json en
reports/fresh_np_manifest/fresh_np_selection_report.json.
De selectieregel staat in experiments/fresh_np_manifest/select.py.
