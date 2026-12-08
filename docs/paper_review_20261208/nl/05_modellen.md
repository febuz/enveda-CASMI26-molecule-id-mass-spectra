# 5. Modellen, features en gecontroleerde zelfverbetering

## 5.1 Actieve kanalen aantonen

Claim C10. Een lijst van UltraMS, DreaMS, MIST, JESTR, ICEBERG en GLACIER is geen werkzaam ensemble. Iedere scorer moet een exact checkpoint, preprocessingcontract en scoretabel op de gezamenlijke kandidaatidentiteit leveren. De eerdere rapportage van L2_tims noemt T = 0,850 en ALL = 0,767 in AgentBus 2072. Zonder dezelfde datasetdefinitie, kandidaatruimte en metriek zijn deze getallen geen officiële MRR en geen bewijs dat 0,80 al dichtbij is.

De historische panelrapportage noemt 59 van 84 behouden features, R3DEV 0,6608 en FRESHDEV 0,4578. Voor R3DEV circuleren baselines 0,4405 en 0,4419. Daarom blijven ongeronde verschillen en significantie onbevestigd totdat de gepaarde query-uitkomsten beschikbaar zijn. Een bootstrapfractie positieve verschillen van 1,0 is niet automatisch een frequentistische p-waarde van 1,0. FRESHDEV dat herhaaldelijk modelkeuzes beïnvloedt is ontwikkeldata, geen onaangeraakte confirmatieset.

## 5.2 Features die nieuwe informatie kunnen toevoegen

Spectrale kenmerken omvatten massa-afwijking, gematchte intensiteit, neutral-loss-dekking en energieafhankelijke fragmentconsistentie. Structuurkenmerken omvatten fingerprints en formulecompatibiliteit. Aanvullende kanalen leveren forward-spectrumscores, analoge steun, instrumentcontext en biologische priors. Sla bronfamilie en beschikbaarheid op. De correlatie tussen twee kanalen is zelf informatief over redundantie.

Interactiefeatures worden gericht gemaakt: forward-score maal fingerprintovereenkomst, adduct maal neutral-loss-steun, modelonenigheid maal bibliotheekmarge, en populariteit maal spectrale steun. Voeg niet blind alle producten toe. Train transformaties op TRAIN en selecteer families op gegroepeerde OOF. Hogere momenten van de piekverdeling kunnen spreiding, scheefheid en kurtosis beschrijven; normalisatie, m/z-bereik en piekselectie moeten vastliggen. Een meetprotocolverschil kan zulke momenten anders domineren dan chemie.

Maak negatieve controles: spectrum shuffelen binnen een formulegroep, alleen een prior gebruiken, een kanaal permuteren binnen een query en een hele gedeelde bronfamilie weglaten. Als een biologisch of neuraal kanaal dezelfde winst zonder het juiste spectrum behoudt, kan de winst vooral een prior of lek zijn. Dat is een andere verklaring dan betere fragmentatieherkenning.

## 5.3 Zelfverbetering met een bevroren beslisgrens

De leerlus bewaart OOF-voorspellingen, zoekt moeilijke negatieven en groepeert fouten naar generatieverlies, selectieverlies en rangverlies. Isomere of isobare negatieven worden uit de TRAIN-pool gemijnd. Gebruik evaluatielabels niet om trainingsnegatieven of generatiegrammatica achteraf gunstig te kiezen. Pseudolabels blijven voorspellingen met eigen herkomst en gewicht.

Een confidence-model voorspelt op OOF de kans op een correcte top-1 onder het vastgelegde kandidaatbeleid. Meet kalibratie en risico versus dekking per instrument en conditie. Een hoge marge is geen universele waarschijnlijkheid. De beslislaag mag goedkope hoge-zekerheidsgevallen afhandelen en dure scorers op onzekere gevallen richten, maar alleen met gemeten foutkosten, gemeten tijdwinst en een algemene fallbackroute.

Iedere promotie vraagt dezelfde bevroren vergelijking: extra juiste kandidaten, behouden juiste eerste plaatsen, verloren eerste plaatsen, delta-MRR, interval en rekentijd. Geen model promoveert doordat tien varianten zijn geprobeerd en alleen de gunstigste DEV-uitkomst wordt getoond. Een nieuwe onafhankelijke confirmatieset wordt één keer gebruikt nadat de selectieprocedure vastligt.
