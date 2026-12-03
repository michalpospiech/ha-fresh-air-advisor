# Jak rozhoduje

🇬🇧 [English](../en/how-it-works.md) · 🇨🇿 **Čeština** · [Obsah](README.md)

Každých 60 sekund a hned po změně okenního čidla integrace vyhodnotí všechny místnosti. Tato kapitola ten výpočet prochází krok za krokem. Hodnoty v závorkách jsou výchozí a dají se změnit v [Nastavení](configuration.md).

## 1. Absolutní vlhkost

Relativní vlhkost (RV) závisí na teplotě: studený vzduch s 90 % RV nese méně vody než teplý vzduch s 50 % RV. Větrání místnost vysuší, jen když venkovní vzduch nese méně vody, a proto integrace porovnává **absolutní vlhkost** (AV, gramy vody v m³ vzduchu). Počítá ji z teploty a RV Magnusovým vzorcem (konstanty podle Sonntaga 1990, platné od −45 do 60 °C).

Větrání se bere jako **účinné na vlhkost**, když je venkovní AV aspoň o 0,5 g/m³ nižší než vnitřní. To je atribut `effective_for_humidity` senzoru *Potřeba větrání*.

Příklad: 22 °C a 60 % uvnitř je 11,6 g/m³. 0 °C a 90 % venku je 4,4 g/m³. Větrání vodu odvede, přestože je venku relativní vlhkost vyšší.

## 2. Dílčí skóre

Každá místnost dostane čtyři skóre od 0 do 100.

### Vlhkost

Počítá se, jen když je větrání účinné na vlhkost a vnitřní RV je nad cílovou (50 %).

- Mezi cílovou a *Vysokou vlhkostí* (60 %) roste skóre lineárně od 0 do 70.
- Nad *Vysokou vlhkostí* pokračuje od 70 do 100 během dalších 10 % RV.
- Od 40 se zobrazí důvod *vysoká vlhkost*.

Když větrání účinné není a RV je nad *Vysokou vlhkostí*, skóre zůstane 0 a zobrazí se důvod *venku je vlhčeji, větrání nepomůže*.

### Riziko plísně

Plíseň roste, když relativní vlhkost **na povrchu** dlouhodobě přesahuje zhruba 80 %. Nejchladnější místa (rohy, ostění oken, tepelné mosty) jsou chladnější než vzduch v místnosti, takže je na nich vyšší RV, než ukazuje čidlo. Integrace odhadne teplotu nejchladnějšího místa podle teplotního faktoru fRsi (EN ISO 13788):

```
T_povrch = T_venku + fRsi · (T_uvnitř − T_venku)
```

Z vnitřní AV při této teplotě spočítá RV na povrchu. To je senzor *Riziko plísně (vlhkost u stěny)*. Skóre je 0 při 70 % RV na povrchu a lineárně roste do 100 při 85 %. Počítá se, jen když je větrání účinné na vlhkost. Od 30 se zobrazí důvod *riziko plísně u studených stěn*.

Příklad: 21 °C a 55 % uvnitř, −5 °C venku, fRsi 0,7: nejchladnější místo má 13,2 °C a RV na povrchu asi 88 %. Skóre je 100.

### Vydýchaný vzduch

- **S čidlem CO₂:** 0 při 800 ppm, 100 při 1400 ppm. Od 50 se zobrazí důvod *vysoké CO₂*.
- **Bez CO₂:** integrace počítá minuty, kdy je od posledního větrání **někdo doma a okno je zavřené**. Skóre roste od 0 do 80 během intervalu *Větrat nejméně každých* (240 min) a od 80 do 100 během stejné doby znovu. Od 70 se zobrazí důvod *dlouho nevětráno*.

Kdo se počítá jako „někdo“, popisuje [Přítomnost](#přítomnost).

### Ochlazení

Jen mimo topnou sezónu a se zapnutým *Navrhovat ochlazení větráním*. Skóre roste, když je v místnosti tepleji než *Maximální komfortní teplota* (25 °C), venku je aspoň o 2 °C chladněji a venkovní vzduch není vlhký (větrání je účinné na vlhkost, nebo je venku RV pod 80 %). Hodnoty 100 dosáhne 3 °C nad komfortní teplotou. Od 30 se zobrazí důvod *venku je chladněji, ochladíš byt*.

## 3. Potřeba větrání a doporučení

```
potřeba = max(vlhkost, riziko plísně, vydýchaný vzduch, ochlazení)
```

Místnost je **doporučená** k vyvětrání, když:

- potřeba je aspoň *Doporučit od potřeby* (70 %),
- okno je zavřené,
- doporučení neodkládá noční klid (viz níže).

To je binární senzor *Doporučeno větrat*. Místnost bez oken se sama nikdy nedoporučí, její potřeba se předá sousední místnosti (viz [Místnosti bez oken](#místnosti-bez-oken)).

## 4. Doba větrání

Doporučená doba počítá s okny **otevřenými dokořán** (nárazové větrání), ne vyklopenými.

1. **Základní doba podle venkovní teploty.** Čím je chladněji, tím rychleji se vzduch vymění:

   | Venku | ≤ −5 °C | 0 °C | 5 °C | 10 °C | 15 °C | 20 °C | ≥ 25 °C |
   |---|---|---|---|---|---|---|---|
   | Minuty | 4 | 5 | 8 | 12 | 16 | 22 | 30 |

   Hodnoty mezi tím se lineárně dopočítají.

2. **Vysoušení.** Když je skóre vlhkosti aspoň 40 nebo skóre plísně aspoň 30, doba se prodlouží tak, aby vnitřní AV klesla na AV cílové vlhkosti. S naučenou dobou výměny vlhkosti τₕ (výchozí 6 min):

   ```
   f = (AV_uvnitř − AV_cíl) / (AV_uvnitř − AV_venku)        (nejvýš 0,95)
   t = −τₕ · ln(1 − f)
   ```

3. **Ochlazení.** Když je skóre ochlazení aspoň 30, doba se prodlouží na *Maximální dobu větrání*.

4. **Suchý vzduch.** Když je vnitřní RV pod *Suchý vzduch pod* (35 %), venku je chladněji a vysoušet není potřeba, doba se zkrátí na 60 % základní doby (aspoň *Minimální doba větrání*). Zobrazí se důvod *vzduch je suchý, větrej krátce*.

5. **Maximum.** Nejvýš *Maximální doba větrání* (20 min), v topné sezóně *Maximální doba větrání při topení* (10 min). Atribut `limited_by` je pak `max_duration`.

6. **Teplo.** Při topení se doba zkrátí tak, aby vzduch v místnosti vychladl nejvýš o *Max. pokles teploty při topení* (2 °C). S naučenou dobou chladnutí τₜ (výchozí 60 min):

   ```
   t = −τₜ · ln(1 − ΔT_max / (T_uvnitř − T_venku))
   ```

   Atribut `limited_by` je pak `temperature`.

7. **Minimum.** Aspoň *Minimální doba větrání* (3 min).

Senzor *Doporučená doba větrání* ukazuje i **očekávaný účinek**: pokles teploty `ΔT · (1 − e^(−t/τₜ))` a RV po vyvětrání, posuzovanou při teplotě místnosti (vzduch se od stěn a nábytku zase ohřeje).

## Noční klid

Nikdo kvůli větrání v noci nevstává. Se zapnutým *Odložit nenaléhavé větrání během nočního klidu* (výchozí) se místnost, která během nočního klidu (22:00–07:00) potřebuje vyvětrat, **neoznačí k vyvětrání**:

- *Doporučeno větrat* zůstane vypnuté,
- *Další větrání* ukáže konec nočního klidu,
- senzor *Potřeba větrání* má atributy `deferred_until` (konec nočního klidu) a `deferred_reason` (`quiet_hours`).

I během nočního klidu se vyvětrat doporučí, když je to **naléhavé**:

- skóre plísně je aspoň 50 (RV na povrchu asi 77,5 %, blízko hranice plísně), nebo
- skóre vlhkosti dosáhne 100 (RV aspoň o 10 % nad *Vysokou vlhkostí*).

Výzva k větrání během nočního klidu nechodí v žádném případě. Přijde po jeho konci, pokud místnost větrání stále potřebuje. S vypnutou volbou noční klid jen zadržuje notifikace, jako ve verzích před 0.6.

## Přítomnost

Místnost je **obydlená**, když je doma aspoň jedna z jejích osob (stav entity `person` je `home`):

- vlastní *Osoby pro tuto místnost*, pokud jsou nastavené,
- jinak globální *Osoby*,
- bez osob je dům obydlený stále.

Obydlenost rozhoduje o dvou věcech: počítadlo vydýchaného vzduchu běží, jen když je místnost obydlená a zavřená, a výzvy k větrání chodí, jen když je doma někdo z osob místnosti.

## Topná sezóna

Topná sezóna je, když je indikátor topení zapnutý (entita `climate` v režimu `heat`, `auto` nebo `heat_cool`), nebo bez indikátoru, když je venku chladněji než práh (14 °C). Místnost s termostatem `off` není vytápěná ani v topné sezóně. Topení ovlivňuje dobu větrání (kroky 4.5 a 4.6), skóre ochlazení a učení doby chladnutí.

## Co se počítá jako větrání

- **Okenní čidlo:** okno bylo otevřené aspoň *Nejkratší otevření, které se počítá jako větrání* (1 min). Počítadlo vydýchaného vzduchu klesne o podíl doporučené doby, po který bylo okno otevřené, vynásobený 1,25. Od 80 % doporučené doby se vynuluje úplně. Od 40 % doporučené doby se větrání zapíše jako *Naposledy vyvětráno*.
- **Vyvětráno** (tlačítko, služba, *Vyvětráno* v notifikaci): plné vyvětrání. V místnostech bez okenních čidel se do statistik započítá s doporučenou dobou.
- **Rozpoznané větrání** v místnostech bez okenních čidel (viz [Učení](learning.md#rozpoznání-větrání-bez-okenních-čidel)): plné vyvětrání s doporučenou dobou.

## Místnosti bez oken

Místnost bez vlastních oken (třeba vnitřní chodba) nejde vyvětrat přímo. Do **Větrá se přes místnosti** vyplň sousední místnosti, ze kterých dostává vzduch. Pak:

- Místnost **nikdy nedostane vlastní výzvu**.
- Když potřebuje vyvětrat, doporučí se místo ní soused **s nejvyšší potřebou**. Dostane **delší** z obou dob a poznámku *nech otevřené dveře: Chodba*. Když je okno u některého souseda už otevřené, nic dalšího se nedoporučí.
- **Každé vyvětrání sousedů se započítá i této místnosti**: okenní čidlo, *Vyvětráno* (tlačítko), *Vyvětráno* v notifikaci. Aktualizuje se *Naposledy vyvětráno*, *Počet větrání dnes* i *Doba větrání dnes*. Podíl vyvětrání se převezme od souseda.
- Rozpoznávání větrání podle poklesu hodnot je u takové místnosti vypnuté.
- Místnost dostane senzor *Větrá se přes*, sousedé senzor *Větrá i místnosti*.

Časové konstanty takové místnosti se neučí (nemá okenní čidla), její stav učení je *Neučí se*.

## Další větrání

Senzor *Další větrání* je odhad:

- Když je místnost doporučená: okamžik, kdy začala být potřeba.
- Když ji odkládá noční klid: konec nočního klidu.
- Jinak dřívější z:
  - **vydýchaný vzduch** (jen bez čidla CO₂ a s prahem nejvýš 80): kdy počítadlo obydlených minut dosáhne `práh / 80 · interval`. S výchozími hodnotami je to 210 minut, kdy je někdo doma. Odhad počítá s tím, že bude někdo doma celou dobu, takže se posouvá, když nikdo doma není.
  - **vlhkost** (potřebuje naučené tempo přibývání vlhkosti, viz [Učení](learning.md#tempo-přibývání-vlhkosti), a větrání účinné na vlhkost): kdy vnitřní RV naučeným tempem dosáhne `cíl + (vysoká − cíl) · min(práh, 70) / 70`.

Hodnota se zaokrouhluje na minuty a změní se, jen když se nový odhad liší aspoň o 5 minut. Jinak by každý přepočet zapsal nový stav.

## Odložení

*Odložit 1 h* v notifikaci nebo služba `snooze` potlačí výzvy pro místnost na danou dobu. Místnost může být dál doporučená (entita to ukazuje), počká jen notifikace.
