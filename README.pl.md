# Doradca wietrzenia dla Home Assistant

![Fresh Air Advisor](https://raw.githubusercontent.com/michalpospiech/ha-fresh-air-advisor/master/docs/images/hero.png)

🇬🇧 [English](README.md) · 🇨🇿 [Čeština](README.cs.md) · 🇸🇰 [Slovenčina](README.sk.md) · 🇵🇱 **Polski** · 🇩🇪 [Deutsch](README.de.md) · 🇭🇺 [Magyar](README.hu.md) · 🇮🇹 [Italiano](README.it.md)

📖 **[Dokumentacja](docs/en/README.md)** (English) · [česky](docs/cs/README.md)

Mówi, **kiedy**, **które pomieszczenie** i **jak długo** wietrzyć, żeby podczas ogrzewania nie wychłodzić mieszkania.
Wystarczą czujniki temperatury i wilgotności, które już masz. Czujniki CO₂ i kontaktrony okien poprawiają wyniki, ale nie są wymagane.

- 💧 **Fizyka, nie zgadywanie.** Porównuje wilgotność *bezwzględną* wewnątrz i na zewnątrz, więc nigdy nie zaleci wietrzenia, gdy na zewnątrz jest wilgotniej.
- 🍄 **Ryzyko pleśni.** Szacuje wilgotność względną przy najzimniejszym miejscu ściany (czynnik temperaturowy fRsi wg EN ISO 13788).
- 🫁 **Zużyte powietrze.** Jeśli masz czujnik CO₂, korzysta z niego. W przeciwnym razie liczy, jak długo od ostatniego wietrzenia ktoś był w domu.
- 🔥 **Przyjazny dla ogrzewania.** Wietrzenie uderzeniowe skraca tak, aby powietrze w pomieszczeniu ochłodziło się najwyżej o ustawioną wartość (domyślnie 2 °C). Gdy zimą powietrze jest suche, wietrzy tylko krótko dla wymiany powietrza.
- 🌦️ **Czeka na lepszą pogodę.** Z prognozą godzinową niepilne wietrzenie może poczekać kilka godzin (domyślnie 3 h), gdy na zewnątrz będzie wyraźnie suszej, podczas ogrzewania cieplej, w upale chłodniej albo gdy właśnie pada (według encji pogody lub własnego czujnika deszczu).
- 🚪 **Zanim wyjdziesz.** Z historii obecności uczy się, kiedy zwykle wychodzicie i wracacie, i godzinę przed wyjściem przypomina o wywietrzeniu pomieszczeń, które by tego potrzebowały, gdy nikogo nie będzie w domu.
- 🏠 **Obecność.** Wybierasz osoby, które się liczą. Przypomnienia trafiają tylko na telefony osób w domu, a zużyte powietrze narasta tylko wtedy, gdy ktoś jest w domu. Pomieszczenie może mieć własne osoby, np. jedno piętro lub gospodarstwo domowe. Możesz też wybrać, kto w ogóle dostaje powiadomienia, np. tylko rodzice, a tablety dzieci nadal liczą się do obecności.
- 🎓 **Uczy się.** Z każdego otwarcia okna uczy się, jak szybko w pomieszczeniu wymienia się powietrze i jak szybko ono stygnie. Śledzi też, jak szybko przybywa wilgoci. Na tej podstawie liczy czas wietrzenia i prognozę kolejnego wietrzenia.
- 🪟 **Przy otwartym oknie.** Powiadomienie *Wywietrzone*, gdy okno osiągnie zalecany czas, i przypomnienie *Zamknij okno*, gdy zimą zostanie otwarte znacznie dłużej. Gdy nikogo nie ma w domu, dostają je wszystkie osoby pomieszczenia. Gdy zacznie padać, przypomni, gdzie jest otwarte okno. Jako czujnik okna posłuży też okno z napędem (`cover`).
- 🌀 **Steruje urządzeniami, jeśli chcesz.** W pomieszczeniu: wentylator lub przełącznik działa przez zalecany czas zamiast przypomnienia, okna z napędem otwierają się i znowu zamykają (tylko gdy ktoś jest w domu, poza ciszą nocną, bez deszczu i silnego wiatru), a osuszacz włącza się, gdy jest wilgotno, a wietrzenie nie pomoże. Jeden przełącznik wyłącza wszystko.
- 📊 **Statystyki.** Czas i liczba wietrzeń dziś dla każdego pomieszczenia, z długoterminową historią w HA.
- 🤖 **Opcjonalnie AI.** Wybierz dowolną encję [AI Task](https://www.home-assistant.io/integrations/ai_task/) (OpenAI, Google, Ollama…), a ona napisze treść powiadomienia. Decyzja i liczby zawsze pochodzą z wbudowanego modelu.
- 📱 **Powiadomienia według Twojego wyboru** (czas wywietrzyć / wywietrzone / zamknij okno / pada deszcz), z przyciskami *Zrobione* i *Odłóż o 1 h*, ciszą nocną, odstępem przypomnień i przełącznikiem.

Jeśli Fresh Air Advisor ci pomaga, możesz wesprzeć jego dalszy rozwój:

<a href="https://www.buymeacoffee.com/poskol"><img src="https://img.buymeacoffee.com/button-api/?text=Buy%20me%20a%20beer&emoji=%F0%9F%8D%BA&slug=poskol&button_colour=FFDD00&font_colour=000000&font_family=Cookie&outline_colour=000000&coffee_colour=ffffff" alt="Buy me a beer" height="60"></a>

## Zrzuty ekranu

| Urządzenie pomieszczenia | Ustawienia powiadomień | Ustawienia pomieszczenia |
|---|---|---|
| <img src="https://raw.githubusercontent.com/michalpospiech/ha-fresh-air-advisor/master/docs/images/room.png" alt="Urządzenie pomieszczenia" width="420"> | <img src="https://raw.githubusercontent.com/michalpospiech/ha-fresh-air-advisor/master/docs/images/options.png" alt="Ustawienia powiadomień" width="260"> | <img src="https://raw.githubusercontent.com/michalpospiech/ha-fresh-air-advisor/master/docs/images/add-room.png" alt="Ustawienia pomieszczenia" width="260"> |

## Instalacja

**Home Assistant 2026.11+ (Marketplace):** *Ustawienia → Marketplace*, wyszukaj **Fresh Air Advisor**, zainstaluj i przejdź konfigurację.

Albo jednym kliknięciem (z ustawionym [My Home Assistant](https://my.home-assistant.io/)):

[![Otwórz swój Home Assistant i to repozytorium w Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=michalpospiech&repository=ha-fresh-air-advisor&category=integration)

**Starsze wersje z HACS:** HACS → wyszukaj **Fresh Air Advisor** → pobierz, zrestartuj HA, a potem *Ustawienia → Urządzenia i usługi → Dodaj integrację → Fresh Air Advisor*.

Następnie na karcie integracji przyciskiem **Dodaj pomieszczenie** dodaj wszystkie pomieszczenia. Wymaga Home Assistant 2025.9 lub nowszego.

## Konfiguracja

**Piętra / gospodarstwa domowe:** w pomieszczeniach wypełnij **Osoby dla tego pomieszczenia** (np. piętro = jedna rodzina, parter = druga). Pomieszczenie jest wtedy zajęte tylko, gdy ktoś z nich jest w domu, a przypomnienia, przyciski *Zrobione*/*Odłóż* i przypomnienia o zamknięciu okna trafiają tylko na ich telefony. Dodatkowe usługi notify dostają wszystkie pomieszczenia. Pomieszczenie może mieć też **własną ciszę nocną**, np. pokój dziecięcy, gdzie wcześniej idzie się spać. Jeśli chcesz dla każdego gospodarstwa inne progi, dodaj integrację dwa razy.

**Sezon grzewczy:** albo własna encja (`input_boolean`, przełącznik lub `climate`, którego tryb nie jest `off`), albo temperatura zewnętrzna poniżej progu (domyślnie 14 °C). Nie używaj encji kotła, która w ciągu dnia się włącza i wyłącza. Pomieszczenie z termostatem ustawionym na `off` nie jest traktowane jako ogrzewane.

**Czujniki okien:** dodawaj tylko czujniki okien i drzwi zewnętrznych, nie drzwi wewnętrznych. Otwarcie krótsze niż ustawione minimum (domyślnie 1 min) nie liczy się jako wietrzenie.

**Pomieszczenia bez okien** (np. wewnętrzny korytarz): ustaw **Wietrzone przez pomieszczenia** na sąsiednie pomieszczenia, z których dostaje powietrze. Pomieszczenie nie dostaje wtedy własnych przypomnień; gdy potrzebuje wietrzenia, zalecane jest sąsiednie pomieszczenie z uwagą, by zostawić otwarte drzwi, a każde wietrzenie sąsiadów (czujnik okna lub *Zrobione*) liczy się także dla niego.

## Tłumaczenia

Poprawki tłumaczeń i nowe języki są mile widziane, instrukcja jest w [angielskim README](README.md#translations).

## Aktualizacje

Nowe wersje ukazują się jako GitHub Releases; Marketplace (lub HACS) je znajduje, a HA oferuje je w *Ustawienia → Aktualizacje*. Wersje testowe (`b`/`rc`) dostaniesz tylko z włączonym przełącznikiem *Pre-release*. Lista zmian jest w [CHANGELOG.md](CHANGELOG.md).

Szczegółowa dokumentacja jest po [angielsku](docs/en/README.md).
