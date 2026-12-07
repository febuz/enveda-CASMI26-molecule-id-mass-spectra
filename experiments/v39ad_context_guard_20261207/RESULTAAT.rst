V39ad voorbereidingsresultaat, 7 december 2026
============================================

Status: module gebouwd en functioneel getoetst; metadataaudit afgerond.
GEEN kwaliteits-/promotie-GO, geen live notebook of inzending.

Negen remoteCPU-contractgroepen PASS: chunkinvariantie, polariteitsmasker,
exact adduct, onbekende context/abstentie, conflicten, deterministische ties,
dubbele bronrijen, Tanimoto-overdracht en ontbrekende buren. Geen GPU gebruikt.

Metadataaudit:32vooraf hash-geselecteerde FRESHDEV-querygroepen, één bruikbaar
spectrum per groep. Bestaande Search-checkpointb5975a24 en bestaande vectors,
gehashte bibliotheekreceipt. Bibliotheek1013082rijen na cohortbrede raw-key-
uitsluiting. Dat is strenger dan deploy; canonieke aliassen niet gecertificeerd.
De hele audit duurde43.596s CPU, de retrieval9.214s. Geen pandas.

Alle drie policies leverden8192buren (32maal256):

* Onbegrensde basis:2705buren met andere ionisatiemodus,3968met ander adduct.
* Modusfilter:0andere modus,1924ander adduct.
* Modus+exact-adduct:0andere modus,0ander adduct.

331bibliotheekrijen hadden tegenstrijdige modus/adductmetadata en zijn als
onbekend behandeld. Ze kunnen geen bekende-contextmatch worden. De index-
metadata worden niet aan verborgen labels aangepast.

Deze aantallen tonen een werkelijk uitvoerbaar contextverschil en behouden
retrievaldekking op deze sample, geen onjuiste identificaties of gemeten
MRR-verbetering. Cross-mode embeddings kunnen bruikbare chemische informatie
dragen. De primaire M1-rankingproef is nog niet uitgevoerd. Ruwe spectrumdata,
vectors en checkpoints zijn niet naar de laptop gekopieerd of in Git gezet.

Vervolg: alias-veilige kandidaat-/labelpool bouwen, M1 vsB0 vooraf vastgelegd
per klasse vergelijken, identity-clusterintervallen en runtime op dezelfde
pool; daarna nieuwe OOF-meta-ranker en onafhankelijke bronreview. De module
vervangt bij een gunstige uitkomst alleen de Searchfamilie; geen extra stem.
Rijke bronstructuren blijven behouden en finale25zijn metric-uniek.
