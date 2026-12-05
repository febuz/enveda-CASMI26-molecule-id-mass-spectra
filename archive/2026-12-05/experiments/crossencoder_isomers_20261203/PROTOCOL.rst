Gezamenlijke piek-graafencoder: gecontroleerde ontwikkelproeven
============================================================

Opdracht eigenaar: ontwikkel de voorgestelde proeven en voer remote controles
en training uit voordat een inzending wordt overwogen. Geen automatische
competitie-inzending. Nieuw beschrijvend onderzoekslabel, geen modelhoofdversie.

Hoofdvraag
----------

Leert gezamenlijke verwerking van gemeten pieken en de volledige molecuulgraaf
isomeren beter onderscheiden dan losse encoders bij hetzelfde trainingsbudget?
Dit is een vaste-pool-rangschikkingsproef. Generatie en verse fase3-bevestiging
worden niet uitgevoerd of als bewezen gepresenteerd.

Armen en budgetten
-----------------

Vaste bestaande V26e-top60-basis, nieuwe dualencoder, nieuwe crossencoder,
crossencoder met binnen dezelfde formule en hetzelfde adduct verwisselde trainingsspectra.
De drie nieuwe modellen starten vanaf nul, identieke beginseed en dezelfde
gemeenschappelijke encoders. Geen externe of oude checkpoints. Negatieve
kandidaten worden uitsluitend uit de toegestane trainingsstructuren gekozen.
Per trainingsidentiteit maximaal zestien moeilijke dezelfde-formule-negatieven,
gekozen op Morgan-overeenkomst uit een vooraf begrensde pool van 64. Aliassen
van dezelfde metricidentiteit zijn nooit negatief. De geschudde arm gebruikt
een andere gemeten trainingsidentiteit met dezelfde formule als donor en
dezelfde doelstructuren/negatieven als de gewone crossencoder.

4096 positieve trainingsidentiteiten, maximaal drie echte spectra per identiteit.
Formulegroepen hebben minstens twee gemeten trainingsidentiteiten, zodat
de geschudde controle exact binnen formule mogelijk is. Identiteits- en
groepsselectie is deterministisch en gebruikt alleen trainingsmetadata.

Primaire budgetvergelijking: 300 seconden training per nieuwe arm op dezelfde
GPU, inclusie batchopbouw/forward/backward, synchronisatie per stap. Rapporteer
daadwerkelijke tijden, stappen, spectra, kandidaatparen en parameteraantallen.
Bij meer dan vijf procent tijdverschil geen matched-compute-claim. Secundair:
checkpoint na exact 128 updates, dezelfde query-/negatiefvolgorde; niet kiezen
tussen tijd- en updatecheckpoint op basis van uitkomst. Parameteromvang kan
verschillen en wordt gerapporteerd; een verschil is geen zuivere isolatie van
alleen attentiontopologie. Geen rooster, vroegstopkeuze of gewichtsselectie.

Architectuur
------------

96-dimensionale tokens, vier attentionheads, twee spectrum- en twee graaflagen.
Molecuulgrafen tot 60 atomen, atoom-/bindingskenmerken, kortste-padafstanden
en ringkenmerken. Canonicaliseer zonder stereo voor tautomerisatie.
Spectra tot 96 gemeten pieken met Fouriercodering van exacte massa en neutral
loss, intensiteit en gemeten precursor/adduct/instrument/energie. Ontbrekende
energie krijgt een expliciete indicator. Geen verzonnen energie of MS1-metingen.
Crossencoder: twee wederzijdse cross-attentionlagen; dualencoder: afzonderlijke
pooling/projecties en inproduct. Expliciete attention, geen legacy MHA-fastpath.
Paars-/lijstverlies met juiste structuur op positie0 en gemaskeerde padding.
AdamW, vaste instellingen in config.json, fp32. Geleerde attention is geen
bewezen chemische fragmentverklaring.

Data- en uitsluitingsgate voor dit ontwikkelwerk
----------------------------------------------

Exacte bron train.parquet SHA9423f90e..., bevroren allowed_training_rows
SHA51660eb9... en allowed_structure_pretraining SHAf7fc050f... uit metadatafreeze
v2. Daardoor blijven alle800 nieuwe fase3-identiteiten en achtergehouden
families buiten de training. Daarbovenop alle300 bestaande evaluatie-identiteiten
canoniek verwijderen uit positieve EN negatieve trainingsrollen. Geen decoder-
of encoderpretraining buiten dit gecontroleerde corpus. Modelleer de baseline-
uitsluitingen eerlijk: de nieuwe dualencoder is een opnieuw getrainde controle;
de oude V26e-uitvoer blijft uitsluitend een operationele vergelijking.

De nieuwe ontwikkelgate vereist nul identiteit-/rijoverlap en gehashte bron,
configuratie en voorbereidingsartefacten vóór training. De eerdere volledige
fase3-G0a/provenancegate blijft open; deze proef versoepelt of passeert die niet.
Geen nieuwe fase3-DEV/CONFIRM-labels lezen. Van de oorspronkelijke wedstrijddata
worden uitsluitend geselecteerde trainings-/bestaande evaluatierijen ingelezen;
geen BLIND/R3EVAL-contextlabels of voorbeeldtest voor modelkeuze.

Evaluatie
---------

Exact dezelfde600 groepen/300 identiteiten en kandidaten als de vaste replay.
Primaire uitsplitsing108 non-MSG-identiteiten, klasse3-MRR25; alle afwezige
waarheden nul. Non-MSG is geen bewezen cataloguszwart cohort. Klasse2 apart
en alle300 identiteiten descriptief. Klasse2 eerste bronrij-spectrum; klasse3
maximaal vier geassocieerde spectra, in oplopende bronrijvolgorde. Alleen
[M+H]+/[M-H]- in deze pilot. Onondersteunde/lege queries en formulegroepen
met ongeldige grafen behouden de basisvolgorde en blijven in de noemer.
Binnen formuleposities wordt de nieuwe directe compatibiliteit gebruikt;
geen achteraf gekozen fusiegewicht met de oude basisscore.

Eén vooraf gekozen hoofdarm: crossencoder op het tijdsbudgetcheckpoint.
Meet gepaard tegen basis, dualencoder en geschudde controle. Canonieke-
identiteitsbootstrap10000draws, 95%-intervallen; geen volledige
hertrainingsonzekerheid. Ontwikkelgate: klasse3 tegen basis minstens+0,010,
95%-ondergrens>0; ook positieve ondergrenzen tegen dual en geschud; klasse2
tegen basis95%-ondergrens>=-0,005. Updatecheckpoint blijft secundair.
Bij falen geen retuning op de uitslag. Ook een geslaagde DEV-gate is geen
onafhankelijke bevestiging en geeft geen recht op een competitie-inzending.

Remote uitvoering
-----------------

Colab CPU bereidt private artefacten voor. Kaggle CPU toetst de architectuur:
padding-, piek-/atoompermutatie-, batch-, gradient- en gevoeligheidschecks.
Geen model/data-experimenten op de laptop. Geisoleerde omgeving zonder pandas;
Polars en Arrow/native Parquet voor tabellen. Colab GPU traint de drie armen.
Kaggle GPU krijgt later exact dezelfde checkpoints voor platformpariteit;
een CPU-check of geaccepteerde wachtrij is geen GPU-validatie.

De GPU-worker heeft een harde supervisorlimiet3600s en bewaart checkpoints
per arm. De drie trainingsfasen samen900s exclusief inferentie/omgeving.
Private remote archivering plus SHA-readback voordat onze Colab-VM vrijkomt.
Geen jobs van andere agents stoppen en geen wijzigingen aan productiecode.
