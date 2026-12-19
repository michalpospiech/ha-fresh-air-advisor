# Rádce větrání pro Home Assistant

![Fresh Air Advisor](https://raw.githubusercontent.com/michalpospiech/ha-fresh-air-advisor/master/docs/images/hero.png)

🇬🇧 [English](README.md) · 🇨🇿 **Čeština** · 🇸🇰 [Slovenčina](README.sk.md) · 🇵🇱 [Polski](README.pl.md) · 🇩🇪 [Deutsch](README.de.md) · 🇭🇺 [Magyar](README.hu.md) · 🇮🇹 [Italiano](README.it.md)

📖 **[Podrobná dokumentace](docs/cs/README.md)** · [English documentation](docs/en/README.md)

Řekne ti, **kdy** a **kterou místnost** vyvětrat a **na jak dlouho**, aby ti během topení nevychladl byt.
Stačí čidla teploty a vlhkosti, která už máš. CO₂ čidla a okenní kontakty výsledky zlepší, ale nejsou nutné.

- 💧 **Fyzika, ne odhad.** Porovnává *absolutní* vlhkost uvnitř a venku, takže nikdy nedoporučí větrat, když je venku vlhčeji.
- 🍄 **Riziko plísní.** Odhaduje relativní vlhkost u nejstudenějšího místa stěny (teplotní faktor fRsi podle EN ISO 13788).
- 🫁 **Vydýchaný vzduch.** Když máš CO₂ čidlo, řídí se jím. Jinak počítá, jak dlouho byl od posledního větrání někdo doma.
- 🔥 **Ohleduplné k topení.** Nárazové větrání zkrátí tak, aby vzduch v místnosti vychladl nejvýš o nastavenou hodnotu (výchozí 2 °C). Když je v zimě vzduch suchý, větrá jen krátce kvůli výměně vzduchu.
- 🌦️ **Počká na lepší počasí.** S hodinovou předpovědí může nenaléhavé větrání pár hodin počkat (výchozí 3 h), když bude venku výrazně sušeji, při topení tepleji, v horku chladněji, nebo když teď prší (podle entity počasí nebo vlastního čidla deště).
- 🚪 **Než odejdeš.** Z historie přítomnosti se naučí, kdy obvykle odcházíte a vracíte se, a hodinu před odchodem připomene vyvětrat místnosti, které by to potřebovaly, zatímco nikdo nebude doma.
- 🏠 **Přítomnost.** Vybereš osoby, na kterých záleží. Výzvy chodí jen na telefony těch, kdo jsou doma, a vydýchaný vzduch se počítá jen když je někdo doma. Místnost může mít vlastní osoby, např. jedno patro nebo domácnost. Můžeš také vybrat, kdo notifikace vůbec dostává, např. jen rodiče, zatímco tablety dětí se dál počítají do přítomnosti.
- 🎓 **Učí se.** Z každého otevření okna se naučí, jak rychle se v dané místnosti vymění vzduch a jak rychle chladne. Sleduje i to, jak rychle přibývá vlhkost. Podle toho počítá dobu větrání a předpověď dalšího větrání.
- 🪟 **Při otevřeném okně.** Upozornění *Vyvětráno*, když okno dosáhne doporučené doby, a připomínka *Zavři okno*, když zůstane v zimě otevřené mnohem déle. Když není nikdo doma, dostanou ji všichni z místnosti. Když začne pršet, připomene, kde je otevřeno. Jako okenní čidlo poslouží i okno na motor (`cover`).
- 🌀 **Ovládá zařízení, když chceš.** U místnosti: ventilátor nebo spínač poběží doporučenou dobu místo výzvy, okna na motor se otevřou a zase zavřou (jen když je někdo doma, mimo noční klid, když neprší a silně nefouká) a odvlhčovač se zapne, když je vlhko a větrání nepomůže. Jedním přepínačem se vše vypne.
- 📊 **Statistiky.** Doba a počet větrání dnes pro každou místnost, s dlouhodobou historií v HA.
- 🤖 **Volitelně AI.** Vybereš libovolnou entitu [AI Task](https://www.home-assistant.io/integrations/ai_task/) (OpenAI, Google, Ollama…) a ta napíše text notifikace. Rozhodnutí a čísla vždy počítá vestavěný model.
- 📱 **Notifikace podle tvého výběru** (čas vyvětrat / vyvětráno / zavři okno / prší), s tlačítky *Vyvětráno* a *Odložit 1 h*, nočním klidem, rozestupem připomínek a vypínačem.

Pokud ti Fresh Air Advisor pomáhá, můžeš podpořit jeho další vývoj:

<a href="https://www.buymeacoffee.com/poskol"><img src="https://img.buymeacoffee.com/button-api/?text=Buy%20me%20a%20beer&emoji=%F0%9F%8D%BA&slug=poskol&button_colour=FFDD00&font_colour=000000&font_family=Cookie&outline_colour=000000&coffee_colour=ffffff" alt="Buy me a beer" height="60"></a>

## Ukázky

| Zařízení místnosti | Nastavení notifikací | Nastavení místnosti |
|---|---|---|
| <img src="https://raw.githubusercontent.com/michalpospiech/ha-fresh-air-advisor/master/docs/images/room.png" alt="Zařízení místnosti" width="420"> | <img src="https://raw.githubusercontent.com/michalpospiech/ha-fresh-air-advisor/master/docs/images/options.png" alt="Nastavení notifikací" width="260"> | <img src="https://raw.githubusercontent.com/michalpospiech/ha-fresh-air-advisor/master/docs/images/add-room.png" alt="Nastavení místnosti" width="260"> |

## Instalace

**Home Assistant 2026.11+ (Marketplace):** *Nastavení → Marketplace*, vyhledej **Fresh Air Advisor**, nainstaluj ho a projdi nastavení.

Nebo jedním klepnutím (s nastaveným [My Home Assistant](https://my.home-assistant.io/)):

[![Otevři svůj Home Assistant a tento repozitář v Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=michalpospiech&repository=ha-fresh-air-advisor&category=integration)

**Starší verze s HACS:** HACS → vyhledej **Fresh Air Advisor** → stáhni, restartuj HA a pak *Nastavení → Zařízení a služby → Přidat integraci → Fresh Air Advisor*.

Potom na kartě integrace přes **Přidat místnost** přidej všechny místnosti. Vyžaduje Home Assistant 2025.9 nebo novější.

## Nastavení

**Patra / domácnosti:** u místností vyplň **Osoby pro tuto místnost** (např. patro = jedna rodina, přízemí = druhá). Místnost se pak bere jako obsazená jen když je doma někdo z nich a výzvy, tlačítka *Vyvětráno*/*Odložit* i připomínky zavření okna chodí jen na jejich telefony. Další notify služby dostávají všechny místnosti. Místnost může mít i **vlastní noční klid**, třeba dětský pokoj, kde se chodí spát dřív. Pokud chceš pro každou domácnost jiné prahy, přidej integraci dvakrát.

**Topná sezóna:** buď vlastní entita (`input_boolean`, spínač nebo `climate`, jehož režim není `off`), nebo venkovní teplota pod prahem (výchozí 14 °C). Entitu kotle, která se během dne zapíná a vypíná, nepoužívej. Místnost s termostatem vypnutým na `off` se nebere jako vytápěná.

**Okenní čidla:** dávej jen čidla oken a venkovních dveří, ne vnitřních dveří. Otevření kratší než nastavené minimum (výchozí 1 min) se nepočítá jako větrání.

**Místnosti bez oken** (např. vnitřní chodba): vyplň **Větrá se přes místnosti** sousedními místnostmi, ze kterých dostává vzduch. Místnost pak nedostává vlastní výzvy; když potřebuje vyvětrat, doporučí se sousední místnost s poznámkou nechat otevřené dveře a každé vyvětrání sousedů (okenní čidlo nebo *Vyvětráno*) se započítá i jí.

## Překlady

Integrace umí anglicky, česky, slovensky, polsky, německy, maďarsky a italsky. Opravy i nové jazyky jsou moc vítané.

**Oprava formulace.** Založ [issue](https://github.com/michalpospiech/ha-fresh-air-advisor/issues) s jazykem, současným textem a návrhem. Nebo soubor uprav přímo na GitHubu tlačítkem ✏️: GitHub za tebe vytvoří fork i pull request.

**Nový jazyk** (`xx` = kód jazyka, který používá Home Assistant, např. `fr`, `nl`, `es`):

1. Zkopíruj `custom_components/fresh_air_advisor/translations/en.json` do `translations/xx.json` a přelož jen hodnoty. Klíče a strukturu nech beze změny. V souboru je nastavení, názvy entit, služby a druhy notifikací.
2. V `custom_components/fresh_air_advisor/messages.py` (texty notifikací):
   - přidej `"xx"` do `LANGUAGES`,
   - ke každé položce `REASONS` přidej řádek `"xx": "…"`,
   - do `TEXTS` přidej blok `"xx": {…}` (zkopíruj blok `"en"`). Zástupné hodnoty ve složených závorkách nech tak, jak jsou (`{room}`, `{minutes}`, `{why}`, `{rooms}`, `{t}`, `{drop}`, `{open}`, `{rec}`). `ai_language` zůstává anglicky, např. `"in French"`.
3. Volitelně krátké `README.xx.md` (zkopíruj `README.de.md`) a odkaz na něj v řádku jazyků nahoře v každém README.
4. Pošli pull request. Testy samy zkontrolují všechny jazyky v `LANGUAGES`.

Tipy: piš krátce, notifikace se čtou na zamčené obrazovce. Tykej, stejně jako ostatní jazyky. Pro běžná slova (oblast, notifikace, osoby) používej výrazy, které v tvém jazyce používá sám Home Assistant.

## Aktualizace

Nové verze vychází jako GitHub Releases; Marketplace (nebo HACS) je najde a HA je nabídne v *Nastavení → Aktualizace*. Testovací verze (`b`/`rc`) dostaneš jen se zapnutým přepínačem *Pre-release*. Přehled změn je v [CHANGELOG.md](CHANGELOG.md).

**Podrobná dokumentace** (jak rozhoduje, učení, notifikace, všechna nastavení, entity, služby, události, řešení problémů a zdroje vzorců) je v [docs/cs](docs/cs/README.md).
