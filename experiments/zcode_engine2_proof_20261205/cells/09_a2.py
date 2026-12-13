# A2. Klopt de afgeleide massa per adduct? (afwijking van de exacte massa van het eigen molecuul, in ppm)
adducts = adduct_table(data)
show(adducts, title='Per adduct: hoeveel spectra vallen binnen 10 ppm van de eigen exacte massa?')
bad = [a['adduct'] for a in adducts if a['share_within_10ppm'] is not None and a['share_within_10ppm'] < .95]
print('Adducten waar minder dan 95 % binnen 10 ppm valt:', bad or 'geen')