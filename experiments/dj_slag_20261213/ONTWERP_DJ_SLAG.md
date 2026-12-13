# dj_slag: ontwerp van de herranking na de E5-inclusies

Opvolger van V39dj. Interactief: casusindex, tab "dj_slag: ontwerp" (`00_index.html#djslag=ontwerp`, intern).

```
Testspectra ─┬─> Stage 0-10 ──> E5-lijst top 250 ─┬─> startscore  -beta * ln(E5-rang) ──────────────┐
             │                                    ├─> losse modellen (E5, 5 rankers, FPNet, breuken) ─┐ │
             ├────────────────────────────────────┼─> eigen dual encoder: bi en jepa ─────────────────┤ │
             ├────────────────────────────────────┼─> JEV: 5 families, hele lijst ────────────────────┼─> LightGBM ─> optellen ─> slot + schild ─> Finalize ─> top 25
             └────────────────────────────────────┴─> JEV-regels na snoeien ──> 6 samenvattingen ─────┘
Vooraf (node2): JEV-set S ─> tien snoeirondes ─> regels | U0 ─> herranker leren (beta, bladeren) ─> toets op V en R3DEV
```

| Onderdeel | Label | V39dj | dj_slag |
|---|---|---|---|
| E5-lijst | gewijzigd | 100 | 250 |
| Startscore | nieuw | geen | -beta * ln(E5-rang), beta uit 0,5 / 1 / 2 |
| Dual encoder bi en jepa | gewijzigd | 100 kandidaten | 250 |
| JEV, 5 families | gewijzigd | top 25 | hele lijst |
| JEV-regels | nieuw | 0 | wat overblijft na tien snoeirondes vanaf 21.423 |
| JEV-samenvatting | nieuw | 0 | 6 scores |
| LightGBM | gewijzigd | 65 kenmerken, vrije richting | 58 kenmerken, meer bewijs verlaagt nooit |
| Schild | gewijzigd | 0,80 | 0,70 |
| Bibliotheekkenmerken | vervallen | 7 | 0 (alleen nog schild) |
| Spectrumkenmerken | vervallen | 11 | 0 |
| Plaats 1 van E5, Finalize, Stage 0-10 | gelijk | | |

Toets en keuzeregels: `PREREG_DJ_SLAG_20261213.md`.
