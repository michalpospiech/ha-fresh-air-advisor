# Jak rozhoduje

🇬🇧 [English](../en/how-it-works.md) · 🇨🇿 **Čeština** · [Obsah](README.md)

Každých 60 sekund a hned po změně okna (kontaktu nebo okna na motor) integrace vyhodnotí všechny místnosti. Tato kapitola ten výpočet prochází krok za krokem. Hodnoty v závorkách jsou výchozí a dají se změnit v [Nastavení](configuration.md). Odkud se vzorce a výchozí hodnoty berou, je v [Zdroje a předpoklady](sources.md).

## 1. Absolutní vlhkost

Relativní vlhkost (RV) závisí na teplotě: studený vzduch s 90 % RV nese méně vody než teplý vzduch s 50 % RV. Větrání místnost vysuší, jen když venkovní vzduch nese méně vody, a proto integrace porovnává **absolutní vlhkost** (AV, gramy vody v m³ vzduchu). Počítá ji z teploty a RV Magnusovým vzorcem (konstanty podle Sonntaga 1990, platné od −45 do 60 °C).

Větrání se bere jako **účinné na vlhkost**, když je venkovní AV aspoň o *Venku sušeji aspoň o* (0,5 g/m³) nižší než vnitřní. To je atribut `effective_for_humidity` senzoru *Potřeba větrání*.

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
- doporučení neodkládá noční klid ani čekání na lepší počasí (viz níže).

Krátce před obvyklým odchodem se místnost může doporučit i pod prahem, viz [Než odejdeš](#než-odejdeš).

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

Místnost může mít **vlastní noční klid** (nastavení místnosti → *Noční klid*), třeba dětský pokoj, kde se chodí spát v 19:00, zatímco zbytek domu má klid od 22:00. Všechno výše se pak řídí nočním klidem místnosti: místnost od 19:00 čeká a neobjeví se ve výzvách ani ve výzvě jiné místnosti (ani na řádku „Když už větráš“), ostatní místnosti chodí dál až do 22:00. Místnost bez oken se během nočního klidu sousední místnosti nevětrá přes ni. *Odložit nenaléhavé větrání během nočního klidu* zůstává jeden přepínač pro celý dům.

## Čekání na lepší počasí

S **entitou počasí, která má hodinovou předpověď** (met.no, Google Weather, OpenWeatherMap a většina dalších), může místnost, která potřebuje vyvětrat, chvíli počkat na lepší podmínky místo okamžitého doporučení. Předpověď se načítá každých 30 minut přes `weather.get_forecasts`.

Předpověď se používá jen jako **změna oproti aktuální hodině**, přičtená k naměřeným venkovním hodnotám: předpověď se pro jeden dům často o pár stupňů nebo procent liší, ale změna během příštích hodin bývá správně. Příklad: venkovní čidlo ukazuje 6,1 g/m³, předpověď teď 6,5 g/m³ a ve 14:00 4,8 g/m³, takže ve 14:00 se čeká 6,1 − 1,7 = 4,4 g/m³.

Každá hodina předpovědi až do *Čekat na lepší počasí nejvýš* (3 h) **od chvíle, kdy potřeba vznikla**, se porovná s teď. Hodina se přeskočí, když má pršet (stav *rainy*, *pouring*, *lightning-rainy*, *snowy-rainy* nebo *hail*, pravděpodobnost aspoň 50 % nebo aspoň 0,5 mm), a když spadá do nočního klidu (se zapnutým *Odložit nenaléhavé větrání během nočního klidu*). Hodina je lepší, když:

| Důvod | Kdy | Zisk |
|---|---|---|
| `drier` | Místnost potřebuje vysušit (skóre vlhkosti aspoň 40 nebo skóre plísně aspoň 30) a venku bude aspoň o 1 g/m³ sušeji | o kolik g/m³ sušeji |
| `warmer` | Místnost se vytápí a venku bude aspoň o 3 °C tepleji, takže se ztratí méně tepla; když místnost potřebuje i vysušit, vzduch nesmí nést víc než o 0,3 g/m³ vody navíc | o kolik °C tepleji / 3 |
| `cooler` | Je žádoucí ochlazení (skóre ochlazení aspoň 30, nevytápí se) a venku bude aspoň o 3 °C chladněji | o kolik °C chladněji / 3 |

I čekání něco stojí: **0,1 zisku za každou hodinu** čekání. Vyhraje hodina s nejvyšším `zisk − 0,1 · hodiny`, pokud je to aspoň 1. Na o 1 g/m³ sušší vzduch se tedy vyplatí počkat v příští hodině, ale za tři hodiny už musí být aspoň o 1,3 g/m³ sušeji.

Když **teď prší** (viz [Teď prší](#teď-prší)) a žádná hodina není lepší, větrání počká na první hodinu bez deště. Když prší až do konce čekání, vyvětrat se doporučí i tak.

Zatímco místnost čeká:

- *Doporučeno větrat* zůstane vypnuté a výzva nechodí,
- *Další větrání* ukáže hodinu, na kterou čeká,
- senzor *Potřeba větrání* má `deferred_until`, `deferred_reason` (`drier`, `warmer`, `cooler` nebo `rain`), očekávanou změnu venku (`deferred_humidity_change` v g/m³, `deferred_temperature_change` v °C) a čitelný `deferred_text`, např. *Počká do 14:00: venku bude sušeji (−1.7 g/m³)*.

Když hodina přijde, vyvětrat se doporučí a kvůli lepšímu počasí se už znovu neodkládá; do konce doby čekání ho může zadržet jen nový déšť. Větrání **nikdy nečeká**, když je naléhavé: skóre plísně aspoň 50, skóre vlhkosti 100 nebo skóre vzduchu 100 (CO₂ na úrovni *špatné*, nebo dvojnásobek intervalu větrání).

Bez entity počasí, s entitou počasí bez hodinové předpovědi nebo s *Čekat na lepší počasí nejvýš* nastaveným na 0 se vyvětrat doporučí hned jako dřív. Bez vlhkosti v předpovědi jsou možné jen `warmer`, `cooler` a `rain`. Který případ platí, ukazuje atribut `forecast` senzoru *Venkovní absolutní vlhkost*.

### Teď prší

Jestli **teď** prší, se pozná podle stavu entity počasí (*rainy*, *pouring*, *lightning-rainy*, *snowy-rainy* nebo *hail*) a, pokud je nastavené, podle **čidla deště**. Jak se kombinují, určuje *Použít čidlo deště*:

| Volba | Teď prší, když |
|---|---|
| Spolu s počasím (výchozí) | to hlásí entita počasí nebo čidlo |
| Jen jako potvrzení | to hlásí obě (pro čidlo, které občas hlásí déšť chybně) |
| Místo počasí | to hlásí čidlo |

Čidlo, které je nedostupné nebo neznámé, se vynechá, stejně tak entita počasí. Čidlo deště, hlavně zátopové, zůstává mokré ještě dlouho po dešti, proto **„mokro“ platí jen 60 minut** od zapnutí čidla, pokud déšť nehlásí i entita počasí.

S čidlem deště, ale **bez hodinové předpovědi**, větrání čeká, dokud prší, nejvýš *Čekat na lepší počasí nejvýš* od chvíle, kdy potřeba vznikla; *Další větrání* ukazuje tento nejzazší čas. Výsledek ukazuje atribut `raining` senzoru *Venkovní absolutní vlhkost*. Když začne pršet a je otevřené okno, přijde notifikace [Prší](notifications.md#prší).

## Než odejdeš

Prázdný dům nikdo nevyvětrá. Integrace se naučí, kdy domácnost **obvykle odchází a vrací se**, a krátce před obvyklým odchodem doporučí místnosti, které by bylo potřeba vyvětrat dřív, než se všichni vrátí.

**Učení zvyklostí.** Po startu a každou noc ve 3:17 přečte z recorderu historii *Osob* (entity `person`) za posledních 10 celých dní (recorder standardně drží 10 dní). Z ní:

- najde chvíle, kdy byli **všichni pryč aspoň 2 hodiny** (když jeden přijde a druhý zároveň odejde, není to mezera);
- pro každý den vezme **první** takovou nepřítomnost, která ten den začala;
- zvlášť pro **pracovní dny** a **ostatní dny**: obvyklý odchod je medián časů, pokud aspoň 3 dny a aspoň 60 % všech dní toho druhu měly odchod v rozmezí **±30 minut** od něj; obvyklý návrat je medián návratů těch dní.

Pracovní dny jsou pondělí až pátek, nebo dny, kdy byl v poledne zapnutý *Senzor pracovního dne* (např. z integrace Workday). Z 10 dní historie má víkend obvykle málo dní na vlastní zvyklost. Místnost s vlastními *Osobami pro tuto místnost* dostane zvyklosti těchto osob.

**Před odchodem.** Od *Připomenout před obvyklým odchodem* (60 min) před dnešním obvyklým odchodem, dokud je doma někdo z osob místnosti, se místnost, která ještě doporučená není, doporučí, když:

- **vydýchaný vzduch** by byl na řadě ještě před odchodem (vydýchaný vzduch přibývá, jen když je někdo doma, takže po odchodu se nepočítá), nebo
- **vlhkost** by byla na řadě před obvyklým návratem (naučeným tempem, viz [Další větrání](#další-větrání)), nebo
- místnost **čeká na lepší počasí** až za odchod: pak se vyvětrá hned.

Taková místnost má u *Potřeby větrání* `before_leaving` (s `leaving_at` a `back_at`), důvod *než odejdeš* a jde ve výzvě s titulkem **Vyvětrej, než odejdeš** (vlastní druh v *Které notifikace posílat*). Během nočního klidu se nedoporučuje. *Připomenout před obvyklým odchodem* = 0 to vypne.

Senzor *Obvyklý odchod* ukazuje příští obvyklý odchod a naučené časy.

## Přítomnost

Místnost je **obydlená**, když je doma aspoň jedna z jejích osob (stav entity `person` je `home`):

- vlastní *Osoby pro tuto místnost*, pokud jsou nastavené,
- jinak globální *Osoby*,
- bez osob je dům obydlený stále.

Obydlenost rozhoduje o dvou věcech: počítadlo vydýchaného vzduchu běží, jen když je místnost obydlená a zavřená, a výzvy k větrání chodí, jen když je doma někdo z osob místnosti.

## Topná sezóna

Topná sezóna je, když je indikátor topení zapnutý (entita `climate` v režimu `heat`, `auto` nebo `heat_cool`), nebo bez indikátoru, když je venku chladněji než práh (14 °C). Místnost s termostaty je vytápěná, jen když aspoň jeden z nich topí (režim `heat`, `auto` nebo `heat_cool`), takže radiátor a klimatizace můžou být v jedné místnosti; když jsou všechny `off` (nebo `cool`), není vytápěná ani v topné sezóně. Nedostupné termostaty se vynechají. Topení ovlivňuje dobu větrání (kroky 4.5 a 4.6), skóre ochlazení a učení doby chladnutí.

## Co se počítá jako větrání

- **Okenní čidlo:** okno bylo otevřené aspoň *Nejkratší otevření, které se počítá jako větrání* (1 min). Počítadlo vydýchaného vzduchu klesne o podíl doporučené doby, po který bylo okno otevřené, vynásobený 1,25. Od 80 % doporučené doby se vynuluje úplně. Od 40 % doporučené doby se větrání zapíše jako *Naposledy vyvětráno*.
- **Vyvětráno** (tlačítko, služba, *Vyvětráno* v notifikaci): plné vyvětrání. V místnostech bez okenních čidel se do statistik započítá s doporučenou dobou.
- **Ventilátor** místnosti (viz [Ovládání zařízení](#ovládání-zařízení)): dokud běží, jako otevřené okno.
- **Rozpoznané větrání** v místnostech bez okenních čidel (viz [Učení](learning.md#rozpoznání-větrání-bez-okenních-čidel)): plné vyvětrání s doporučenou dobou.

## Místnosti bez oken

Místnost bez vlastních oken (třeba vnitřní chodba) nejde vyvětrat přímo. Do **Větrá se přes místnosti** vyplň sousední místnosti, ze kterých dostává vzduch. Pak:

- Místnost **nikdy nedostane vlastní výzvu**.
- Když potřebuje vyvětrat, doporučí se místo ní soused **s nejvyšší potřebou**. Dostane **delší** z obou dob a poznámku *nech otevřené dveře: Chodba*. Když je okno u některého souseda už otevřené, nic dalšího se nedoporučí.
- **Každé vyvětrání sousedů se započítá i této místnosti**: okenní čidlo, *Vyvětráno* (tlačítko), *Vyvětráno* v notifikaci. Aktualizuje se *Naposledy vyvětráno*, *Počet větrání dnes* i *Doba větrání dnes*. Podíl vyvětrání se převezme od souseda. Okna více sousedů otevřená současně se počítají jako **jedno** větrání; přičtou se jen minuty, které ještě započítané nebyly.
- Rozpoznávání větrání podle poklesu hodnot je u takové místnosti vypnuté.
- Místnost dostane senzor *Větrá se přes*, sousedé senzor *Větrá i místnosti*.

Časové konstanty takové místnosti se neučí (nemá okenní čidla), její stav učení je *Neučí se*.

## Ovládání zařízení

Místnost může nechat integraci spínat svá zařízení místo pouhého doporučení (nastavení místnosti → *Ovládání zařízení*, výchozí stav vypnuto):

- **Ventilátor nebo spínač** (`fan`, `switch` nebo `input_boolean`), třeba ventilátor v garáži, sklepě nebo koupelně,
- **Otevírat okna na motor**: okna na motor (`cover`) mezi *Okny a dveřmi* místnosti,
- **Odvlhčovač** (`humidifier`, `switch` nebo `input_boolean`).

Celý dům dostane přepínač **Automatické ovládání** (jen když má některá místnost zařízení). Když ho vypneš, integrace nic nespustí a hned vypne nebo zavře všechno, co sama spustila. Každé sepnutí odpálí událost `fresh_air_advisor_device` (viz [Události](entities.md#události)).

### Ventilátor

Ventilátor se zapne, když platí všechno z toho:

- místnost je doporučená k vyvětrání (po nočním klidu a čekání na lepší počasí, viz výše),
- není odložená,
- doma je aspoň jedna z osob místnosti, nebo je zapnuté *Ventilátor a odvlhčovač i když nikdo není doma*,
- není noční klid místnosti, nebo je zapnuté *Ventilátor a odvlhčovač i v nočním klidu*; pak ventilátor běží i tehdy, když větrání odkládá jen noční klid,
- ventilátor je vypnutý a dostupný,
- místo něj se neotevřou okna na motor (viz níže).

Běží po dobu větrání doporučenou při spuštění a pak se vypne. Místnost kvůli tomu **nedostane výzvu k větrání**. Dokud ventilátor běží (zapnutý integrací i ručně), místnost se bere jako větraná, stejně jako při otevřeném okně: počítadlo vydýchaného vzduchu, *Naposledy vyvětráno*, *Počet větrání dnes* i učení (viz [Co se počítá jako větrání](#co-se-počítá-jako-větrání)). *Vyvětráno*, *Okno je otevřené moc dlouho* a *Prší* jsou jen pro okna. Rozpoznávání větrání z poklesu hodnot čidel je v místnosti s ventilátorem vypnuté.

Ventilátor, který je 2 minuty po zapnutí nebo později pořád vypnutý, vypnul někdo ručně. Integrace ho pak nechá vypnutý, dokud potřeba nepomine, a místnost dostane obvyklou výzvu. Stejně, když ventilátor není dostupný nebo příkaz selže. Ventilátoru, který už běží, si integrace nevšímá.

### Okna na motor

Okna se otevřou, když platí všechno z toho:

- místnost je doporučená k vyvětrání a není odložená,
- doma je aspoň jedna z osob místnosti; bez nastavených osob se neotevřou nikdy (dům by se pořád bral jako obydlený),
- není noční klid místnosti (okna na motor se v nočním klidu neotevírají nikdy),
- neprší (viz [Teď prší](#teď-prší)),
- vítr není nad *Okna na motor nechat zavřená nad větrem* (30 km/h): rychlost větru z entity počasí, nárazy, pokud je hlásí; bez entity počasí nebo údajů o větru se vítr nehlídá,
- všechna okna na motor místnosti jsou dostupná.

Po doporučené době se zase zavřou, nebo hned, když začne pršet, vítr se zvedne nad limit, všechny osoby místnosti odejdou, začne noční klid místnosti nebo se vypne *Automatické ovládání*. Když je všechna někdo zavře ručně (2 minuty po otevření nebo později), integrace je nechá být, dokud potřeba nepomine. Místnost s oběma zařízeními použije okna, když se smí otevřít, jinak ventilátor.

U oken, která otevřela integrace, nechodí *Vyvětráno*, *Okno je otevřené moc dlouho* ani *Prší*, a ještě 5 minut poté, co je zavřela, také ne.

### Odvlhčovač

Odvlhčovač se zapne, když je relativní vlhkost aspoň *Vysoká vlhkost* (60 %) a větrání by nepomohlo (venku není sušeji aspoň o hodnotu *Venku sušeji aspoň o*, atribut `effective_for_humidity` je false), není otevřené okno a neběží ventilátor, doma je někdo z osob místnosti a není noční klid místnosti (nebo to dva přepínače místnosti dovolí) a odvlhčovač je vypnutý a dostupný.

Vypne se na *Cílové vlhkosti* (50 %), nebo když se otevře okno či spustí ventilátor, venku je dost sucho, aby větrání pomohlo, začne noční klid místnosti nebo všichni odejdou (pokud to není dovolené), nebo se vypne *Automatické ovládání*. Když ho někdo vypne ručně, zůstane vypnutý, dokud podmínky pro zapnutí přestanou platit. Integrace ho jen zapíná a vypíná; vlastní nastavení vlhkosti odvlhčovače dál platí.

### Po restartu

Každé zařízení, které integrace spustila, se ukládá i s plánovaným koncem. Po restartu nebo znovunačtení se ventilátor vypne a okna zavřou v plánovaný čas a odvlhčovač běží, dokud místnost nevyschne.

## Další větrání

Senzor *Další větrání* je odhad:

- Když je místnost doporučená: okamžik, kdy začala být potřeba.
- Když ji odkládá noční klid: konec nočního klidu. Když čeká na lepší počasí: hodina, na kterou čeká.
- Jinak dřívější z:
  - **vydýchaný vzduch** (jen bez čidla CO₂ a s prahem nejvýš 80): kdy počítadlo obydlených minut dosáhne `práh / 80 · interval`. S výchozími hodnotami je to 210 minut, kdy je někdo doma. Odhad počítá s tím, že bude někdo doma celou dobu, takže se posouvá, když nikdo doma není.
  - **vlhkost** (potřebuje naučené tempo přibývání vlhkosti, viz [Učení](learning.md#tempo-přibývání-vlhkosti), a větrání účinné na vlhkost): kdy vnitřní RV naučeným tempem dosáhne `cíl + (vysoká − cíl) · min(práh, 70) / 70`.

Hodnota se zaokrouhluje na minuty a změní se, jen když se nový odhad liší aspoň o 5 minut. Jinak by každý přepočet zapsal nový stav.

Atributy říkají proč, v jazyce notifikací:

- `reason`: `due` (doporučeno teď), `before_leaving`, důvod odložení (`quiet_hours`, `drier`, `warmer`, `cooler`, `rain`), `stale_air` nebo `humidity` (dřívější část), `none` (bez odhadu),
- `reason_text`: totéž slovy. U odloženého větrání je to text čekání (*Počká do 07:00: noční klid*). Když je dřív vydýchaný vzduch nebo odhad není, řekne, proč se neodhaduje vlhkost: *tempo přibývání vlhkosti se teprve učí* (`humidity_forecast: not_learned`), *vlhkost přibývá jen pomalu* (naučené tempo nejvýš 0,05 g/m³ za hodinu, `slow`), *větrání by teď nevysušilo* (`not_effective`); bez odhadu vydýchaného vzduchu i *vydýchaný vzduch hlídá CO₂ čidlo*,
- `stale_air_at`, `humidity_at`: obě části odhadu, zaokrouhlené na minuty,
- `humidity_forecast`: `ok`, `not_learned`, `slow`, `not_effective`, nebo `reached` (vlhkost už je na úrovni, na kterou odhad čeká).

## Odložení

*Odložit 1 h* v notifikaci nebo služba `snooze` potlačí výzvy pro místnost na danou dobu. Místnost může být dál doporučená (entita to ukazuje), počká jen notifikace.
