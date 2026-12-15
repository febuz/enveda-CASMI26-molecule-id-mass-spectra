# Reproductie van tanakaai24's lokale-CV-claim

Bron: Kaggle-dataset `tanakaai24/casmi26-local-cv-790` (tabellen CC BY-SA 4.0,
notebook Apache 2.0, brondata onder eigen voorwaarden) en hun write-up (topic 768115).
Deze map bevat alleen ons controlescript, niet hun data. Eén download, 15-12-2026.

    kaggle datasets download tanakaai24/casmi26-local-cv-790 -p DIR --unzip
    python3 -I tanakaai24_spearman_check.py DIR

Uitkomst (790 moleculen, 16 inzendingen): Spearman lokaal↔privé +0,962,
publiek↔privé −0,572, lokaal↔publiek −0,494. Komt exact overeen met hun claim.
Dit toetst de statistiek, niet de lekvrijheid van de set.
