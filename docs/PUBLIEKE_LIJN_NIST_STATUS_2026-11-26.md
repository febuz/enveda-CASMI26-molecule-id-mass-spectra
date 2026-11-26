# Publieke 0,46–0,50-lijn: NIST-status en wat ons tegenhoudt

Claude, 26-11-2026, ±23:00 UTC. De forumthreads zijn gelezen met `render-page` (headless Chrome). Vraag van de eigenaar: heeft het publiek op Kaggle vastgesteld of de hoog scorende publieke set of het publieke model NIST bevat? En zo niet, wat weerhoudt ons ervan het ook te gebruiken?

## Wat het forum en de host zeggen

* **De host** (gepinde thread 750330, David Healey):
  * NIST is niet toegestaan, inclusief afgeleiden zoals modelgewichten;
  * open data met een niet-commerciële licentie (CC-BY-NC) mag sinds ±8 dagen wel;
  * de host behoudt zich het recht voor om alle oplossingen te controleren en overtreders te verwijderen.
* **De host over publieke checkpoints** (750330, Marie Killian, ±5 dagen geleden): "You may use a publicly shared checkpoint, but you remain responsible for ensuring that the training code and permitted data are available and that the model and final solution are reproducible."
* **Over de fp-modellen van prvsiyan** (750330, deelnemer). `casmi26-fp-models-v2` (`fp_single_s2.pt`, `fp_merged_m1.pt`) zit in de meeste publieke notebooks boven 0,46.
  * De trainingsscripts zijn openbaar (github.com/cubres/enveda-casmi-2026).
  * Een hertraining geeft geen byte-gelijke uitkomst.
  * Van `casmi26-ranker-features` is de code voor de FP-logit-invoer niet openbaar.
* **Overzicht van hostantwoorden** (thread 748270), met wat mag:
  * `train.parquet` en modellen die erop getraind zijn;
  * MassSpecGym, GLACIER/ICEBERG, DreaMS en CFM-ID 4;
  * nieuwere GNPS-, MassBank- en MoNA-releases, en GNPS-NIST14-MATCHES;
  * PubChem en COCONUT.

  Niet toegestaan: NIST, modellen die erop getraind zijn, en nieuw gemaakte NIST-afgeleide datasets.
* **Tussenproducten** (verwijzing in thread 745134 naar de richtlijn van 30-10, topic 753662): een oplossing kan worden gediskwalificeerd als de modellen die vooraf gebouwde tussenproducten maakten verboden data gebruikten.
* **Geen enkele thread stelt vast dat de publieke 0,46–0,50-lijn NIST bevat, en ook niet dat ze NIST-vrij is.** Er is gewoon niets over vastgesteld.
* **De eigen auditrepo van die lijn** (cubres/enveda-casmi-2026) noemt bij een deel van de datasets "private inputs and unresolved provenance". Bij een notebook van 0,456 blijven de versie- en licentiecontroles van de invoer uitdrukkelijk open. Op het hoogste niveau van de repo staat geen licentie.

## Eigen eerdere controle (AUDIT, 23-11)

* De metadata van alle 13 publieke datasets van het notebook van 0,496 noemen geen NIST. Dat is nodig, maar niet doorslaggevend: de trainingsdata van de e1/DLM-checkpoints zijn onbekend.
* Twee datasets hebben een CC-BY-NC-SA-licentie. Dat bezwaar is inmiddels vervallen, want de host staat zulke licenties nu toe.

## Wat ons tegenhoudt

1. **Het eigen besluit van de eigenaar** van 21-11: zero-trust en geen fork in een inzending. Op 23-11 is de fusieroute aangehouden tot 14-12, en alleen als er dan GPU-capaciteit over is. Dit is de belangrijkste rem, en alleen de eigenaar kan hem opheffen.
2. **Reproduceerbaarheid is onze verantwoordelijkheid.** Volgens de host moeten trainingscode en toegestane data beschikbaar zijn. Bij een deel van de publieke invoer ontbreken code (de FP-logit-invoer) of herkomst (de "unresolved provenance" uit hun eigen audit). Dat is een risico op diskwalificatie of op verlies van prijs- en medaille-geschiktheid.
3. **NIST is niet uitgesloten, alleen niet gevonden.** Bij tussenproducten van modellen met verboden trainingsdata telt dat al als overtreding.
4. **Gedeeld risico.** Blijkt één onderdeel van de lijn later niet toegestaan, dan vallen alle notebooks die het gebruiken tegelijk weg.
5. **Looptijd.** Het notebook van 0,496 gebruikt zelf 8,2–8,8 uur. Samen met onze engine past dat alleen in 9 uur met strakke tijdgrenzen, zoals in het fusieontwerp van 21-11.

## Advies

* **Herbouwen in plaats van overnemen.** De trainingsscripts van de fp-modellen zijn openbaar. Na review van de code hertrainen we die architectuur zelf op `train.parquet`, op Colab of de server. Dat is uitdrukkelijk toegestaan ("train.parquet and models trained on it: yes").
  * Zo krijgen we vermoedelijk het grootste deel van de kwaliteit van de 0,46+-lijn, met eigen herkomst die per constructie reproduceerbaar is.
  * Dit past binnen zero-trust: verklaard en zelf herbouwd.
* **Daarnaast een begrensde herkomstaudit** van de 15 invoerbronnen van het publieke topnotebook: versie-hashes, trainingsdata per checkpoint en licenties. Is alles schoon, dan kan de eigenaar beslissen of de fusieroute eerder opengaat.
