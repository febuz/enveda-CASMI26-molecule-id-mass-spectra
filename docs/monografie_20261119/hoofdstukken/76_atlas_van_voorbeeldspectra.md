# Atlas van voorbeeldspectra

Dit hoofdstuk verzamelt voorbeeldspectra die de begrippen uit de andere hoofdstukken zichtbaar maken. Alle spectra komen uit de trainingsdata van de wedstrijd en zijn op Kaggle getekend met eigen code (`make_spectrum_figures.py`). De ruwe data verlaten Kaggle niet. Per spectrum staat welk hoofdstuk het begrip uitlegt.

## De anatomie van een spectrum

![Figuur 76.1. Een MS/MS-spectrum met de precursor (oranje) en bij de vijf sterkste fragmenten de m/z en het neutrale verlies Δ tot de precursor. Rechts de structuur.](figuren/spec01_anatomie.png)

Een tandemmassaspectrum ontstaat in drie stappen:

1. Het molecuul wordt geïoniseerd, meestal geprotoneerd tot $[\mathrm{M+H}]^+$.
2. Het ion wordt geselecteerd op zijn massa, de precursor.
3. Het ion wordt met een botsingsgas in stukken gebroken.

Elke piek is een fragment met massa $m_k$. Het **neutrale verlies** $\Delta_k = m_{\mathrm{prec}} - m_k$ is vaak informatiever dan de fragmentmassa zelf. Bekende verliezen zijn $\mathrm{H_2O}$ (18,011 Da), $\mathrm{CO}$ (27,995 Da), $\mathrm{CO_2}$ (43,990 Da) en een hexose (162,053 Da). Ze verraden functionele groepen en suikers.

## Adducten als latente toestand

![Figuur 76.2. Eén stof als protonadduct (boven) en als natriumadduct (onder). Het natriumadduct fragmenteert veel minder.](figuren/spec09_adducten.png)

De lading zit bij $[\mathrm{M+H}]^+$ op een proton dat kan migreren en breuken in gang zet. Bij $[\mathrm{M+Na}]^+$ zit de lading op een natriumion, dat zich aan zuurstofatomen bindt en niet migreert. Dezelfde stof geeft daardoor een heel ander spectrum. Voor de modellen is het adduct een verborgen variabele die de afbeelding van structuur naar spectrum bepaalt. Hoofdstuk 73 behandelt dit uitgebreid.

## Overzicht: waar staat welk voorbeeld

| Figuur | Begrip | Hoofdstuk |
|---|---|---|
| Spiegelplot van een sterke treffer | cosinus, drempel τ = 0,7, klasse 1 | 49, 74 |
| Twee isomeren met gelijkend spectrum | klasse 2, waarom de rangschikker wint | 49, 52 |
| Energiereeks van één molecuul | energieas, RRKM-afbraak, precursoroverleving | 58, 70 |
| Testmolecuul bij 20/40/60 eV | experts per energie met poort | 58 |
| QEC-1 op twee spectra | herhalingscode, syndroom, drempel bij drie kopieën | 58, 74, 75 |
| Zoom met vier binbreedtes | binmatrix B, resolutie tegen robuustheid | 58, 74 |
| Lage en hoge entropie | spectrale entropie H | 15, 74 |
| Verstoring | foutmodel van de klassentoets | 14, 74 |
| Filter E1b | projectie die informatie weggooit | 49, 74 |
| Massadefect | fijne massacodering van de transformer | 72, 74 |
| Anatomie en adducten | precursor, neutraal verlies, latente toestand | dit hoofdstuk, 73 |
