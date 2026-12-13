# Voorspellingen per groep, en de controles.
PRED = {}   # naam -> kansen per groep (aantal groepen x aantal bits)
def run(name, model, kind, **options):
    t0 = time.monotonic()
    logits = predict(model, data, rows_of, kind, batch=BATCH, max_views=MAX_VIEWS, **options)
    PRED[name] = 1/(1+np.exp(-logits.astype(np.float64)))
    print(f"{name:18s} {len(logits):5d} groepen in {time.monotonic()-t0:6.1f} s")
if MODELS.get('single') is not None:
    run('S1', MODELS['single'], 'first')                                   # één spectrum
    run('Sv', MODELS['single'], 'mean')                                    # gemiddeld over alle weergaven
    run('S1_zonder_pieken', MODELS['single'], 'first', nopeaks=True)       # controle: geen pieken, wel metadata
if MODELS.get('merged') is not None:
    run('M', MODELS['merged'], 'merged')                                   # samengevoegd spectrum, zoals getraind
    run('M_zonder_pieken', MODELS['merged'], 'merged', nopeaks=True)
# shuffle: geef elke groep de voorspelling van de groep met de dichtstbijzijnde massa (één plaats verschoven in de massa-volgorde)
mass_order = np.argsort(groups['mass'][SELECTED], kind='stable')
for base in (name for name in ('S1', 'M') if name in PRED):
    shuffled = np.empty_like(PRED[base]); shuffled[mass_order] = PRED[base][np.roll(mass_order, 1)]; PRED[base + '_shuffle'] = shuffled
PRED['prior'] = np.broadcast_to(np.asarray(data['bit_prior'], np.float32), (len(SELECTED), data['n_bits']))
print('Gemaakt:', ', '.join(PRED))