# dj_slag v2 is ongeldig

- Notebook `3f523fc3...` scoort op set V 0,54467 (stap 10d OK in 9 van 9 delen), maar stopt in alle 9 delen in de laatste cel op `assert _audit["pandas_imported"] is False`.
- Oorzaak: `umsmod.py` zette een plaatshouder `sys.modules['pandas'] = None` en haalde die niet weg. `bench_dj.sh` meldde toch "code 0".
- Hersteld in `v3/umsmod.py`. De staptest en het scorescript controleren dit nu; v2 zakt op die test, v3 slaagt.
- Gevolg: v2 wordt niet ingediend. Reserve is v1 (`b062e65a...`).
