# Notifikace

🇬🇧 [English](../en/notifications.md) · 🇨🇿 **Čeština** · [Obsah](README.md)

Notifikace jsou tří druhů. Každý jde vypnout v *Které notifikace posílat*, entity a události se aktualizují i tak.

| Druh | Kdy | Příklad |
|---|---|---|
| **Čas vyvětrat** | Místnost je doporučená k vyvětrání | *Ložnice: 8 min dokořán (vysoká vlhkost). Venku −2 °C. Teplota by měla klesnout jen asi o 1.4 °C.* |
| **Vyvětráno** | Otevřené okno dosáhne doporučené doby | *Ložnice: okno je otevřené 8 min, to stačí. Můžeš zavřít.* |
| **Okno je otevřené moc dlouho** | Okno zůstane otevřené výrazně déle, než bylo doporučeno, a venku je zima | *Ložnice: okno je otevřené 14 min (stačilo 8 min). Venku −2 °C.* |

## Čas vyvětrat

Místnost se do notifikace zařadí, když platí všechno z toho:

- je doporučená (viz [Jak rozhoduje](how-it-works.md#3-potřeba-větrání-a-doporučení)),
- aspoň jedna z osob místnosti je doma,
- není odložená,
- poslední připomínka místnosti je starší než *Minimální rozestup připomínek* (120 min),
- není noční klid.

Místnosti bez oken se samy nikdy nejmenují. Jejich potřeba přejde na souseda, jehož řádek končí *+ nech otevřené dveře: Chodba*.

Všechny místnosti na řadě se pošlou společně, jeden řádek na místnost. Každý příjemce dostane **jen místnosti, které se ho týkají**: telefon osoby dostane místnosti, kde je tato osoba mezi osobami místnosti, další notify služby dostanou všechny místnosti.

## Vyvětráno

Pošle se jednou za otevření, když je okno otevřené po doporučenou dobu. Jde na telefony osob místnosti, které jsou doma, a do dalších notify služeb. Když není žádný příjemce, nepošle se (ani jako trvalé oznámení) a tento případ pokryje notifikace *Okno je otevřené moc dlouho*.

## Okno je otevřené moc dlouho

Jen když je uvnitř aspoň o 5 °C tepleji než venku (otevřené okno v létě nevadí). Pošle se jednou za otevření, když je okno otevřené po doporučenou dobu plus rezervu:

- se zapnutým *Vyvětráno*: polovina doporučené doby, aspoň 5 minut,
- s vypnutým *Vyvětráno*: 2 minuty.

Jde na osoby místnosti, které jsou doma, a do dalších notify služeb. **Když není doma nikdo z osob místnosti, jde všem**: otevřené okno v zimě se nesmí zapomenout. Bez jakéhokoli příjemce z ní bude trvalé oznámení.

Notifikace k otevřenému oknu chodí i během nočního klidu.

## Příjemci

- **Telefony osob, které jsou doma.** U každé osoby se integrace podívá na `device_trackers` entity `person`. U každého trackeru aplikace Companion (`mobile_app`) najde zařízení a jeho notify službu `notify.mobile_app_<zařízení>`.
- **Další notify služby**, např. `notify.family` nebo Telegram. Dostanou všechny místnosti.
- **Žádný příjemce** (nikdo doma nemá telefon s aplikací Companion, žádné další služby): trvalé oznámení v Home Assistantu.

## Tlačítka

Se zapnutými *Tlačítky v notifikaci* mají notifikace *Čas vyvětrat* v aplikaci Companion dvě tlačítka. Působí jen na místnosti, o kterých se tento příjemce dozvěděl:

- **Vyvětráno**: místnosti se označí jako vyvětrané (viz [Co se počítá jako větrání](how-it-works.md#co-se-počítá-jako-větrání)).
- **Odložit 1 h**: místnosti hodinu nedostanou připomínku.

## Jazyk

Jazyk notifikací je jazyk Home Assistantu, nebo ten vybraný v *Jazyku notifikací*: čeština, slovenština, polština, němčina, maďarština, italština nebo angličtina. Pro ostatní jazyky se použije angličtina.

## Texty od AI

S nastavenou entitou AI Task přepíše text notifikace *Čas vyvětrat* model AI: nejvýš dvě věty a 220 znaků, v jazyce notifikací, jen s čísly z vestavěného modelu. *Doplňující pokyny pro AI* se přidají do zadání. Když AI selže nebo nic nevrátí, pošle se vestavěný text.

## Přepínač notifikací

Přepínač *Notifikace* u zařízení integrace vypne a zapne všechny notifikace, třeba na dovolenou. Entity, události i učení fungují dál.

## Vlastní automatizace

Každý druh vyvolá událost (viz [Entity, služby a události](entities.md#události)), i když je druh vypnutý. S událostmi můžeš třeba ohlásit doporučení na reproduktoru nebo bliknout světlem. Viz složka [`examples/`](../../examples).
