Reproduceerbare ICEBERG PubChem-atlasretrieval
===========================================

Eigenaarsinstructie4 december2026: "ICEBERG PubChem atlas is permitted provided
you include the code used to retrieve spectra." Deze arm staat los van de
bevroren crossencoderproef47 en verandert geen wedstrijdnotebook.

Bronnen, op4 december gecontroleerd:

* https://iceberg-ms.mit.edu/ (publieke downloadinterface)
* https://github.com/coleygroup/msms-structure-elucidation.skills/blob/main/docs/technical-guide.md
* https://github.com/coleygroup/ms-pred (modelarchitecturen en releases)

De auteurs beschrijven de publieke ICEBERG-atlas als ICEBERG2.1-voorspellingen
voor PubChem-structuren, met op NIST23 getrainde gewichten. Publiek aangeboden
spectra zijn geen gemeten bibliotheekspectra. De eerder gebruikte MassSpecGym-
checkpointarm is een andere bron. De GLACIER-atlas is een afzonderlijke beta;
de nieuwe toestemming noemt ICEBERG en dit script vraagt expliciet iceberg.

De rookproef vraagt vooraf alleen C2H6O en C3H8O met[M+H]+ aan. Geen labels,
geen training, geen beoordeling van CASMI-kwaliteit. De URL bevat formule,
adduct en model; retrieve.py streamt maximaal32MiB per bestand, controleert
volledige MGF-blokken en numerieke pieken, bewaart de originele bytes remote,
en legt SHA256, UTC, responseheaders, aantallen en metadata vast. Alleen het
kleine ontvangstbewijs wordt lokaal teruggelezen. Standaardbibliotheek onder
python-I-S; geen pandas of modeldependencies. Alle notebookuitvoer is privé.

Reproductie: de ophaalnotebook bevat de volledige retrieve.py-bron en vaste
configuratie. Iedere toekomstige gebruikende cel moet naar die exacte
notebookversie, celatlas_retrieval_source en celatlas_smoke_execute verwijzen.
Een volgende download op dezelfde URL kan andere bytes geven: de server biedt
hier geen geverifieerde onveranderlijke checkpoint- of atlasversie. Het
originele bestand plus hash archiveren is daarom nodig voor exacte replay.

Een kwaliteitsproef volgt afzonderlijk, met bevroren kandidaatpool, expliciete
ontbrekende-atlasgevallen en gelijke scoreregels voor de basis. Rapporteer
kandidaatdekking, rangkwaliteit en doorlooptijd apart. Een atlas kan structuren
buiten bestaande gemeten bibliotheken bevatten, maar geen correcte structuur
terugvinden die buiten PubChem of buiten de opgehaalde pool ligt. De rookproef
levert geen officiële score, nieuwe G0a-goedkeuring of bewezen klasse3-winst.
