# Učení

🇬🇧 [English](../en/learning.md) · 🇨🇿 **Čeština** · [Obsah](README.md)

Každá místnost je jiná: malá místnost s velkým oknem se vyvětrá za dvě minuty, velká s jedním malým oknem za deset. Masivní zdi drží teplo, lehké ho rychle ztratí. Integrace se u každé místnosti učí tři vlastnosti a používá je pro dobu větrání a pro odhad dalšího větrání.

| Co | Výchozí | K čemu | Potřebuje |
|---|---|---|---|
| Doba výměny vlhkosti τₕ | 6 min | Jak dlouho větrat, aby se místnost vysušila | Okenní čidla |
| Doba chladnutí τₜ | 60 min | Jak dlouho větrat, aby místnost moc nevychladla | Okenní čidla, venku zima |
| Tempo přibývání vlhkosti | – | Odhad *Dalšího větrání* | Jen čidla místnosti |

Ventilátor místnosti nastavený v *Ovládání zařízení* se počítá jako okenní čidlo: místnost se učí i z jeho běhů (viz [Ovládání zařízení](how-it-works.md#ovládání-zařízení)). V místnosti s okny i ventilátorem se naučené hodnoty smíchají z obou.

## Model

Po otevření okna se vnitřní hodnota (absolutní vlhkost nebo teplota) blíží venkovní exponenciálně:

```
x(t) = x_venku + (x_začátek − x_venku) · e^(−t/τ)
```

**Časová konstanta τ** říká, jak rychle: za τ minut zmizí asi 63 % rozdílu mezi vnitřkem a venkem, za 2τ asi 86 %, za 3τ asi 95 %. Vlhkost se vymění rychle (minuty), protože se mění jen vzduch. Teplota je mnohem pomalejší (desítky minut), protože stěny a nábytek drží teplo a čerstvý vzduch zase ohřejí.

## Jak se větrání naučí

1. **Okno se otevře.** Integrace si uloží vnitřní teplotu a absolutní vlhkost a venkovní hodnoty.
2. **Během otevření** si drží nejnižší vnitřní hodnoty.
3. **Po zavření** počká ještě 5 minut, protože bezdrátová čidla hlásí se zpožděním, a dál hlídá nejnižší hodnoty.
4. Z počáteční hodnoty, nejnižší hodnoty, venkovní hodnoty a doby otevření spočítá τ:

   ```
   τ = −minuty / ln((x_nejnižší − x_venku) / (x_začátek − x_venku))
   ```

5. Nová hodnota se omezí na rozumný rozsah (τₕ 2–90 min, τₜ 5–300 min) a započítá se do naučené hodnoty **klouzavým průměrem**. První větrání mají větší váhu: první větrání výchozí hodnotu úplně nahradí, druhé má váhu polovinu, třetí třetinu, čtvrté čtvrtinu. Od pátého větrání má každé další váhu 20 %. Místnost tak rychle dostane vlastní hodnoty a pozdější jednotlivé divné větrání je nerozhodí.

### Kdy se větrání použije

| Podmínka | Proč |
|---|---|
| Okno bylo otevřené 3–60 min | Kratší otevření nese málo informací. Po hodině je místnost většinou stejná jako venek a konec křivky nic neřekne. |
| Integrace viděla okno se otevřít | Když bylo okno otevřené už při restartu Home Assistantu nebo znovunačtení integrace, počáteční hodnoty nejsou známé. |
| Vlhkost: vnitřek a venek se liší aspoň o 1 g/m³ | Bez rozdílu se nic měřitelného nestane. |
| Chladnutí: venku je aspoň o 5 °C chladněji | Totéž. V létě se doba chladnutí naučit nedá. |
| Byla naměřena jasná změna | Nejnižší hodnota se posunula o víc než 3 % a méně než 97 % rozdílu. Jinak čidlo nezareagovalo (je moc daleko od okna nebo moc pomalé), nebo se místnost úplně vyrovnala s venkem. |

Vlhkost a chladnutí se posuzují zvlášť: z jednoho podzimního větrání se může naučit výměna vlhkosti, ale ne chladnutí.

## Stav učení

Diagnostický senzor **Stav učení** u každé místnosti ukazuje, kde učení je:

| Stav | Význam |
|---|---|
| Učí se | Méně než 5 použitelných větrání pro vlhkost, nebo (v topné sezóně) pro chladnutí. |
| Naučeno | Aspoň 5 použitelných větrání pro vlhkost a v topné sezóně i pro chladnutí. Učení pokračuje s každým větráním, hodnoty se jen mění pomaleji. |
| Neučí se (bez okenního čidla) | Místnost nemá okenní čidla (třeba místnost větraná přes jiné). Časové konstanty zůstávají výchozí, tempo přibývání vlhkosti se učí i tak. |

Mimo topnou sezónu se doba chladnutí naučit nedá, takže stav závisí jen na výměně vlhkosti.

Atributy:

| Atribut | Význam |
|---|---|
| `humidity_airings`, `temperature_airings` | Počet větrání použitých pro každou hodnotu. |
| `airings_needed` | 5. |
| `progress` | 0–100 %. V topné sezóně mají obě hodnoty poloviční váhu, mimo ni se počítá jen vlhkost. |
| `last_airing_at`, `last_airing_minutes` | Poslední posouzené větrání. |
| `last_airing_humidity`, `last_airing_temperature` | Jak se použilo: `learned` (naučeno), nebo proč ne: `restarted` (okno bylo otevřené už při restartu), `too_short` (moc krátké), `too_long` (moc dlouhé), `small_difference` (uvnitř a venku moc podobně), `unclear` (nenaměřena jasná změna). V rozhraní se zobrazují přeložené. |

Samotné naučené hodnoty jsou diagnostické senzory **Naučená doba výměny vlhkosti** a **Naučená doba chladnutí**. Jejich atributy ukazují počet vzorků, tempo přibývání vlhkosti a posledních pět větrání s naměřenými poklesy.

## Tempo přibývání vlhkosti

Když je místnost zavřená a někdo je doma, integrace měří, jak rychle v ní roste absolutní vlhkost (g/m³ za hodinu), v krocích aspoň po 30 minutách. Poklesy (vysoušení topením, otevřené dveře) a nárůsty přes 3 g/m³ za hodinu (sprcha) ignoruje. Hodnota se průměruje (nové měření má váhu 20 %) a používá se pro vlhkostní část odhadu [Dalšího větrání](how-it-works.md#další-větrání). U senzorů naučených dob je jako `moisture_rate_g_m3_h`.

## Rozpoznání větrání bez okenních čidel

V místnostech bez okenních čidel (a se zapnutým *Poznat větrání i bez okenních čidel*) se větrání pozná, když během 15 minut klesne teplota aspoň o 1 °C **a** absolutní vlhkost aspoň o 0,6 g/m³, nebo když samotná absolutní vlhkost klesne aspoň o 1,5 g/m³ (teploměr daleko od okna se skoro neochladí), a uvnitř je přitom aspoň o 3 °C tepleji než venku. Počítá se pak jako plné vyvětrání s doporučenou dobou a další rozpoznání je možné až po 45 minutách. Nic se z něj neučí. Místnosti větrané přes jiné rozpoznávání nepoužívají, jejich větrání se převezme od sousedů.

## Vynulování

Služba `fresh_air_advisor.reset_learning` zapomene naučené hodnoty vybraných místností (nebo všech). Hodí se po změně, kvůli které by staré hodnoty byly špatně: nová okna, přesunuté čidlo, rekonstrukce. Denní statistiky a čas od posledního větrání zůstanou.

## Diagnostika

*Stáhnout diagnostická data* u integrace nebo zařízení místnosti dá soubor JSON s nastavením, naučenými hodnotami, posledními 20 větráními s naměřenými poklesy a aktuálním vyhodnocením každé místnosti. Přilož ho, když hlásíš problém. Jména lidí jsou v něm skrytá (viz [Diagnostika](entities.md#diagnostika)).
