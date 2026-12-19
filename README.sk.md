# Poradca vetrania pre Home Assistant

![Fresh Air Advisor](https://raw.githubusercontent.com/michalpospiech/ha-fresh-air-advisor/master/docs/images/hero.png)

🇬🇧 [English](README.md) · 🇨🇿 [Čeština](README.cs.md) · 🇸🇰 **Slovenčina** · 🇵🇱 [Polski](README.pl.md) · 🇩🇪 [Deutsch](README.de.md) · 🇭🇺 [Magyar](README.hu.md) · 🇮🇹 [Italiano](README.it.md)

📖 **[Dokumentácia](docs/en/README.md)** (English) · [česky](docs/cs/README.md)

Povie ti, **kedy** a **ktorú miestnosť** vyvetrať a **na ako dlho**, aby ti počas kúrenia nevychladol byt.
Stačia senzory teploty a vlhkosti, ktoré už máš. Senzory CO₂ a okenné kontakty výsledky zlepšia, ale nie sú nutné.

- 💧 **Fyzika, nie odhad.** Porovnáva *absolútnu* vlhkosť vnútri a vonku, takže nikdy neodporučí vetrať, keď je vonku vlhkejšie.
- 🍄 **Riziko plesní.** Odhaduje relatívnu vlhkosť pri najstudenejšom mieste steny (teplotný faktor fRsi podľa EN ISO 13788).
- 🫁 **Vydýchaný vzduch.** Keď máš senzor CO₂, riadi sa ním. Inak počíta, ako dlho bol od posledného vetrania niekto doma.
- 🔥 **Ohľaduplné ku kúreniu.** Nárazové vetranie skráti tak, aby vzduch v miestnosti vychladol najviac o nastavenú hodnotu (predvolene 2 °C). Keď je v zime vzduch suchý, vetrá len krátko kvôli výmene vzduchu.
- 🌦️ **Počká na lepšie počasie.** S hodinovou predpoveďou môže nenaliehavé vetranie pár hodín počkať (predvolene 3 h), keď bude vonku výrazne suchšie, pri kúrení teplejšie, v horúčave chladnejšie, alebo keď teraz prší (podľa entity počasia alebo vlastného senzora dažďa).
- 🚪 **Kým odídeš.** Z histórie prítomnosti sa naučí, kedy obvykle odchádzate a vraciate sa, a hodinu pred odchodom pripomenie vyvetrať miestnosti, ktoré by to potrebovali, kým nikto nebude doma.
- 🏠 **Prítomnosť.** Vyberieš osoby, na ktorých záleží. Výzvy chodia len na telefóny tých, čo sú doma, a vydýchaný vzduch sa počíta len keď je niekto doma. Miestnosť môže mať vlastné osoby, napr. jedno poschodie alebo domácnosť. Môžeš tiež vybrať, kto notifikácie vôbec dostáva, napr. len rodičia, zatiaľ čo tablety detí sa ďalej počítajú do prítomnosti.
- 🎓 **Učí sa.** Z každého otvorenia okna sa naučí, ako rýchlo sa v danej miestnosti vymení vzduch a ako rýchlo chladne. Sleduje aj to, ako rýchlo pribúda vlhkosť. Podľa toho počíta dobu vetrania a predpoveď ďalšieho vetrania.
- 🪟 **Pri otvorenom okne.** Upozornenie *Vyvetrané*, keď okno dosiahne odporúčanú dobu, a pripomienka *Zatvor okno*, keď zostane v zime otvorené oveľa dlhšie. Keď nie je nikto doma, dostanú ju všetci z miestnosti. Keď začne pršať, pripomenie, kde je otvorené. Ako okenný senzor poslúži aj okno na motor (`cover`).
- 🌀 **Ovláda zariadenia, keď chceš.** Pri miestnosti: ventilátor alebo spínač pobeží odporúčaný čas namiesto výzvy, okná na motor sa otvoria a znova zatvoria (len keď je niekto doma, mimo nočného kľudu, keď neprší a silno nefúka) a odvlhčovač sa zapne, keď je vlhko a vetranie nepomôže. Jedným prepínačom sa všetko vypne.
- 📊 **Štatistiky.** Doba a počet vetraní dnes pre každú miestnosť, s dlhodobou históriou v HA.
- 🤖 **Voliteľne AI.** Vyberieš ľubovoľnú entitu [AI Task](https://www.home-assistant.io/integrations/ai_task/) (OpenAI, Google, Ollama…) a tá napíše text notifikácie. Rozhodnutie a čísla vždy počíta vstavaný model.
- 📱 **Notifikácie podľa tvojho výberu** (čas vyvetrať / vyvetrané / zatvor okno / prší), s tlačidlami *Vyvetrané* a *Odložiť 1 h*, nočným kľudom, odstupom pripomienok a vypínačom.

Ak ti Fresh Air Advisor pomáha, môžeš podporiť jeho ďalší vývoj:

<a href="https://www.buymeacoffee.com/poskol"><img src="https://img.buymeacoffee.com/button-api/?text=Buy%20me%20a%20beer&emoji=%F0%9F%8D%BA&slug=poskol&button_colour=FFDD00&font_colour=000000&font_family=Cookie&outline_colour=000000&coffee_colour=ffffff" alt="Buy me a beer" height="60"></a>

## Ukážky

| Zariadenie miestnosti | Nastavenie notifikácií | Nastavenie miestnosti |
|---|---|---|
| <img src="https://raw.githubusercontent.com/michalpospiech/ha-fresh-air-advisor/master/docs/images/room.png" alt="Zariadenie miestnosti" width="420"> | <img src="https://raw.githubusercontent.com/michalpospiech/ha-fresh-air-advisor/master/docs/images/options.png" alt="Nastavenie notifikácií" width="260"> | <img src="https://raw.githubusercontent.com/michalpospiech/ha-fresh-air-advisor/master/docs/images/add-room.png" alt="Nastavenie miestnosti" width="260"> |

## Inštalácia

**Home Assistant 2026.11+ (Marketplace):** *Nastavenia → Marketplace*, vyhľadaj **Fresh Air Advisor**, nainštaluj ho a prejdi nastavenie.

Alebo jedným kliknutím (s nastaveným [My Home Assistant](https://my.home-assistant.io/)):

[![Otvor svoj Home Assistant a tento repozitár v Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=michalpospiech&repository=ha-fresh-air-advisor&category=integration)

**Staršie verzie s HACS:** HACS → vyhľadaj **Fresh Air Advisor** → stiahni, reštartuj HA a potom *Nastavenia → Zariadenia a služby → Pridať integráciu → Fresh Air Advisor*.

Potom na karte integrácie cez **Pridať miestnosť** pridaj všetky miestnosti. Vyžaduje Home Assistant 2025.9 alebo novší.

## Nastavenie

**Poschodia / domácnosti:** pri miestnostiach vyplň **Osoby pre túto miestnosť** (napr. poschodie = jedna rodina, prízemie = druhá). Miestnosť sa potom berie ako obsadená len keď je doma niekto z nich a výzvy, tlačidlá *Vyvetrané*/*Odložiť* aj pripomienky zatvorenia okna chodia len na ich telefóny. Ďalšie notify služby dostávajú všetky miestnosti. Miestnosť môže mať aj **vlastný nočný kľud**, napríklad detská izba, kde sa chodí spať skôr. Ak chceš pre každú domácnosť iné prahy, pridaj integráciu dvakrát.

**Vykurovacia sezóna:** buď vlastná entita (`input_boolean`, spínač alebo `climate`, ktorého režim nie je `off`), alebo vonkajšia teplota pod prahom (predvolene 14 °C). Entitu kotla, ktorá sa počas dňa zapína a vypína, nepoužívaj. Miestnosť s termostatom vypnutým na `off` sa neberie ako vykurovaná.

**Okenné senzory:** dávaj len senzory okien a vonkajších dverí, nie vnútorných dverí. Otvorenie kratšie ako nastavené minimum (predvolene 1 min) sa nepočíta ako vetranie.

**Miestnosti bez okien** (napr. vnútorná chodba): vyplň **Vetrá sa cez miestnosti** susednými miestnosťami, z ktorých dostáva vzduch. Miestnosť potom nedostáva vlastné výzvy; keď potrebuje vyvetrať, odporučí sa susedná miestnosť s poznámkou nechať otvorené dvere a každé vyvetranie susedov (okenný senzor alebo *Vyvetrané*) sa započíta aj jej.

## Preklady

Opravy prekladov aj nové jazyky sú vítané, návod je v [anglickom README](README.md#translations).

## Aktualizácie

Nové verzie vychádzajú ako GitHub Releases; Marketplace (alebo HACS) ich nájde a HA ich ponúkne v *Nastavenia → Aktualizácie*. Testovacie verzie (`b`/`rc`) dostaneš len so zapnutým prepínačom *Pre-release*. Prehľad zmien je v [CHANGELOG.md](CHANGELOG.md).

Podrobná dokumentácia je v [češtine](docs/cs/README.md) a [angličtine](docs/en/README.md).
