MARINA-DB toepassen, werkitem55
=============================

Eigenaarsopdracht: "Prima zorg voor vermelding in ons notebook en pas het toe."
Data: Tong et al., Zenodo23467495, DOI10.5281/zenodo.23467495, CC BY-NC4.0.
Codebron van auteurs is MIT; deze nieuwe adapter gebruikt eigen code en draait
geen MARINA-trainings- of modelcode. Geen NMR of checkpoint vereist.

Gebruik de oorspronkelijke iceberg_pos/neg-voorspellingen uit MARINA-DB-raw.zip,
een herleidbare input van MARINA-DB. Exacte SHA256 uit de geverifieerde
MARINA-code-release/download.sh:
12087760193b0fe107eb123046c53da2deea15695c28167d4e736665a7863c1a.
Een eigen remoteCPU-worker bouwt een massaal doorzoekbare SQLite-index. Grote
data blijven remote; het afgeleide asset blijft prive met oorspronkelijke
CC BY-NC-attributie. Geen verificatie met slechts ongelezen checksums claimen.

Toepassing: alleen werkelijke[M+H]+/[M-H]-queryspectra, geen adductrelabeling.
Candidate lookup via exacte neutrale massa, daarna de RDKit2026.03.3-metric:
stereo verwijderen, tautomeer canonicaliseren, InChIKey14. Voor iedere kandidaat
gemiddelde sqrt-cosinus over aanwezige voorspellingen en queryspectra. Precursor
wordt aan beide zijden verwijderd; tolerantie max(0,01Da,10ppm). De bron heeft
mogelijk geen expliciete CE: deze toepassing is dan CE-agnostisch, geen claim
van passende botsingsenergie. Ontbrekende dekking wordt apart geteld.

Vaste fusie: binnen dezelfde-formulegroep alleen gescoorde kandidaten onderling
herordenen met z(-log(rank+1))+0,25z(MARINAcos). Minstens2 gescoorde kandidaten;
alle andere slots blijven staan. Gemeten-library-lock beschermt de hele lijst.
Geen kandidaten toevoegen, geen labels lezen, geen gewichten achteraf kiezen.
Dus kandidaatbeschikbaarheid blijft gelijk; alleen rangorde kan veranderen.

RemoteCPU voert betekenisvolle cosine/identity/lock/fallback-contracten en een
echte toepassing op de gepinde V39o/v1-uitvoer uit. Dit bewijst aansluiting en
werkelijk gebruik, geen kwaliteitswinst. Er start hiervoor geenGPU-run. De
volledige nieuwe notebookvariant krijgt dezelfde actieve broncel en asset-
verificatie naast de ongewijzigde gepubliceerde V39o-basis. Geen dubbele
GPU-notebook, geen officiele inzending of ongetoetste promotie.
