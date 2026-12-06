UltraMS + werkelijk voorspelde spectra: afgebakende vervolgproef
================================================================

Vervolg op #78 en de functionele brug uit #84/PR85. Gebruik bestaande
ICEBERG/GLACIER-pilotvoorspellingen, geen nieuwe simulator- of GPU-run.
Uitsluitend de gemeenschappelijke FRESHDEV-querygroepen uit de gewone
pilot-map. NP-DEV, pilot_blind en contaminated blijven buiten evaluatie.
Verwijder raw identity keys in de bestaande MassSpecGym-exclusielijst.
Dit is hergebruikt DEV, niet een verse bevestiging of productie-V39s-pariteit.

Eerst een labelblinde audit: identieke queryrijen en kandidaten, matching
via de oorspronkelijke stereovrije structuurweergave, eenduidige context
per HDF5-key, adduct en CE20/35. Instrumentfamilie staat alleen in de TSV;
reject ambiguïteit in plaats van een ander spectrum te raden. Leg bron-
en inputhashes en volledige querynoemers vast. Labels worden niet voor
selectie of kenmerken gebruikt; oorspronkelijke JSONs bevatten wel labels.

Vervolg na bruikbare audit: bevroren UltraMS-Unsupervised SHA33fee6cd,
vaste revisieecf8d528; CPU, fp32, dezelfde geïsoleerde omgeving alsPR85.
Codeer echte gemeten spectra en werkelijk opgeslagen simulatorpieken.
Cache per invoerinhoud plus model- en encoderconfiguratie; geen opnieuw
trainen of opnieuw simuleren. Modelproces apart van Polars/HDF5-prep.

Vooraf vaste vergelijking, geen gewichtsgrid: RAW en RAW+0,5*z(ICEcos)+
0,5*z(GLcos); UltraMS alleen; primaire combinatie z(RAW)+0,5*z(ICEcos)+
0,5*z(GLcos)+0,25*z(UltraMS). z over de volledige vaste querypool,
ontbrekende kanaalscores geven geen correctie en blijven beschikbaarheids-
vlaggen. Primaire gecombineerde route houdt de eerste twee kandidaten van
de RAW+ICEGL-basis vast; overige kandidaten kunnen binnen de pool bewegen.
Standalone UltraMS is een diagnose, geen voorgeselecteerd productiemodel.
Dezelfde queryvectoren worden met seed61206 één keer tussen queries
verwisseld, met exact dezelfde voorspellingen en beschikbaarheidsmaskers.

Rapporteer identiteitgemiddelde MRR25, geselecteerde recall/top25/top1,
conditionele MRR, bijdrages/noemers, paired identity-bootstrap4000 en
klassemetingen null waar geen betrouwbare classificaties beschikbaar zijn.
Geen nieuwe drempels kiezen op dit panel. Doorgang uitsluitend naar een
nieuwe bevestiging indien primaire delta>=0,002, intervalondergrens>0 en
echte querykoppeling de verwisselde controle verslaat. Anders NO_PROMOTION.
NP-DEV en BLIND blijven gesloten; geen officiële inzending vanuit deze proef.

Beperkingen: CE20/35 in plaats van exacte gemeten CE; raw-key MSG-filter
is geen volledige canonieke blootstellingsaudit; UltraMS-pretraining-
overlap onbekend; kleine positieve-moduscohort; geen bewijs voor negatieve
ionen of algemene scorewinst. Uitvoering node2 CPU, max8Torch-threads,
harde looptijdlimiet3600s en hervatbare embeddings. Geen datasets op laptop.

Auditverduidelijking vóór enige kwaliteitsscore: gemeenschappelijk betekent
identieke meetrijen, adduct, instrumentfamilie en kandidaatpool, niet alleen
een identiek mid. De eerste audit stopte terecht op afwijkende contexten.
Deze onvergelijkbare gevallen blijven met reden in de auditnoemer zichtbaar;
ze worden niet samengevoegd of gebruikt voor de gepaarde kwaliteitstoets.
Dit is labelblinde inputselectie, geen selectie op modeluitkomsten.

Rekencontract vóór de eerste nieuwe kwaliteitsscore: alle armen gebruiken
dezelfde, labelblind op metric-key gededupliceerde kandidaten (hoogste RAW,
stabiele tie). Officiële metriclabels worden uit de querystructuur afgeleid;
afwijkingen van oude is_truth-velden worden alleen gerapporteerd. Queries
zonder bruikbare spectra blijven in de noemer en krijgen nul correctie.
Voor de zelfstandige UltraMS-diagnose wordt bij onvolledige kanaaldekking
naar RAW+ICEGL teruggevallen; de primaire toevoeging gebruikt vaste missing-
maskers. De controle permuteert uitsluitend queries met bruikbare spectra;
lege queries blijven leeg. De oude gemengde JSONs bevatten NP-DEV-records,
maar die worden niet voor kenmerken, evaluatie of selectie gebruikt.
