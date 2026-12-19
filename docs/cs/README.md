# Rádce větrání – dokumentace

🇬🇧 [English](../en/README.md) · 🇨🇿 **Čeština**

Fresh Air Advisor (Rádce větrání) je integrace pro Home Assistant, která radí, **kdy** vyvětrat **kterou místnost** a **jak dlouho**. Stačí jí čidla teploty a vlhkosti, která už máš. Čidla CO₂ a okenní kontakty ji zpřesní, ale nejsou nutné.

Tato dokumentace podrobně popisuje, jak integrace funguje a jak ji nastavit. Krátký přehled je v [README projektu](../../README.cs.md).

## Obsah

| Kapitola | Co v ní najdeš |
|---|---|
| [Začínáme](getting-started.md) | Instalace, první nastavení, přidání místností, co čekat první dny |
| [Nastavení](configuration.md) | Všechna nastavení s výchozí hodnotou, rozsahem a významem |
| [Jak rozhoduje](how-it-works.md) | Fyzikální model: absolutní vlhkost, riziko plísně, vydýchaný vzduch, potřeba větrání, doba větrání, noční klid, ovládání zařízení (ventilátor, okna na motor, odvlhčovač), místnosti bez oken, odhad dalšího větrání |
| [Učení](learning.md) | Co se integrace učí z okenních čidel, kdy se větrání použije, stav učení |
| [Notifikace](notifications.md) | Druhy notifikací, kdo je dostane a kdy, tlačítka, texty od AI |
| [Entity, služby a události](entities.md) | Všechny entity a atributy, služby, události, diagnostika |
| [Řešení problémů](troubleshooting.md) | Časté otázky: nepřišla notifikace, nic se nenaučilo, divný odhad |
| [Zdroje a předpoklady](sources.md) | Odkud se berou vzorce a výchozí hodnoty: normy, doporučení, pravidla a vlastní volby integrace |

## V jednom odstavci

Každou minutu integrace přečte vnitřní a venkovní teplotu a vlhkost každé místnosti. Převede je na **absolutní vlhkost** (gramy vody v m³), protože jen ta řekne, jestli větrání místnost vysuší: studený vzduch venku má často vysokou relativní vlhkost, ale nese mnohem méně vody než teplý vzduch uvnitř. Z toho spočítá čtyři dílčí skóre (vlhkost, riziko plísně, vydýchaný vzduch nebo CO₂, chlazení); nejvyšší z nich je **potřeba větrání** místnosti (0–100 %). Když potřeba dosáhne prahu (výchozí 70 %), doporučí vyvětrat a spočítá, jak dlouho mají být okna **otevřená dokořán**. Když se topí, drží větrání tak krátké, aby místnost vychladla nejvýš o 2 °C. S okenními čidly se **učí**, jak rychle se každá místnost vyvětrá a vychladne, a podle toho upravuje dobu větrání.
