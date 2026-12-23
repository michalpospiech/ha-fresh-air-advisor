# Nastavení

🇬🇧 [English](../en/configuration.md) · 🇨🇿 **Čeština** · [Obsah](README.md)

Nastavení je na třech místech: v prvním nastavení, u každé místnosti a v možnostech integrace (*Nastavení → Zařízení a služby → Fresh Air Advisor → Nastavit*). Možnosti jsou rozdělené do sekcí, každou jde sbalit.

Teploty ve formulářích se řídí systémem jednotek Home Assistantu (*Nastavení → Systém → Obecné*): s americkými jednotkami jsou ve °F. Integrace je ukládá ve °C, takže změna systému jednotek nastavení nerozbije. Hodnoty níže jsou ve °C.

## Venkovní podmínky

| Nastavení | Výchozí | Význam |
|---|---|---|
| Venkovní teplota | – | Čidlo venkovní teploty. Místní čidlo je přesnější než meteoslužba. Fahrenheity se převedou. |
| Venkovní vlhkost | – | Čidlo relativní vlhkosti venku. |
| Počasí (weather) | – | Entita počasí. Použije se pro teplotu nebo vlhkost, kdykoli čidlo výše chybí nebo není dostupné. S hodinovou předpovědí může větrání také počkat na lepší počasí (*Čekat na lepší počasí nejvýš* v *Jemném doladění*). |
| Čidlo deště | – | Volitelný `binary_sensor` venku, zapnuto = mokro (poslouží i zátopové čidlo). Reaguje rychleji než předpověď a rozhoduje, jestli teď prší. Viz [Teď prší](how-it-works.md#teď-prší). |
| Použít čidlo deště | Spolu s počasím | Jak se čidlo deště a entita počasí kombinují: *Spolu s počasím* (prší, když to hlásí jedno z nich), *Jen jako potvrzení* (prší, když to hlásí obě) nebo *Místo počasí* (rozhoduje jen čidlo). |

Pro obě hodnoty je potřeba aspoň jeden zdroj. Venkovní hodnoty ovlivňují skoro všechno: jestli větrání místnost vysuší, dobu větrání, riziko plísně i učení. Čidlo na přímém slunci ukazuje nesmysly. Patří do radiačního krytu a do stínu, ideálně na severní stranu.

## Přítomnost a topení

| Nastavení | Výchozí | Význam |
|---|---|---|
| Osoby | – | Entity `person`. Doporučení chodí, jen když je aspoň jedna z nich doma, a vydýchaný vzduch se počítá, jen když je někdo doma. Prázdné = dům je stále obydlený. |
| Indikátor topení | – | `input_boolean`, `switch` nebo `binary_sensor`, který je v topné sezóně `on`, nebo entita `climate` v režimu `heat`, `auto` či `heat_cool`. |
| Topná sezóna pod venkovní teplotou | 14 °C (−10 až 25) | Použije se, když není nastavený indikátor: pod touto venkovní teplotou je topná sezóna. |
| Připomenout před obvyklým odchodem | 60 min (0–180) | Jak dlouho před obvyklým odchodem (naučeným z historie osob) doporučit místnosti, které by bylo potřeba vyvětrat dřív, než se všichni vrátí. 0 = vypnuto. Viz [Než odejdeš](how-it-works.md#než-odejdeš). |
| Senzor pracovního dne | – | Volitelný `binary_sensor`, zapnuto = pracovní den (např. z integrace Workday). Bez něj jsou pracovní dny pondělí až pátek. |

Nepoužívej entitu, která se přes den zapíná a vypíná (třeba běh kotle). Topná sezóna rozhoduje, jestli se doba větrání zkrátí kvůli teplu v místnosti, takže by se měla měnit nejvýš jednou za pár dní.

## Notifikace

| Nastavení | Výchozí | Význam |
|---|---|---|
| Upozornit telefony lidí, kteří jsou doma | zapnuto | Posílá do aplikace Companion vybraných osob, které jsou právě doma. Telefon se najde přes `device_trackers` osoby. |
| Posílat jen těmto osobám | – | Notifikace na telefon dostanou jen tyto osoby; nic nevybráno = všichni (jako dřív). Ostatní se dál počítají do přítomnosti, třeba děti, jejichž tablet hlásí, že jsou doma. Osoba přidaná později nedostane nic, dokud ji sem nepřidáš. |
| Další notify služby | – | Dostanou vždy všechny místnosti, např. `notify.family` nebo Telegram. |
| Minimální rozestup připomínek pro místnost | 120 min (10–1440) | Místnost se znovu připomene až po této době. |
| Noční klid od / do | 22:00 / 07:00 | V tuto dobu nechodí výzvy k větrání. Stejný začátek i konec noční klid vypne. Místnost může mít vlastní (viz [Místnost](#místnost)). |
| Odložit nenaléhavé větrání během nočního klidu | zapnuto | Během nočního klidu se místnost neoznačí k vyvětrání, pokud nejde o naléhavou potřebu, a *Další větrání* ukáže konec nočního klidu. Viz [Noční klid](how-it-works.md#noční-klid). |
| Sbírat připomínky po dobu | 3 min (0–30) | Místnosti, které přijdou na řadu během této doby, dorazí v jedné zprávě, místnosti těsně pod prahem se přidají. 0 = poslat hned. Viz [Jedna zpráva místo mnoha](notifications.md#jedna-zpráva-místo-mnoha). |
| Nejvíc zpráv za hodinu na příjemce | 0 (0–20) | 0 = bez omezení. *Okno je otevřené moc dlouho* a *Prší* se nikdy nezadrží. |
| Kopírovat doporučení do oznámení v Home Assistantu | zapnuto | Celé doporučení se ukáže i pod zvonkem v Home Assistantu, další ho nahradí a zmizí, když už žádná místnost nepotřebuje vyvětrat. |
| Které notifikace posílat | všech pět | *Čas vyvětrat*, *Vyvětrej, než odejdeš*, *Vyvětráno*, *Okno je otevřené moc dlouho*, *Prší*. Nezaškrtnuté druhy se neposílají, entity a události se ale aktualizují dál. |
| Tlačítka v notifikaci | zapnuto | Přidá do notifikací aplikace Companion tlačítka *Vyvětráno* a *Odložit 1 h*. |
| Po klepnutí otevřít | – | Cesta v Home Assistantu, kterou otevře klepnutí na notifikaci v telefonu, např. `/dashboard-vetrani`. |
| Jazyk notifikací | jazyk Home Assistantu | Čeština, slovenština, polština, němčina, maďarština, italština nebo angličtina. |

Podrobnosti jsou v kapitole [Notifikace](notifications.md).

## AI (volitelné)

| Nastavení | Výchozí | Význam |
|---|---|---|
| Entita AI Task | – | Libovolná entita `ai_task` (OpenAI, Google, Ollama…). Přepíše text notifikace *Čas vyvětrat*. |
| Doplňující pokyny pro AI | – | Např. *Buď vtipný, oslovuj rodinu jménem.* |

Generuje se jen text. Rozhodnutí a čísla jsou vždy z vestavěného modelu. Když AI selže, pošle se vestavěný text.

## Jemné doladění

| Nastavení | Výchozí | Rozsah | Význam |
|---|---|---|---|
| Cílová vlhkost | 50 % | 30–70 | Relativní vlhkost, na kterou má větrání dostat místnost. Nad ní začíná skóre vlhkosti. |
| Vysoká vlhkost | 60 % | 40–90 | Nad ní je větrání jasně potřeba (skóre vlhkosti 70 a víc). |
| Suchý vzduch pod | 35 % | 15–50 | Pod touto vlhkostí se větrá co nejkratší dobu. |
| Větrat nejméně každých | 240 min | 30–1440 | Pro místnosti bez čidla CO₂: jak dlouho musí být někdo doma od posledního větrání, aby skóre vydýchaného vzduchu dosáhlo 80. |
| Doporučit od potřeby | 70 % | 10–100 | Místnost se doporučí, když její potřeba dosáhne této hodnoty. Vyšší = méně doporučení. |
| Max. pokles teploty při topení | 2 °C | 0,2–6 | Při topení se doba větrání zkrátí tak, aby vzduch v místnosti vychladl nejvýš o tolik. |
| Minimální doba větrání | 3 min | 1–30 | Žádné doporučení není kratší. |
| Maximální doba větrání | 20 min | 3–120 | Mimo topnou sezónu. |
| Maximální doba větrání při topení | 10 min | 2–60 | V topné sezóně. |
| Teplotní faktor stěn (fRsi) | 0,70 | 0,40–0,95 | Kvalita nejchladnějšího místa na stěnách pro riziko plísně: 0,7 typický starší dům, 0,8+ dobře zateplený, 0,5 špatný tepelný most. |
| Maximální komfortní teplota | 25 °C | 18–32 | Nad ní navrhne větrání kvůli ochlazení, když je venku chladněji (mimo topnou sezónu). |
| Navrhovat ochlazení větráním | zapnuto | | Zapíná skóre chlazení. |
| Nejkratší otevření, které se počítá jako větrání | 1 min | 0–15 | Kratší otevření se nepočítá jako větrání a nenuluje čas od posledního větrání. Jeho minuty se ale započítají do *Doby větrání dnes*. |
| Poznat větrání i bez okenních čidel | zapnuto | | V místnostech bez okenních čidel pozná větrání podle rychlého poklesu teploty a vlhkosti, nebo velkého poklesu samotné vlhkosti. Viz [Učení](learning.md#rozpoznání-větrání-bez-okenních-čidel). |
| Venku sušeji aspoň o | 0,5 g/m³ | 0,1–3 | Větrání se počítá jako vysoušení, jen když venkovní vzduch nese aspoň o tolik méně vody (absolutní vlhkost) než vzduch v místnosti. Pod tím zůstávají skóre vlhkosti a plísně na 0. Vyšší hodnota = kvůli vlhkosti se větrá, jen když to zřetelně pomůže. Viz [Absolutní vlhkost](how-it-works.md#1-absolutní-vlhkost). |
| Okna na motor nechat zavřená nad větrem | 30 km/h | 0–150 | Okna na motor, která otevírá integrace, zůstanou zavřená (a zavřou se), když je vítr z entity počasí silnější, nárazy, pokud je hlásí. 0 = vítr nehlídat. Viz [Ovládání zařízení](how-it-works.md#ovládání-zařízení). |
| Čekat na lepší počasí nejvýš | 3 h | 0–6 | Jak dlouho smí potřebné větrání počkat, když hodinová předpověď entity počasí slibuje sušší vzduch, při topení teplejší vzduch, v horku chladnější vzduch nebo konec deště. Naléhavé větrání nikdy nečeká. 0 čekání vypne. Viz [Čekání na lepší počasí](how-it-works.md#čekání-na-lepší-počasí). |

## Místnost

| Nastavení | Povinné | Význam |
|---|---|---|
| Název | ano | Zobrazí se u zařízení a v notifikacích. Když název místnost neidentifikuje (víc místností se stejným názvem, nebo stejný název jako integrace), použije se v notifikacích název oblasti. |
| Čidlo teploty | ano | |
| Čidlo vlhkosti | ano | Relativní vlhkost. |
| Čidlo CO₂ | ne | Nahradí odhad vydýchaného vzduchu podle času. |
| Okna a dveře | ne | Jen venkovní okna a dveře: kontakty (`binary_sensor`, otevřeno = `on`) nebo okna na motor (`cover`, otevřené ve všech stavech kromě `closed`, tedy i při otevírání a zavírání). Jsou potřeba pro učení, pro notifikace při otevřeném okně a při dešti a pro přesné statistiky. |
| Termostaty | ne | Jedna nebo víc entit `climate`, třeba radiátor a klimatizace. Místnost je vytápěná, když je kterýkoli z nich v režimu `heat`, `auto` nebo `heat_cool` (a je topná sezóna); když jsou všechny v jiném režimu, třeba `off` nebo `cool`, není. Nedostupné termostaty se vynechají. |
| Oblast | ne | Přiřadí zařízení místnosti do oblasti. |
| Osoby pro tuto místnost | ne | Místnost se bere jako obydlená, jen když je doma některá z nich, a její notifikace jdou jen na jejich telefony. Prázdné = globální osoby. |
| Větrá se přes místnosti | ne | Jen pro místnosti bez vlastních oken. Viz [Místnosti bez oken](how-it-works.md#místnosti-bez-oken). |
| Noční klid → Vlastní noční klid, od / do | ne | Jiný noční klid pro tuto místnost, třeba dětský pokoj, kde se chodí spát dřív. Vypnuto = noční klid celého domu. Stejný začátek i konec = místnost noční klid nemá. Viz [Noční klid](how-it-works.md#noční-klid). |
| Ovládání zařízení → Ventilátor nebo spínač | ne | `fan`, `switch` nebo `input_boolean`, který se zapne na doporučenou dobu větrání, když místnost potřebuje vyvětrat, místo výzvy. Viz [Ovládání zařízení](how-it-works.md#ovládání-zařízení). |
| Ovládání zařízení → Otevírat okna na motor | ne | Otevře okna na motor (`cover`) mezi *Okny a dveřmi* na doporučenou dobu a pak je zavře; jen když je doma někdo z osob místnosti, mimo noční klid, když neprší a silně nefouká. Mezi okny musí být `cover`. |
| Ovládání zařízení → Odvlhčovač | ne | `humidifier`, `switch` nebo `input_boolean`, který se zapne na *Vysoké vlhkosti*, když by větrání nepomohlo, a vypne na *Cílové vlhkosti*. |
| Ovládání zařízení → Ventilátor a odvlhčovač i když nikdo není doma | ne (vypnuto) | Vypnuto = jen když je doma někdo z osob místnosti. Zapni třeba pro garáž nebo sklep. |
| Ovládání zařízení → Ventilátor a odvlhčovač i v nočním klidu | ne (vypnuto) | Vypnuto = počkají na konec nočního klidu místnosti. Okna na motor se v nočním klidu neotevírají nikdy. |

## Víc domácností

Pro dům se dvěma domácnostmi (třeba každá v jiném patře) jsou dvě možnosti:

- **Jedna instance** s *Osobami pro tuto místnost* u každé místnosti. Každá domácnost dostává jen své místnosti. Prahy jsou společné, noční klid jde nastavit u každé místnosti.
- **Dvě instance** integrace, pro každou domácnost jedna, každá s vlastními osobami a prahy.
