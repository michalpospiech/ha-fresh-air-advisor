# Řešení problémů

🇬🇧 [English](../en/troubleshooting.md) · 🇨🇿 **Čeština** · [Obsah](README.md)

## Nepřišla notifikace

Projdi podmínky z kapitoly [Notifikace](notifications.md#čas-vyvětrat):

1. Je zapnuté *Doporučeno větrat*? Pokud ne, potřeba je pod prahem, je otevřené okno, nebo doporučení odkládá noční klid či čekání na lepší počasí (atributy `deferred_until` a `deferred_text` u *Potřeby větrání*).
2. Je doma někdo z osob místnosti? (atribut `occupied` u *Potřeby větrání*)
3. Není noční klid (výchozí 22:00–07:00, nebo vlastní noční klid místnosti)?
4. Nepřipomínala se místnost před méně než 120 minutami, nebo není odložená (`snoozed_until`)?
5. Připomínky se před odesláním 3 minuty sbírají a *Nejvíc zpráv za hodinu na příjemce* může některou zadržet.
6. Je zapnutý přepínač *Notifikace* a zaškrtnutý *Čas vyvětrat* v *Které notifikace posílat*?
7. Má osoba mezi svými `device_trackers` telefon s aplikací Companion? Bez jakéhokoli příjemce se místo notifikace vytvoří trvalé oznámení v Home Assistantu.

Událost `fresh_air_advisor_recommendation` (Nástroje pro vývojáře → Události) ukáže, jestli se integrace rozhodla připomenout. Pokud se vyvolá, je problém v doručení.

## *Naposledy vyvětráno* zůstává prázdné

*Naposledy vyvětráno* zapíše větrání, které trvalo aspoň 40 % doporučené doby. Kratší otevření počítadlo vydýchaného vzduchu sníží jen částečně. Otevření kratší než *Nejkratší otevření, které se počítá jako větrání* (1 min) se nepočítá vůbec. Místnosti bez okenních čidel potřebují *Vyvětráno* (tlačítko), *Vyvětráno* v notifikaci, nebo rozpoznání větrání.

## Naučené hodnoty se nemění

Podívej se na senzor **Stav učení** místnosti. Atributy `last_airing_humidity` a `last_airing_temperature` říkají, proč se poslední větrání nepoužilo:

| Hodnota | Co s tím |
|---|---|
| `too_short` (moc krátké) | Větrej aspoň 3 minuty. |
| `too_long` (moc dlouhé) | Větrání delší než 60 minut se nepoužívá. |
| `small_difference` (malý rozdíl) | Uvnitř a venku je to moc podobné (vlhkost se liší o méně než 1 g/m³, nebo je venku chladněji o méně než 5 °C). V létě a za mírného počasí normální, učení pokračuje, až bude rozdíl větší. |
| `unclear` (nejasná změna) | Čidlo neukázalo jasnou změnu. Může být moc daleko od okna, za nábytkem, nebo hlásí moc zřídka. |
| `restarted` (restart) | Okno bylo otevřené už při startu Home Assistantu. |

*Neučí se* znamená, že místnost nemá okenní čidla.

## *Další větrání* je daleko nebo prázdné

Odhad počítá s tím, že bude někdo doma celou dobu. Dokud se nenaučí tempo přibývání vlhkosti, odhaduje se jen vydýchaný vzduch. S čidlem CO₂ a bez naučeného tempa není odhad žádný. Hned po vyvětrání je odhad daleko, protože vlhkost i vydýchaný vzduch začínají od nízkých hodnot. Který případ to je, řekne atribut `reason_text` u *Dalšího větrání*. Viz [Další větrání](how-it-works.md#další-větrání).

## Doporučuje větrat, i když je venku vlhko

Rozhoduje se podle **absolutní** vlhkosti. Studený vzduch s 90 % RV nese mnohem méně vody než teplý vzduch uvnitř, takže větrání místnost vysuší. Když venkovní vzduch opravdu nese víc vody, zobrazí se důvod *venku je vlhčeji, větrání nepomůže* a vlhkost se nezapočítá. Venkovní vzduch musí nést aspoň o *Venku sušeji aspoň o* (0,5 g/m³) méně vody; zvyš tuto hodnotu, když u tebe větrání kvůli malému rozdílu nepomáhá.

## Riziko plísně vypadá vysoké

Riziko plísně je relativní vlhkost u nejchladnějšího místa stěn, odhadnutá podle faktoru fRsi (výchozí 0,7). V dobře zatepleném domě s moderními okny ho zvyš na 0,8 nebo víc. Hodnoty zhruba do 70 % jsou v pořádku, plíseň roste nad zhruba 80 %, pokud to trvá několik dní.

## Doporučená doba je v zimě krátká

Při topení se doba omezí tak, aby místnost vychladla nejvýš o 2 °C, a nejvýš na 10 minut. Za mrazu se vzduch vymění rychle, takže stačí pár minut dokořán. Vyklopená okna nejsou nárazové větrání: ochlazují zeď kolem okna a vzduch skoro nevymění.

## Notifikace ukazuje jen některé místnosti

Telefon ukazuje jen první řádky notifikace, dokud na ni neklepneš nebo ji dlouze nepodržíš. Místnosti jsou seřazené od nejpotřebnější a celé doporučení je v Home Assistantu pod zvonkem (*Kopírovat doporučení do oznámení v Home Assistantu*).

## Notifikace k otevřenému oknu přišly v noci

*Vyvětráno* a *Okno je otevřené moc dlouho* noční klid nezadržuje: okno nechané otevřené přes noc se nemá zapomenout. Když je nechceš, vypni je v *Které notifikace posílat*.

## Větrání čeká na lepší počasí

Atribut `deferred_text` u *Potřeby větrání* říká, do kdy a proč, např. *Počká do 14:00: venku bude sušeji (−1.7 g/m³)*. Naléhavé větrání nikdy nečeká. Chceš-li větrat vždy hned, nastav *Čekat na lepší počasí nejvýš* na 0. Když nečeká nikdy, podívej se na atribut `forecast` senzoru *Venkovní absolutní vlhkost*:

| `forecast` | Význam |
|---|---|
| `ok` | Používá se hodinová předpověď s vlhkostí |
| `no_humidity` | Předpověď nemá vlhkost: počítá se jen s teplejším a chladnějším vzduchem a deštěm |
| `not_supported` | Entita počasí nemá hodinovou předpověď (některé služby mají jen denní) |
| `unavailable` | Entita počasí nebo její předpověď teď není dostupná |
| `off` | Bez entity počasí, nebo je *Čekat na lepší počasí nejvýš* 0 (čidlo deště i tak zdrží větrání, dokud prší) |

Čeká kvůli dešti, i když už neprší? Čidlo deště může být ještě mokré: „mokro“ platí nejvýš 60 minut, pokud déšť nehlásí i počasí. Čidlo, které hlásí déšť chybně: nastav *Použít čidlo deště* na *Jen jako potvrzení*.

## Nepřišlo „Vyvětrej, než odejdeš“

Podívej se na senzor *Obvyklý odchod*. Jeho `status`:

| `status` | Význam |
|---|---|
| `ok` | Zvyklosti se našly; `workday_departure` / `other_departure` ukazují časy |
| `irregular` | Historie se přečetla, ale odchod nebyl ve většině dní v rozmezí ±30 minut (aspoň 3 dny a 60 % dní toho druhu) |
| `no_people` | Nejsou nastavené *Osoby* |
| `no_history` | Recorder neběží nebo se z něj nedalo číst |
| `off` | *Připomenout před obvyklým odchodem* je 0 |

Se zvyklostmi přijde výzva jen tehdy, když by místnost potřebovala vyvětrat dřív, než se vrátíte (viz [Než odejdeš](how-it-works.md#než-odejdeš)), a v *Které notifikace posílat* je zaškrtnuté *Vyvětrej, než odejdeš*. Po nastavení se zvyklosti načtou při příštím startu nebo ve 3:17 v noci.

## Nepřišlo „Prší“

Notifikace potřebuje zdroj deště: entitu počasí nebo čidlo deště (atribut `raining` senzoru *Venkovní absolutní vlhkost*). Přijde jen

- když déšť **začne** a okno už je otevřené (ne pro okno otevřené v dešti, ne po restartu),
- pro místnosti s okenními kontakty nebo okny na motor,
- nejvýš jednou za hodinu,
- se zaškrtnutým *Prší* v *Které notifikace posílat*.

Služba počasí často hlásí déšť pozdě. Čidlo deště venku zareaguje během pár minut (viz [Teď prší](how-it-works.md#teď-prší)).

## Ventilátor nebo okna se nespustila

Podívej se na událost `fresh_air_advisor_device` v *Vývojářské nástroje → Události* a na atribut `device` u *Potřeby větrání*. Pak zkontroluj:

1. Je zapnuté *Automatické ovládání* a je místnost doporučená (*Doporučeno větrat*)?
2. Je doma někdo z osob místnosti a není noční klid místnosti? Ventilátor a odvlhčovač mají na obojí přepínače; okna na motor se nikdy neotevřou, když není nikdo doma, v nočním klidu, v dešti nebo nad limitem větru, ani v místnosti bez nastavených osob.
3. Je zařízení dostupné a vypnuté? Zařízení, které už běží, nechá integrace být.
4. Vypnul nebo zavřel ho někdo ručně (`reason: manual`)? Pak počká, dokud potřeba nepomine, a přijde obvyklá výzva.

## Nahlášení problému

Založ issue na [GitHubu](https://github.com/michalpospiech/ha-fresh-air-advisor/issues) se souborem diagnostiky (*Stáhnout diagnostická data* u integrace) a popisem, co jsi čekal.
