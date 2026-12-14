# Prereg dj_slag + stofklasse-dummies en kennisgraafkoppeling (eigenaar 14-12), 10:05Z, vóór er gerekend is

Vraag: helpen klasse-dummies en kolommen uit de 27cat-hiërarchie (universum 1,5 M stoffen, 27/545/5.395/100.000 knopen)
als kenmerken van de v3-ranker?
Toewijzing per kandidaat met assign_27cat.Assigner (publieke 27cat-dataset, eigen code; geen testlabels).
Kenmerken (33, allemaal labelvrij):
- 27 dummies voor de G27-categorie;
- cons_L1..cons_L4: aandeel van de E5-top-10 (gewicht 1/rang) met dezelfde categorie op dat niveau;
- in_universum: kandidaatsleutel komt voor in members.parquet; cos_blad: cosinus tot het bladcentrum.
Opzet en regel gelijk aan PREREG_DJ_SLAG_TIMS (sha ea810778): alleen U0, V2, 5 folds x 3; armen N, C (= N + 33), S1-3
(de 33 kolommen binnen de stof door elkaar). C naar V als Delta >= +0,003, ondergrens > 0 en boven de beste schijnarm.
Verwachting vooraf: klein; 88,8% van het tekort zijn isomeren met dezelfde formule, die vaak dezelfde klasse hebben.
