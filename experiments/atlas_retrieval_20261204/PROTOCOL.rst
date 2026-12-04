Reproduceerbare ICEBERG PubChem-atlasretrieval
===========================================

Werkitem: https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/issues/54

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

Uitkomst van de vaste rookproef
------------------------------

KaggleCPU develuse/casmi26-iceberg-atlas-retrieve-20261204/1: COMPLETE/PASS.
C2H6O:30 spectra,8250 bytes, SHA256
822caca09ebd129ba23b513e2e53051cab6ebc365f88e4af71e60e4bb7abef50.
C3H8O:48 spectra,13776 bytes, SHA256
c38f5f235f36193135991c9c04630b19e17d2315161bbe21f8617e6f78a24b5f.
Exacte bron/configuratie van de notebook zijn teruggelezen. Beide originele
MGF-bestanden blijven in de private remote notebookuitvoer. Alleen het kleine
ontvangstbewijs en broncode zijn lokaal. Geen kwaliteitsproef uitgevoerd.
De server meldt voor beide bestanden Last-Modified12 februari2026; dit is
geen geverifieerde modelrelease. De auteursbeschrijving ICEBERG2.1 blijft
daarom een herkomstvermelding, geen vastgestelde checkpointidentiteit.
