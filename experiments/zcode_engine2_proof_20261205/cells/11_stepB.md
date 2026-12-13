## Stap B. Rangschikking op dev

**De vraag:** zet het model het eigen molecuul boven alle andere identiteiten met vrijwel dezelfde massa?

**Voorspellers** (voorstellen voor de inferentie; het contract heeft hier nog geen keuze):

| Code | Model | Invoer |
|---|---|---|
| S1 | single | de eerste weergave van de groep |
| Sv | single | gemiddeld over alle weergaven van de groep |
| M | merged | de samengevoegde spectrum, met dezelfde samenvoeging als in de training |

**Controles:**

| Code | Wat | Verwachting |
|---|---|---|
| `*_shuffle` | de voorspelling van de groep met de dichtstbijzijnde massa | toevallingsniveau of lager |
| `*_zonder_pieken` | het model zonder pieken, alleen metadata | de vloer van "alleen massa en metadata" |
| `prior` | voor elk molecuul de bitprior | toevallingsniveau |

**Wat je moet zien:** bij groepen met minstens 2 kandidaten moet S1, Sv en M boven hun controles uitkomen. Hoe hoger de top-1 en hoe verder boven het toeval, hoe meer structuurinformatie het model uit het spectrum haalt.