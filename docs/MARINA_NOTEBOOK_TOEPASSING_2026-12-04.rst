MARINA-DB in het modelnotebook
=============================

Eigenaarsopdracht: vermeld MARINA-DB in ons notebook en pas de bron toe.
Werkitem55; code in experiments/marina_apply_20261204.

De actieve toepassing
--------------------

De adapter berekent een aanvullende MS/MS-overeenkomst voor kandidaten uit
de gepubliceerde V39o-basis. Hij leest de echte queryspectra en het afgeleide
MARINA-massabestand, zoekt passende[M+H]+/[M-H]-voorspellingen en koppelt
structuren via de officiële RDKit2026.03.3-metricidentiteit. Hij gebruikt geen
NMR en laadt geen MARINA-checkpoint. De voorspelde spectra worden nergens
als gemeten bibliotheektreffers aangemerkt.

Binnen formulegroepen worden alleen kandidaten met een score onderling
herordend. Gewichten en scoreregels liggen vast in PROTOCOL.rst. Gemeten
library-locks blijven behouden; de kandidaatset verandert niet. Het rapport
marina_application.json telt dekking, gewijzigde lijsten, rang1-wijzigingen,
ontbrekende ondersteuning en de bron-/uitvoerhashes. Een zichtbare-test-
toepassing is geen kwaliteitsmeting en levert geen officiële score op.

Notebook en bronvermelding
-------------------------

build_notebook.py maakt de volledige variant MARINA-V39o-integrated op basis
van de exact teruggelezen gepubliceerde V39o/v1-bron. De nieuwe cel
marina_attribution noemt Tong et al., Zenodo23467495,
DOI10.5281/zenodo.23467495 en CC BY-NC4.0, en beschrijft de afleiding.
De cel marina_apply verwijst naar de replicator, Git-commit, notebookhash
en het exacte private asset. Daarna controleert zij de database-/adapterhash
en roept daadwerkelijk marina_apply aan. Geen optionele of uitgeschakelde hook.

De nieuwe volledige notebookbron komt onder
experiments/marina_apply_20261204/kaggle/casmi26-marina-v39o-integrated-20261204/.
Die generatie vereist eerst een werkelijk geverifieerd private-assetreceipt;
een nog niet gemaakte dataset of onbekende hash kan dus niet als klaar worden
weergegeven. De builder start geen GPU-run en dient niets in.

De bestaande V39p/V39q-bronnen van Gemini worden niet gewijzigd. De afzonderlijke
adapter en broncellen kunnen in de eerstvolgende volledige variant worden
opgenomen; daarvoor is geen dubbele GPU-proef nodig. Dezelfde versie wordt
niet op Colab en Kaggle herhaald.

Herkomst en grenzen
------------------

De remoteCPU-worker controleert de volledige MARINA-DB-raw.zip aan de vaste
SHA256 uit de auteursrelease en bouwt uit iceberg_pos.jsonl.gz en
iceberg_neg.jsonl.gz een SQLite-massa-index. Hij leest geen NMR-bestanden
en voert geen auteursmodelcode uit. prepare_marina.ipynb bevat exact dezelfde
scripts en download-/controlecode voor reproductie. De oorspronkelijke
attributie, niet-commerciële voorwaarden en bronlinks blijven bij het private
asset en in de notebookcellen aanwezig.

De voorspellingen kunnen geen kandidaten toevoegen die niet al in onze
kandidaatset staan. Ontbrekende collision-energy-informatie wordt niet als
bekende of overeenkomende energie behandeld: deze extra score is expliciet
CE-agnostisch. Een toekomstige kwaliteitsmeting moet worden onderscheiden
van kandidaatdekking, technische uitvoering en officiële competitieresultaten.

Uitvoeringsstatus
----------------

De broncode en preregistratie zijn gepubliceerd. De eigen ColabCPU-worker
bouwt de data-index, voert betekenisvolle contractcontroles uit en past de
scores toe op gepinde voorbeeldinvoer en V39o/v1-uitvoer. De werkelijke status
staat in reports/marina_apply_20261204/state.json; resultaten en private
hashreadback worden pas na voltooiing als geslaagd vermeld. Er is geen nieuwe
GPU-run gestart en geen officiële inzending gedaan.
