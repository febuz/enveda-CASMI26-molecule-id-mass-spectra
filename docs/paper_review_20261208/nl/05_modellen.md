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

## 5.4 Van modelscores naar één E5-score

Voor ieder component leest de E5-bouwer de vaste featurevolgorde, controleert de beschikbare bron en normaliseert de score per kandidaatgroep. Het getoonde fragment combineert de groepsscores met een documentatieprior. E0 voegt daarna het historische M1-BIO-signaal toe. In de replay levert E1U een nieuwe volgorde op dezelfde kandidaten. Een groepsscore is dimensieloos en krijgt pas de betekenis van een kans na afzonderlijke kalibratie. Vergelijk een extra scorekanaal met een gepaarde arm waarin dezelfde rangschikker dat kanaal weglaat.

```python
        frame = frame.with_columns((sum(weights[k]*pl.col('_z'+k) for k in weights)+.15*pl.col('pop_e1')).alias('_e5'))
        frame = frame.with_columns(pl.Series('baseline', add_m1(frame, '_e5', km, .28)))
```

[E5-broncode](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/experiments/joint_matrix_20261206/prepare_e5_full.py#L174-L191) · [Modelregister en features](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L519-L609) · [Voorspellingsrijen](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L2611-L2646) · [E1U-audit](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/experiments/joint_matrix_20261206/results/e_arms_report_E1U.json)
