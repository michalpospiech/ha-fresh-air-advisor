# Zdroje a předpoklady

🇬🇧 [English](../en/sources.md) · 🇨🇿 **Čeština** · [Obsah](README.md)

Odkud se berou vzorce a výchozí hodnoty integrace. Některé stojí na normách a doporučeních, některé jsou běžně publikovaná pravidla a některé jsou volbou integrace. Tahle kapitola říká, co je co, abys věděl, na co se dá spolehnout a co má smysl doladit.

## Absolutní vlhkost a rosný bod

Tlak nasycených vodních par nad vodou se počítá **Magnusovým vzorcem**:

```
e_s(t) = 6,112 hPa · exp(17,62 · t / (243,12 + t))        t v °C
```

Konstanty jsou od Sonntaga (1990) a jde o tvar, který uvádí příručka WMO *Guide to Meteorological Instruments and Methods of Observation* (WMO-No. 8, příloha 4.B), viz [přehled vzorců pro tlak nasycených par](https://www.eol.ucar.edu/data-software/conventions-and-standards/water-vapor-pressure-formulations) od Holgera Vömela (NCAR). Rosný bod je stejný vzorec řešený pro teplotu.

**Absolutní vlhkost** vychází ze stavové rovnice ideálního plynu pro vodní páru (molární hmotnost 18,015 g/mol, plynová konstanta 8,314 J/(mol·K)):

```
AV [g/m³] = 216,7 · RV/100 · e_s(t) / (273,15 + t)
```

## Riziko plísně

- **80 % relativní vlhkosti u povrchu** je obvyklá hranice pro růst plísní: stavebně-fyzikální normy (EN ISO 13788 a DIN 4108-2, která se na ni odvolává) navrhují stěny tak, aby vlhkost u povrchu zůstala pod 80 %. Plíseň nepotřebuje kondenzaci; stačí dost dlouho 80 %.
- **Teplotní faktor fRsi** (EN ISO 13788, EN ISO 10211) popisuje, jak teplé je nejstudenější místo stěny mezi venkovní (0) a vnitřní (1) teplotou. Výchozí **0,70** je minimum, které DIN 4108-2 požaduje u tepelných mostů, takže dům postavený podle normy by měl být aspoň takový. Starší nebo špatně zateplené domy můžou být horší, nové bývají lepší (viz [Nastavení](configuration.md#jemné-doladění)).
- **Volba integrace:** skóre plísně začíná na 70 % vlhkosti u povrchu (před hranicí, aby byl čas vyvětrat) a 100 dosáhne při 85 %.

## CO₂

- Německý spolkový úřad pro životní prostředí (UBA) vydal v roce 2008 vodítka pro CO₂ ve vnitřním vzduchu: pod 1000 ppm v pořádku, 1000–2000 ppm nápadné (větrat víc), nad 2000 ppm nepřijatelné ([vodítka AIR](https://www.umweltbundesamt.de/system/files/medien/4031/bilder/dateien/hygienische_leitwerte_0.pdf), [odůvodnění](https://link.springer.com/content/pdf/10.1007/s00103-008-0707-2.pdf)). 1000 ppm je historická hodnota Maxe von Pettenkofera (1858).
- EN 16798-1 dělí kvalitu vnitřního vzduchu do kategorií podle koncentrace CO₂ nad venkovní; při zhruba 400 ppm venku jsou to přibližně 950 ppm (kategorie I), 1200 ppm (II) a 1750 ppm (III).
- **Volba integrace:** skóre je 0 při 800 ppm a 100 při 1400 ppm. Důvod *vysoké CO₂* se ukáže od 1100 ppm (skóre 50) a s výchozím prahem 70 se místnost doporučí zhruba při 1220 ppm, blízko kategorie II podle EN 16798-1.
- **Bez čidla CO₂** je skóre vydýchaného vzduchu odhad podle doby, kdy byl někdo od posledního větrání doma (*Větrat nejméně každých*, 240 min). To je volba integrace, ne norma.

## Doba větrání

Základní doba podle venkovní teploty vychází z pravidla pro **nárazové větrání** (okna dokořán, slabý vítr), které německé spotřebitelské poradny a výrobci oken uvádějí po měsících, např. v letáku ES.05 svazu Verband Fenster + Fassade nebo v [příručce města Norimberku](https://www.nuernberg.de/imperia/md/hochbauamt/dokumente/KEM/ratgeber_richtig_lueften.pdf):

| Měsíce | Doporučení | Integrace (typická venkovní teplota) |
|---|---|---|
| prosinec – únor | 4–6 min | 4–5 min (−5 až 0 °C) |
| březen, listopad | 8–10 min | 8 min (5 °C) |
| duben, říjen | 12–15 min | 12 min (10 °C) |
| květen, září | 16–20 min | 16 min (15 °C) |
| červen – srpen | 25–30 min | 22–30 min (20 až 25 °C) |

Integrace místo měsíce používá venkovní teplotu, protože výměnu vzduchu žene hlavně studenější vzduch venku (komínový efekt), a mezi body interpoluje. Vysoušení, ochlazení a limity kvůli teplu pak tuto základní dobu upraví (viz [Doba větrání](how-it-works.md#4-doba-větrání)).

## Model výměny vzduchu

Při větrání se místnost bere jako **jedna dobře promíchaná zóna**: vnitřní vlhkost (a teplota) se k venkovní hodnotě blíží exponenciálně,

```
x(t) = x_venku + (x_uvnitř − x_venku) · e^(−t/τ)
```

kde τ je časová konstanta (převrácená hodnota intenzity výměny vzduchu). Stejný předpoklad používá **metoda poklesu koncentrace** podle [ISO 12569](https://www.iso.org/standard/69817.html), kterou se výměna vzduchu měří stopovacím plynem. Integrace dělá totéž s vlhkostí a teplotou: z každého větrání odhadne τ a naučí se ho pro místnost (viz [Učení](learning.md)).

Model teploty je jednodušší než skutečnost. Stěny a nábytek drží teplo, takže po zavření okna se vzduch zase ohřeje; proto se vlhkost po vyvětrání posuzuje při teplotě místnosti.

## Volby integrace

Tyhle hodnoty nejsou převzaté z normy. Jsou to rozumná výchozí nastavení a dají se změnit v [Nastavení](configuration.md):

- cílová vlhkost 50 %, vysoká vlhkost 60 %, suchý vzduch pod 35 %,
- doporučit od potřeby 70 % a to, jak skóre rostou,
- **Venku sušeji aspoň o** 0,5 g/m³: zhruba chyba jednoho čidla vlhkosti (±3 % RV je při 20 °C asi ±0,5 g/m³), takže menší rozdíl nejde odlišit od šumu měření,
- nejvyšší pokles teploty 2 °C při topení, nejkratší a nejdelší doba větrání,
- čekání na lepší počasí: aspoň o 1 g/m³ sušeji nebo o 3 °C tepleji či chladněji, 0,1 zisku za každou hodinu čekání, déšť od 50 % pravděpodobnosti nebo 0,5 mm,
- naučené hodnoty začínají na τₕ 6 min a τₜ 60 min.
