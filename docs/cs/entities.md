# Entity, služby a události

🇬🇧 [English](../en/entities.md) · 🇨🇿 **Čeština** · [Obsah](README.md)

ID entit níže jsou z anglické instalace. Část za názvem zařízení se řídí jazykem Home Assistantu (v české instalaci třeba `sensor.loznice_potreba_vetrani`). `<místnost>` je název zařízení místnosti.

## Celý dům

Vlastní zařízení integrace (jmenuje se jako instance, např. *Větrání*).

| Entita | Stav | Atributy |
|---|---|---|
| `binary_sensor.<název>_airing_recommended_somewhere` (*Někde je potřeba větrat*) | Zapnuto, když je doporučená aspoň jedna místnost | `rooms`: `{místnost: minuty}` doporučených místností |
| `sensor.<název>_advice` (*Doporučení*) | `ok`, nebo doporučené místnosti s minutami (např. *Ložnice 8 min*) | `title`, `message`: text poslední notifikace (vestavěný nebo od AI) |
| `sensor.<název>_outdoor_absolute_humidity` (*Venkovní absolutní vlhkost*) | g/m³ | `outdoor_temperature`, `outdoor_humidity`, `someone_home`, `heating_season`, `forecast` (hodinová předpověď: `ok`, `no_humidity`, `not_supported`, `unavailable`, `off`, viz [Řešení problémů](troubleshooting.md#větrání-čeká-na-lepší-počasí)), `raining` (teď prší: entita počasí a/nebo čidlo deště, viz [Teď prší](how-it-works.md#teď-prší)) |
| `sensor.<název>_usual_departure` (*Obvyklý odchod*) | Příští obvyklý odchod (čas), bez zvyklostí neznámý | `status`: `ok`, `irregular` (pravidelný odchod se nenašel), `no_people`, `no_history` (bez recorderu), `off`; `workday_departure`, `workday_return`, `workday_days` (např. *8/8*: dny blízko obvyklého času / dny toho druhu), totéž s `other_` pro ostatní dny. Viz [Než odejdeš](how-it-works.md#než-odejdeš) |
| `switch.<název>_notifications` (*Notifikace*) | Notifikace zapnuté/vypnuté | – |
| `switch.<název>_automatic_control` (*Automatické ovládání*) | Automatické ovládání zařízení místností zapnuté/vypnuté; vypnutí zastaví zařízení, která integrace spustila. Jen když má některá místnost zařízení (viz [Ovládání zařízení](how-it-works.md#ovládání-zařízení)) | – |

## Každá místnost

Každá místnost je samostatné zařízení.

### Doporučeno větrat

`binary_sensor.<místnost>_airing_recommended`: zapnuto, když se má místnost vyvětrat teď (viz [Jak rozhoduje](how-it-works.md#3-potřeba-větrání-a-doporučení)). Vypnuto, když je otevřené okno a když doporučení odkládá noční klid nebo čeká na lepší počasí.

Atributy: `duration_min`, `need`, `reasons` (kódy), `reasons_text` (v jazyce notifikací).

### Potřeba větrání

`sensor.<místnost>_airing_need`: 0–100 %, nejvyšší dílčí skóre.

| Atribut | Význam |
|---|---|
| `recommended` | Totéž co binární senzor |
| `window_open` | Okno místnosti je otevřené, nebo běží její ventilátor |
| `heating` | Místnost je vytápěná (topná sezóna, a když má místnost termostaty, aspoň jeden z nich topí) |
| `occupied` | Aspoň jedna z osob místnosti je doma |
| `reasons`, `reasons_text` | Proč: `humidity_high`, `mould_risk`, `co2_high`, `stale_air`, `cooling`, `air_dry_keep_short`, `outside_too_humid` |
| `humidity_score`, `mould_score`, `air_score`, `cooling_score` | Dílčí skóre 0–100 |
| `effective_for_humidity` | Venkovní vzduch nese aspoň o *Venku sušeji aspoň o* (0,5 g/m³) méně vody, takže větrání místnost vysuší |
| `abs_humidity_outdoor` | g/m³ |
| `occupied_minutes_since_airing` | Počítadlo vydýchaného vzduchu |
| `device`, `device_until` | Zařízení, které v místnosti právě spustila integrace (`windows`, `fan` nebo `dehumidifier`), a jeho plánovaný konec (u odvlhčovače žádný) |
| `snoozed_until` | Konec odložení |
| `deferred_until`, `deferred_reason` | Větrání je potřeba, ale je odložené do této doby: `quiet_hours` = noční klid, nebo čekání na lepší počasí (`drier`, `warmer`, `cooler`, `rain`, viz [Čekání na lepší počasí](how-it-works.md#čekání-na-lepší-počasí)) |
| `deferred_text` | Totéž slovy, např. *Počká do 14:00: venku bude sušeji (−1.7 g/m³)* |
| `deferred_humidity_change`, `deferred_temperature_change` | Očekávaná změna venku oproti teď při čekání na lepší počasí (g/m³, záporná = sušeji; °C) |
| `before_leaving`, `leaving_at`, `back_at` | Doporučeno kvůli obvyklému odchodu v `leaving_at`, návrat v `back_at` (viz [Než odejdeš](how-it-works.md#než-odejdeš)) |
| `aired_via` | U místnosti bez oken: místnosti, přes které se větrá |
| `also_airs` | Místnosti bez oken, jejichž potřeba se přidala k aktuálnímu doporučení této místnosti |

### Doporučená doba větrání

`sensor.<místnost>_recommended_airing_time`: minuty s okny dokořán.

| Atribut | Význam |
|---|---|
| `expected_temperature_drop` | °C po větrání po doporučenou dobu |
| `expected_humidity_after` | Relativní vlhkost po vyvětrání, při teplotě místnosti |
| `limited_by` | `max_duration` nebo `temperature`, když se doba zkrátila, jinak prázdné |
| `window_open_minutes` | Jak dlouho je okno právě otevřené |

### Další senzory místnosti

| Entita | Význam |
|---|---|
| `sensor.<místnost>_absolute_humidity` (*Absolutní vlhkost*) | Vnitřní absolutní vlhkost, g/m³ |
| `sensor.<místnost>_dew_point` (*Rosný bod*) | °C; s americkými jednotkami ho Home Assistant ukáže ve °F, případně v jednotce zvolené v nastavení entity |
| `sensor.<místnost>_mould_risk_surface_humidity` (*Riziko plísně*) | Relativní vlhkost u nejchladnějšího místa, % (plíseň roste zhruba nad 80 %) |
| `sensor.<místnost>_last_aired` (*Naposledy vyvětráno*) | Čas posledního započítaného větrání (aspoň 40 % doporučené doby) |
| `sensor.<místnost>_next_airing` (*Další větrání*) | Odhad času (viz [Další větrání](how-it-works.md#další-větrání)). Atributy: `reason` (`due`, `before_leaving`, důvod odložení jako `quiet_hours` nebo `drier`, `stale_air`, `humidity`, `none`), `reason_text` (totéž slovy, např. *Vzduch se vydýchá, dokud je někdo doma (tempo přibývání vlhkosti se teprve učí)*), `stale_air_at` a `humidity_at` (obě části odhadu, prázdné, když se neodhadují), `humidity_forecast` (`ok`, `not_learned`, `slow`, `not_effective`, `reached`) |
| `sensor.<místnost>_airing_time_today` (*Doba větrání dnes*) | Minuty s otevřeným oknem dnes, nuluje se o půlnoci, ukládá se do dlouhodobých statistik. Atributy: `last_airing_minutes`, `window_open_minutes`, `estimated` (true u místností bez okenních čidel, kde se použije doporučená doba) |
| `sensor.<místnost>_airings_today` (*Počet větrání dnes*) | Počet větrání dnes |
| `sensor.<místnost>_aired_through` (*Větrá se přes*) | Jen místnosti s *Větrá se přes místnosti*: názvy těchto místností |
| `sensor.<místnost>_also_airs` (*Větrá i místnosti*) | Jen místnosti, přes které se větrají jiné: názvy těchto místností |
| `button.<místnost>_mark_as_aired` (*Vyvětráno*) | Označí místnost jako právě vyvětranou. Hlavně pro místnosti bez okenních čidel |

### Diagnostické senzory

| Entita | Význam |
|---|---|
| `sensor.<místnost>_learning_status` (*Stav učení*) | `learning` (učí se), `learned` (naučeno), `not_learning` (neučí se), viz [Stav učení](learning.md#stav-učení) |
| `sensor.<místnost>_learned_humidity_exchange_time` (*Naučená doba výměny vlhkosti*) | τₕ, minuty |
| `sensor.<místnost>_learned_cooling_time` (*Naučená doba chladnutí*) | τₜ, minuty |

Senzory naučených dob mají atributy `samples`, `moisture_rate_g_m3_h` a `recent_airings` (posledních pět větrání: čas, minuty, venkovní teplota, naměřené poklesy a spočítané τ).

## Služby

Každá služba má volitelné `entity_id`: libovolná entita místnosti cílí na tu místnost, entita zařízení celého domu cílí na všechny místnosti té instance. Bez `entity_id` jde o všechny místnosti všech instancí.

| Služba | Pole | Co dělá |
|---|---|---|
| `fresh_air_advisor.snooze` (*Odložit*) | `minutes` (0–1440, výchozí 60, 0 odložení zruší) | Žádné připomínky pro místnosti po tuto dobu |
| `fresh_air_advisor.mark_ventilated` (*Označit jako vyvětrané*) | – | Místnosti byly právě vyvětrané |
| `fresh_air_advisor.reset_learning` (*Zapomenout naučené*) | – | Zapomene naučené hodnoty (viz [Vynulování](learning.md#vynulování)) |
| `fresh_air_advisor.evaluate` (*Vyhodnotit teď*) | `notify` (výchozí false) | Vyhodnotí hned. S `notify: true` nejdřív vynuluje rozestup připomínek, takže když je větrání doporučené, notifikace odejde (noční klid, odložení a přítomnost platí dál) |

## Události

Události se vyvolají, i když je daný druh notifikace nebo všechny notifikace vypnuté, takže na ně mohou reagovat vlastní automatizace.

| Událost | Kdy | Data |
|---|---|---|
| `fresh_air_advisor_recommendation` | Odchází připomínka (stejná pravidla jako notifikace, po sbírání, bez přepínače notifikací) | `entry_id`, `outdoor_temperature`, `rooms`: údaje o místnostech na řadě, nejpotřebnější první; `also_rooms`: místnosti těsně pod prahem, které se do zprávy přidaly |
| `fresh_air_advisor_aired_enough` | Otevřené okno dosáhlo doporučené doby | `entry_id`, údaje o místnosti, `open_minutes`, `recommended_minutes` |
| `fresh_air_advisor_close_window` | Okno zůstává otevřené moc dlouho a venku je zima | `entry_id`, údaje o místnosti, `open_minutes`, `recommended_minutes` |
| `fresh_air_advisor_rain` | Začalo pršet a okna jsou otevřená (nejvýš jednou za hodinu, viz [Prší](notifications.md#prší)) | `entry_id`, `rooms`: `[{room, open_minutes}]` místností s otevřeným oknem |
| `fresh_air_advisor_device` | Integrace sepnula zařízení místnosti (viz [Ovládání zařízení](how-it-works.md#ovládání-zařízení)), nebo zjistila, že ho někdo ručně vypnul či zavřel | `entry_id`, `room`, `device` (`fan`, `windows`, `dehumidifier`), `entity_ids`, `action` (`on` = zapnuto nebo otevřeno, `off`), `reason` (on: `needed`, `humid`; off: `done`, `dry`, `rain`, `wind`, `away`, `quiet_hours`, `airing` (otevřelo se okno nebo spustil ventilátor), `airing_helps`, `disabled`, `manual`), `minutes` (on: plánovaná doba, u odvlhčovače žádná; off: jak dlouho běželo) |

Teploty v atributech a událostech jsou vždy ve °C, bez ohledu na systém jednotek.

Údaje o místnosti: `room`, `duration_min`, `need`, `temperature`, `humidity`, `abs_humidity_in`, `abs_humidity_out`, `surface_rh`, `expected_temp_drop`, `expected_rh_after`, `heating`, `reasons`, `reasons_text`, `limited_by`, `via_rooms` (místnosti bez oken větrané přes tuto), `before_leaving`, `leaving_at`, `back_at`.

Příklad automatizace: [`examples/automation_tts.yaml`](../../examples/automation_tts.yaml).

## Diagnostika

*Stáhnout diagnostická data* dá možnosti, nastavení každé místnosti, její stav (naučené hodnoty, posledních 20 větrání, statistiky) a aktuální vyhodnocení, plus venkovní hodnoty, stav předpovědi, příštích 12 hodin předpovědi a místnosti, které čekají na lepší počasí. Osoby (i *Posílat jen těmto osobám*), notify služby a doplňující pokyny pro AI jsou nahrazené `**REDACTED**`, protože obvykle obsahují jména; názvy místností, entity čidel a všechny hodnoty zůstávají.
