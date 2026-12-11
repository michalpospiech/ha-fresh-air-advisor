# Sources and assumptions

🇬🇧 **English** · 🇨🇿 [Čeština](../cs/sources.md) · [Contents](README.md)

Where the formulas and default values of the integration come from. Some rest on standards and guidelines, some are rules of thumb that are widely published, and some are choices of the integration. This chapter says which is which, so you know what you can rely on and what is worth tuning.

## Absolute humidity and dew point

The saturation vapour pressure over water is computed with the **Magnus formula**:

```
e_s(t) = 6.112 hPa · exp(17.62 · t / (243.12 + t))        t in °C
```

These constants are from Sonntag (1990) and are the form given in the WMO *Guide to Meteorological Instruments and Methods of Observation* (WMO-No. 8, Annex 4.B), see the [overview of saturation vapour pressure formulas](https://www.eol.ucar.edu/data-software/conventions-and-standards/water-vapor-pressure-formulations) by Holger Vömel (NCAR). The dew point is the same formula solved for the temperature.

The **absolute humidity** follows from the ideal gas law for water vapour (molar mass 18.015 g/mol, gas constant 8.314 J/(mol·K)):

```
AH [g/m³] = 216.7 · RH/100 · e_s(t) / (273.15 + t)
```

## Mould risk

- **80 % relative humidity at the surface** is the usual limit for mould growth: building physics standards (EN ISO 13788, and DIN 4108-2 that refers to it) design walls so that the surface humidity stays below 80 %. Mould does not need condensation; long enough at 80 % is enough.
- The **temperature factor fRsi** (EN ISO 13788, EN ISO 10211) describes how warm the coldest spot of a wall is between the outdoor (0) and indoor (1) temperature. The default **0.70** is the minimum that DIN 4108-2 requires for thermal bridges, so a house built to the standard should be at least that good. Older or poorly insulated houses can be worse, new ones are usually better (see [Configuration](configuration.md#fine-tuning)).
- **Choice of the integration:** the mould score starts at 70 % surface humidity (before the limit, so there is time to air) and reaches 100 at 85 %.

## CO₂

- The German Environment Agency (UBA) published guide values for CO₂ in indoor air in 2008: below 1000 ppm harmless, 1000–2000 ppm conspicuous (air more), above 2000 ppm unacceptable ([AIR guide values](https://www.umweltbundesamt.de/system/files/medien/4031/bilder/dateien/hygienische_leitwerte_0.pdf), [background](https://link.springer.com/content/pdf/10.1007/s00103-008-0707-2.pdf)). 1000 ppm is the historical value of Max von Pettenkofer (1858).
- EN 16798-1 sets categories of indoor air quality by the CO₂ concentration above outdoors; with about 400 ppm outside they are roughly 950 ppm (category I), 1200 ppm (II) and 1750 ppm (III).
- **Choice of the integration:** the score is 0 at 800 ppm and 100 at 1400 ppm. The reason *high CO₂* shows from 1100 ppm (score 50), and with the default threshold of 70 a room is recommended at about 1220 ppm, close to category II of EN 16798-1.
- **Without a CO₂ sensor** the stale-air score is an estimate from the time someone was home since the last airing (*Air the rooms at least every*, 240 min). This is a choice of the integration, not a standard.

## Airing time

The base airing time by outdoor temperature follows a rule of thumb for **shock ventilation** (windows wide open, little wind) that German consumer advice and window makers publish by month, e.g. in the leaflet ES.05 of the Verband Fenster + Fassade or the [guide of the city of Nuremberg](https://www.nuernberg.de/imperia/md/hochbauamt/dokumente/KEM/ratgeber_richtig_lueften.pdf):

| Months | Recommended | Integration (typical outdoor temperature) |
|---|---|---|
| December – February | 4–6 min | 4–5 min (−5 to 0 °C) |
| March, November | 8–10 min | 8 min (5 °C) |
| April, October | 12–15 min | 12 min (10 °C) |
| May, September | 16–20 min | 16 min (15 °C) |
| June – August | 25–30 min | 22–30 min (20 to 25 °C) |

The integration uses the outdoor temperature instead of the month, because the colder air outside drives the exchange (stack effect), and interpolates between the points. The drying, cooling and heat limits then change this base time (see [Airing time](how-it-works.md#4-airing-time)).

## Air exchange model

During airing the room is treated as **one well-mixed zone**: the indoor humidity (and temperature) approaches the outdoor value exponentially,

```
x(t) = x_out + (x_in − x_out) · e^(−t/τ)
```

where τ is the time constant (the inverse of the air change rate). This is the same assumption the **concentration decay method** of [ISO 12569](https://www.iso.org/standard/69817.html) uses to measure air change with a tracer gas. The integration does the same with humidity and temperature: from every airing it fits τ and learns it for the room (see [Learning](learning.md)).

The temperature model is simpler than reality. Walls and furniture store heat, so after closing the window the air warms up again; that is why the expected humidity after airing is judged at the room temperature.

## Choices of the integration

These values are not taken from a standard. They are sensible starting points and can be changed in [Configuration](configuration.md):

- target humidity 50 %, high humidity 60 %, dry air below 35 %,
- recommend from a need of 70 %, and how the scores rise,
- **Minimum drier outside air** 0.5 g/m³: about the error of one humidity sensor (±3 % RH is about ±0.5 g/m³ at 20 °C), so a smaller difference cannot be told from measurement noise,
- maximum temperature drop 2 °C while heating, minimum and maximum airing times,
- waiting for better weather: at least 1 g/m³ drier or 3 °C warmer or cooler, 0.1 of the gain per hour of waiting, rain at 50 % probability or 0.5 mm,
- the learned values start at τₕ 6 min and τₜ 60 min.
