# M7: momenten en interacties, begrensde Colab-proef

Eigenaar 1-12-2026: gebruik ook Colab GPU credits en ontwikkel uitgebreide features met interacties en hogere-orde momenten. Coördinatie: issue #19 en busclaim moments-interactions-colab-20261201. Bestaande V33a/V34a jobs blijven bij Claude; M4-bronrechten/split-audit blijft bij de dagelijkse worker. MetaCyc/SRI-brondata worden niet naar Colab verspreid.

Eerste proef: maximaal 30 minuten L4, anders expliciet T4, bestaande compute-units, geen aanschaf. Actief account ehhauwert@gmail.com, voor aanvang 128,12 CU, geen actieve assignments. Eigen geïsoleerde CLI-config; stoppen na download van kleine receipts of bij fouten. Model/data uitsluitend remote. Private onderzoeksdata worden via de bestaande beveiligde SSH-verbinding van node2 naar Colab gestreamd; geen credentialupload, geen datasetkopie op laptop.

Dataset: bestaande C1 gereconstrueerde E5-panelen, geen claim van exacte productie-V26e-pariteit. Kies op vaste hash 180 R3TRAIN- en 60 reeds gebruikte R3DEV-identiteiten; alle aliases/spectra binnen één identity-fold. R3HOLD blijft dicht. Drie vaste identity-folds. Labelblinde top128 kandidaten en top128 intensiteitspieken; antwoorden worden niet geïnjecteerd. De selectie is een snelheidsscreen en geen schatting van volledige kandidaatdekking. Eén vaste bronreplicaat per mid; multi-energie/replicaatvariant volgt apart.

Uitgevoerde featureblokken:
- Gewogen gemiddelde, standaardafwijking, scheefheid, Fisher excess-kurtosis, gestandaardiseerde momenten 5/6 voor relatieve fragmentmassa, neutraal verlies en massadefect; effectieve piekaantallen, entropie, degeneratie- en clippingvlaggen.
- Gemengde centrale momenten van relatieve m/z en log-intensiteit: (1,1), (2,1), (1,2), (2,2), (3,1), (1,3).
- Binnen-query scorestandaardisatie en missings voor CAS9-bi/CAS9-JEPA/bibliotheeksteun; kwadratische en kubische Hermite-achtige termen, paarsgewijze producten, één gericht drievoudig product.
- Scoreverdelingsmomenten × kandidaatsteun; geselecteerde spectrale context × kandidaatsteun. Queryconstanten alleen kunnen binnen een query geen kandidaten herordenen.

Momenten zijn populatiebeschrijvingen van gemeten pieken, geen onbevooroordeelde steekproefschatters. Bij |z|>8 worden bijdragen begrensd en geteld. Moment 5/6 is instabiel bij geringe effectieve piekaantallen en blijft hypothese; geen automatische biologische interpretatie. Geen volledige cartesiaanse feature-explosie, maximaal256features in dit contract.

Drie vaste armen: lineaire kanaalbasis; hogere score-interacties; spectraal geconditioneerde interacties. Pairwise logistische ridge, regularisatie0,1,160stappen, vaste optimizerinstellingen, geen DEV-tuning. Correctie maximaal0,1×baselinespreiding; eigen bibliotheekwinnaar dmax>=0,7 blijft beschermd. Negatieve controle: complete featurevectoren binnen kandidaatpool verwisselen en met dezelfde folds opnieuw fitten.

Rapporteer query-MRR@25 en identity-macrodelta met identity-bootstrap90%, kandidaatdekking binnen dit top128screen, GPU/type/VRAM, runtime, bronhashes, CPU/CUDA-pariteit, peakpermutatie/intensiteitschaal/lege/constante-spectrums. Geen promotie of inzending uit deze screening. Voor vervolgselectie: OOF-delta>=0,004, positieve ondergrens, beter dan shuffle; daarna nieuwe vooraf vastgelegde groepsvalidatie en klasse-/instrumentcontroles. De hergebruikte DEV-diagnose bevestigt geen nieuwe onafhankelijke winst.

Vervolgfeatures (ontwerp, nog niet bewezen): atoom-/bindingsmotieven × neutrale verliezen; heteroatoomtellingen × fragmentconsistentie; formule-DBE×adduct×instrument; onzekerheidsgewogen MS2×enzymreactie×AlphaFold-pocket; lipideketen×kopgroep×energieslope; glycosideverlies×suikermotief; cumulanten/cross-cumulanten van energie- en replicaatseries. Bestaande beschikbaarheidsmaskers, stereochemie en rechten per bron blijven noodzakelijk. AlphaFold geeft geen direct MS/MS-bewijs.

Bronnen: SciPy documentatie definities skew/kurtosis (https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.skew.html en https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.kurtosis.html); Google Colab compute en beschikbaarheid (https://research.google.com/colaboratory/faq.html). Onze gewogen/geclipte implementatie en gemengde momenten zijn eigen ontwerpskeuzes, geen claim van identieke SciPy-sample-estimators.
