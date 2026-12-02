# Symbolen en notatie

| Symbool | Betekenis | Hoofdstuk |
|---|---|---|
| $\mathbf{x}\in\mathbb{R}^{n}$ | gebind spectrum (vector) | 74 |
| $\mathbf{B}$ | binmatrix, binbreedte $\Delta$ | 74 |
| $m_k, I_k$ | m/z en intensiteit van piek $k$ | 74 |
| $\cos\theta(\mathbf{q},\mathbf{r})$ | cosinusgelijkenis van query en referentie | 74 |
| $d_{\max}$ | hoogste directe bibliotheekgelijkenis | 49, 74 |
| $\tau$ | drempel voor een sterke treffer (0,7) | 49 |
| $H(\mathbf{p})$ | spectrale entropie | 15, 74 |
| $\mathbf{f}\in\{0,1\}^{d}$ | moleculaire vingerafdruk | 43, 74 |
| $T(\mathbf{f},\mathbf{g})$ | Tanimotogelijkenis | 57, 74 |
| $\hat{p}_b$, $\lambda_b$ | voorspelde bitkans en log-odds | 43, 74 |
| $\mathbf{W}^{(l)}, \mathbf{b}^{(l)}$ | gewichten en bias van laag $l$ | 74 |
| $\mathbf{Q},\mathbf{K},\mathbf{V}$ | query-, sleutel- en waardematrix (aandacht) | 74 |
| $\gamma(m)$ | Fouriercodering van een massa | 74 |
| $z_i$ | gestandaardiseerde score van kandidaat $i$ | 74 |
| $\pi_i$ | documentatieprior $\ln(1+n_{\mathrm{SID}})+\ln(1+n_{\mathrm{PMID}})$ | 49, 74 |
| $r_i$ | rang van de juiste structuur | 74 |
| $\boldsymbol{\alpha}$ | klassenaandelen (0,25; 0,20; 0,55) | 42, 74 |
| $\phi_A$ | Shapley-waarde van maatregel $A$ | 49, 74 |
| $n_{\mathrm{eff}}$ | effectieve steekproefomvang | 74 |
| $\mathbf{U}\boldsymbol{\Sigma}\mathbf{V}^\top$ | singulierewaardenontbinding | 74, 75 |
| $|\psi\rangle$, $\langle\psi|$ | quantumtoestand (ket) en bra | 75 |
| $\mathbf{H},\mathbf{X},\mathbf{Z},\mathbf{CNOT}$ | quantumpoorten | 75 |
| $\otimes$ | tensor- of Kroneckerproduct | 74, 75 |
| $\boldsymbol{\rho}$, $\operatorname{Tr}_B$ | dichtheidsmatrix en partieel spoor | 75 |
| $P_L$ | logische foutkans van een herhalingscode | 74, 75 |

## Operationele grootheden (uit het definitieregister)

Deze tabel wordt gegenereerd uit `metadata/definitions.json` (render_definitions.py); de formules staan in hoofdstuk 128. Een symbool dat hierboven al voorkomt, verwijst er expliciet naar.

<!-- SYMBOLS:START registry -->
| Symbool | Betekenis | Register | Zie ook |
|---|---|---|---|
| $r_m$ | rang van de juiste structuur van molecuul $m$ | RR25 (H128) | $r_i$ |
| $\mathrm{RR}_{25}$ | reciproke rang, 0 buiten de top 25 | RR25 (H128) | — |
| $\mathrm{MRR}_{25}$ | gemiddelde reciproke rang over $n$ moleculen | MRR25 (H128) | — |
| $\delta_{LB}$ | resolutie van het publieke klassement | LB_RES (H128) | — |
| $n_{pub}$ | geschat aantal publieke moleculen (124) | LB_RES (H128) | — |
| $\alpha_c$ | klassenaandeel van klasse $c$ | W_COMP (H128) | $\boldsymbol{\alpha}$ |
| $\Delta W_{COMP}$ | klassegewogen verschil in RR | W_COMP (H128) | — |
| $\boldsymbol{\alpha}^{C2}$ | klassenaandelen met nadruk op klasse 2 | W_C2 (H128) | $\boldsymbol{\alpha}$ |
| $K_c$ | MRR binnen klasse $c$ | W_MIX_V1 (H128) | — |
| $\Delta^{*}_b$ | bootstrapreplicaat $b$ van een verschil | BOOT_STRAT (H128) | — |
| $\mathrm{lo}_{90}$ | ondergrens van het 90%-interval | BOOT_STRAT (H128) | — |
| $R_F$ | voorspelregel voor het klassement | R_F (H128) | — |
| $\kappa_F$ | overdrachtsfactor 0,9 | R_F (H128) | — |
| $R_{c2}$ | tekenregel op klasse 2 | R_C2 (H128) | — |
| $\tau_2$ | nulband van de tekenregel (0,003) | R_C2 (H128) | — |
| $\kappa_{BIO}$ | gemeten overdrachtsfactor van BIO5 | KAPPA_BIO (H128) | — |
| $S$ | productiescore van een kandidaat | E5 (H128) | — |
| $s_P$ | score van de PROD-rangschikker | E5 (H128) | — |
| $z(a)$ | standaardisering binnen de kandidatenlijst | E5 (H128) | $z_i$ |
| $\pi$ | documentatie-/populatieprior van een kandidaat | E5 (H128) | $\pi_i$ |
| $w_{pop}$ | gewicht van de prior (0,15) | E5 (H128) | — |
| $w_{bio}$ | gewicht van de biologische bonus (0,28) | BIO5 (H128) | — |
| $\beta_k$ | bonus van biologische module $k$ (M1–M3) | BIO5 (H128) | — |
| $t_1$ | taxonomische overeenkomst (M1) | BIO5 (H128) | — |
| $c_1$ | betrouwbaarheid van de M1-term | BIO5 (H128) | — |
| $\cos(o,p)$ | cosinus tussen geobserveerd en voorspeld spectrum | MSP_COS (H128) | $\cos\theta(\mathbf{q},\mathbf{r})$ |
| $I^o_i$ | intensiteit van piek $i$ | MSP_COS (H128) | $I_k$ |
| $f$ | fusiescore binnen een formulegroep | ICEGL_FUSION (H128) | — |
| $S_{X7}$ | score van het X7-kanaal | CAS9_X7 (H128) | — |
| $H_1$ | basisscore voor de top-2000-selectie | CAS9_X7 (H128) | — |
| $\mu_i$ | grootst mogelijke RR-verandering bij molecuul $i$ | OUTPUT_BOUND (H128) | — |
| $\mathrm{V}N x$ | versie met nummer $N$ en letter $x$ | VERSION_RULE (H128) | — |
<!-- SYMBOLS:END registry -->
