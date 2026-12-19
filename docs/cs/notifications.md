# Notifikace

🇬🇧 [English](../en/notifications.md) · 🇨🇿 **Čeština** · [Obsah](README.md)

Notifikace jsou pěti druhů. Každý jde vypnout v *Které notifikace posílat*, entity a události se aktualizují i tak.

| Druh | Kdy | Příklad |
|---|---|---|
| **Čas vyvětrat** | Místnost je doporučená k vyvětrání | *Kuchyň: 8 min (vysoká vlhkost)*<br>*Ložnice: 5 min (dlouho nevětráno)*<br>*Když už větráš: Koupelna 4 min*<br>*Okna dokořán, venku −2 °C. Teplota by měla klesnout jen asi o 1.4 °C.* |
| **Vyvětrej, než odejdeš** | Krátce před obvyklým odchodem místnosti, které by bylo potřeba vyvětrat dřív, než se všichni vrátí (viz [Než odejdeš](how-it-works.md#než-odejdeš)) | *Ložnice: 6 min (než odejdeš)* |
| **Vyvětráno** | Otevřené okno dosáhne doporučené doby | *Ložnice: okno je otevřené 8 min, to stačí. Můžeš zavřít.* |
| **Okno je otevřené moc dlouho** | Okno zůstane otevřené výrazně déle, než bylo doporučeno, a venku je zima | *Ložnice: okno je otevřené 14 min (stačilo 8 min). Venku −2 °C.* |
| **Prší** | Začne pršet a okno je otevřené | *Ložnice: okno je otevřené 25 min.* |

## Čas vyvětrat

Místnost se do notifikace zařadí, když platí všechno z toho:

- je doporučená (viz [Jak rozhoduje](how-it-works.md#3-potřeba-větrání-a-doporučení)),
- aspoň jedna z osob místnosti je doma,
- není odložená,
- poslední připomínka místnosti je starší než *Minimální rozestup připomínek* (120 min),
- není noční klid místnosti (její vlastní, nebo celého domu),
- místo výzvy ji nevyvětrá zařízení místnosti (ventilátor nebo okna na motor, viz [Ovládání zařízení](how-it-works.md#ovládání-zařízení)).

Místnosti bez oken se samy nikdy nejmenují. Jejich potřeba přejde na souseda, jehož řádek končí *+ nech otevřené dveře: Chodba*.

### Jedna zpráva místo mnoha

- **Sbírání.** Když přijde na řadu první místnost, integrace počká *Sbírat připomínky po dobu* (3 min) a teprve pak pošle zprávu. Místnosti, které mezitím přijdou na řadu, přijdou ve stejné zprávě. Místnost, která se mezitím vyvětrala, z ní vypadne. 0 = poslat hned.
- **Když už větráš.** Místnosti, jejichž potřeba je méně než 15 bodů pod prahem (55–69 % s výchozím prahem 70 %), jsou obydlené, zavřené, nejsou odložené a nepřipomínaly se během *Minimálního rozestupu připomínek*, se přidají na jeden řádek *Když už větráš: Koupelna 4 min*. Nedostanou pak vlastní zprávu o chvíli později.
- **Celý seznam.** Každý příjemce dostane **jen místnosti, které se ho týkají**: telefon osoby dostane místnosti, kde je tato osoba mezi osobami místnosti, další notify služby dostanou všechny místnosti. Nová zpráva příjemci obsahuje i místnosti připomenuté dřív, které pořád potřebují vyvětrat, takže vždy ukazuje celý aktuální seznam.
- **Nahrazení místo hromadění.** Notifikace aplikace Companion mají štítek (tag), takže nová připomínka na telefonu nahradí tu předchozí. *Vyvětráno*, *Okno je otevřené moc dlouho* a *Prší* mají společný druhý štítek.
- **Nejpotřebnější první.** Místnosti jsou seřazené podle potřeby od nejvyšší, takže nejdůležitější místnost zůstane vidět, i když telefon zprávu zkrátí. Klepnutí nebo dlouhý stisk notifikace ukáže celý text.
- **Volitelný hodinový limit.** *Nejvíc zpráv za hodinu na příjemce* omezí všechny zprávy jednomu příjemci během libovolných 60 minut (0 = bez omezení). *Okno je otevřené moc dlouho* a *Prší* se nikdy nezadrží. Místnost, jejíž připomínka se zadržela, zůstává na řadě a přijde s další zprávou.

### Kopie v Home Assistantu

Se zapnutým *Kopírovat doporučení do oznámení v Home Assistantu* (výchozí) se celé doporučení ukáže i pod zvonkem v Home Assistantu. Je tam vždy nejvýš jedno, další připomínka ho nahradí a zmizí, jakmile už žádná místnost není doporučená.

### Otevření po klepnutí

*Po klepnutí otevřít* je cesta v Home Assistantu, např. `/dashboard-vetrani`. Klepnutí na notifikaci v telefonu, jakéhokoli druhu, ji otevře (`url` na iOS, `clickAction` na Androidu). Prázdné = výchozí chování aplikace.

## Vyvětráno

Pošle se jednou za otevření, když je okno otevřené po doporučenou dobu. Místnosti, které ji dosáhnou při stejném vyhodnocení, přijdou v jedné zprávě, řádek na místnost. Jde na telefony osob místnosti, které jsou doma, a do dalších notify služeb. Když není žádný příjemce, nepošle se (ani jako trvalé oznámení) a tento případ pokryje notifikace *Okno je otevřené moc dlouho*.

## Okno je otevřené moc dlouho

Jen když je uvnitř aspoň o 5 °C tepleji než venku (otevřené okno v létě nevadí). Pošle se jednou za otevření, když je okno otevřené po doporučenou dobu plus rezervu:

- se zapnutým *Vyvětráno*: polovina doporučené doby, aspoň 5 minut,
- s vypnutým *Vyvětráno*: 2 minuty.

Místnosti, které ji dosáhnou při stejném vyhodnocení, přijdou v jedné zprávě. Jde na osoby místnosti, které jsou doma, a do dalších notify služeb. **Když není doma nikdo z osob místnosti, jde všem**: otevřené okno v zimě se nesmí zapomenout. Bez jakéhokoli příjemce z ní bude trvalé oznámení.

## Prší

Přijde, když **začne pršet** a někde je otevřené okno, s jedním řádkem za každou místnost s otevřeným oknem. Jestli prší, se pozná z entity počasí a čidla deště (viz [Teď prší](how-it-works.md#teď-prší)); bez nich tahle notifikace nepřijde nikdy.

- Jen okna otevřená ve chvíli, kdy začne pršet. Okno otevřené v dešti někdo otevřel schválně.
- Nejvýš jednou za hodinu. Entita počasí, která přepíná mezi *rainy* a *cloudy*, ji neposílá pořád dokola.
- Ne po restartu Home Assistantu během deště.
- Příjemci jako u *Okno je otevřené moc dlouho*: lidé místnosti, kteří jsou doma, a další notify služby; **když z lidí místnosti nikdo není doma, dostanou ji všichni**. Bez jediného příjemce se z ní stane trvalá notifikace.

Místnosti bez okenních čidel v ní být nemůžou. Okna na motor (`cover`) může zavřít automatizace na událost `fresh_air_advisor_rain` (viz [Události](entities.md#události)).

Notifikace k otevřenému oknu chodí i během nočního klidu.

## Příjemci

- **Telefony osob, které jsou doma.** U každé osoby se integrace podívá na `device_trackers` entity `person`. U každého trackeru aplikace Companion (`mobile_app`) najde zařízení a jeho notify službu `notify.mobile_app_<zařízení>`.
- **Jen vybrané osoby.** S nastaveným *Posílat jen těmto osobám* chodí notifikace jen na telefony těchto osob. Ostatní se dál počítají do přítomnosti. Když jsou doma jen ostatní (třeba děti), *Čas vyvětrat* jde na další notify služby, nebo se z něj stane oznámení v Home Assistantu; *Okno je otevřené moc dlouho* a *Prší* dostanou vybrané osoby, i když nejsou doma.
- **Další notify služby**, např. `notify.family` nebo Telegram. Dostanou všechny místnosti.
- **Žádný příjemce** (nikdo doma nemá telefon s aplikací Companion, žádné další služby): oznámení v Home Assistantu (zvonek).

## Tlačítka

Se zapnutými *Tlačítky v notifikaci* mají notifikace *Čas vyvětrat* v aplikaci Companion dvě tlačítka. Působí jen na místnosti, o kterých se tento příjemce dozvěděl:

- **Vyvětráno**: místnosti se označí jako vyvětrané (viz [Co se počítá jako větrání](how-it-works.md#co-se-počítá-jako-větrání)).
- **Odložit 1 h**: místnosti hodinu nedostanou připomínku.

## Jazyk

Jazyk notifikací je jazyk Home Assistantu, nebo ten vybraný v *Jazyku notifikací*: čeština, slovenština, polština, němčina, maďarština, italština nebo angličtina. Pro ostatní jazyky se použije angličtina.

Teploty v textech se řídí systémem jednotek Home Assistantu: °C, nebo °F s americkými jednotkami (pokles o 2 °C se napíše jako 3,6 °F). AI je dostane ve stejné jednotce.

## Texty od AI

S nastavenou entitou AI Task přepíše text notifikace *Čas vyvětrat* model AI: nejvýš dvě věty a 220 znaků, v jazyce notifikací, jen s čísly z vestavěného modelu. *Doplňující pokyny pro AI* se přidají do zadání. Když AI selže nebo nic nevrátí, pošle se vestavěný text.

## Přepínač notifikací

Přepínač *Notifikace* u zařízení integrace vypne a zapne všechny notifikace, třeba na dovolenou. Entity, události i učení fungují dál.

## Vlastní automatizace

Každý druh vyvolá událost (viz [Entity, služby a události](entities.md#události)), i když je druh vypnutý. S událostmi můžeš třeba ohlásit doporučení na reproduktoru nebo bliknout světlem. Viz složka [`examples/`](../../examples).
