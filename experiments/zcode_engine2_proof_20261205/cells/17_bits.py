# Bitniveau: hoe goed voorspelt het model de vingerafdruk zelf, los van kandidaten?
truth_bits = engine2_fp_rows(data, groups['iid'][SELECTED])
BITS = {name: bit_metrics(probs, truth_bits, data['bit_prior']) for name, probs in PRED.items() if not name.endswith('shuffle')}
show([{'voorspeller': name, **info} for name, info in BITS.items()], title='Vingerafdruk per bit (dev-groepen)')
for name in ('S1', 'M'):
    if name in PRED:
        c = calibration(PRED[name], truth_bits)
        print(f"\nKalibratie {name}: verwachte kalibratiefout {c['ece']:.4f}")
        show(c['bins'], title='kansblokken: voorspelde kans tegenover waargenomen aandeel')