# Lüftungsberater für Home Assistant

![Fresh Air Advisor](https://raw.githubusercontent.com/michalpospiech/ha-fresh-air-advisor/master/docs/images/hero.png)

🇬🇧 [English](README.md) · 🇨🇿 [Čeština](README.cs.md) · 🇸🇰 [Slovenčina](README.sk.md) · 🇵🇱 [Polski](README.pl.md) · 🇩🇪 **Deutsch** · 🇭🇺 [Magyar](README.hu.md) · 🇮🇹 [Italiano](README.it.md)

📖 **[Dokumentation](docs/en/README.md)** (English) · [česky](docs/cs/README.md)

Sagt dir, **wann** du **welchen Raum** **wie lange** lüften solltest – ohne dass die Wohnung beim Heizen auskühlt.
Es genügen die Temperatur- und Feuchtesensoren, die du schon hast. CO₂-Sensoren und Fensterkontakte verbessern die Ergebnisse, sind aber nicht nötig.

- 💧 **Physik statt Raten.** Vergleicht die *absolute* Feuchte drinnen und draußen und empfiehlt deshalb nie zu lüften, wenn es draußen feuchter ist.
- 🍄 **Schimmelrisiko.** Schätzt die relative Feuchte an der kältesten Wandstelle (Temperaturfaktor fRsi nach EN ISO 13788).
- 🫁 **Verbrauchte Luft.** Mit CO₂-Sensor richtet er sich danach. Sonst zählt er, wie lange seit dem letzten Lüften jemand zu Hause war.
- 🔥 **Heizungsfreundlich.** Stoßlüften wird so begrenzt, dass die Raumluft höchstens um den eingestellten Wert abkühlt (Standard 2 °C). Ist die Luft im Winter trocken, wird nur kurz für den Luftaustausch gelüftet.
- 🌦️ **Wartet auf besseres Wetter.** Mit einer stündlichen Vorhersage kann nicht dringendes Lüften ein paar Stunden warten (Standard 3 h), wenn es draußen deutlich trockener, beim Heizen wärmer, bei Hitze kühler wird oder es gerade regnet (laut Wetter-Entität oder eigenem Regensensor).
- 🚪 **Bevor du gehst.** Aus dem Anwesenheitsverlauf lernt er, wann ihr üblicherweise geht und zurückkommt, und erinnert eine Stunde vorher daran, Räume zu lüften, die es bräuchten, solange niemand zu Hause ist.
- 🏠 **Anwesenheit.** Du wählst die Personen, auf die es ankommt. Erinnerungen gehen nur an die Telefone der Anwesenden, und verbrauchte Luft zählt nur, solange jemand zu Hause ist. Ein Raum kann eigene Personen haben, z. B. ein Stockwerk oder Haushalt. Du kannst auch wählen, wer überhaupt Benachrichtigungen bekommt, z. B. nur die Eltern, während die Tablets der Kinder weiter für die Anwesenheit zählen.
- 🎓 **Lernt dazu.** Aus jeder Fensteröffnung lernt er, wie schnell der Raum die Luft austauscht und abkühlt. Er verfolgt auch, wie schnell die Feuchte steigt, und berechnet danach Lüftungsdauer und nächstes Lüften.
- 🪟 **Bei offenem Fenster.** Hinweis *Genug gelüftet*, wenn das Fenster die empfohlene Zeit erreicht, und Erinnerung *Fenster schließen*, wenn es im Winter deutlich länger offen bleibt. Ist niemand zu Hause, bekommen sie alle Personen des Raums. Beginnt es zu regnen, sagt er, wo ein Fenster offen ist. Motorisierte Fenster (`cover`) dienen ebenfalls als Fenstersensor.
- 🌀 **Steuert Geräte, wenn du willst.** Pro Raum: ein Lüfter oder Schalter läuft die empfohlene Zeit statt einer Erinnerung, Motorfenster öffnen und schließen sich wieder (nur wenn jemand zu Hause ist, außerhalb der Ruhezeit, ohne Regen und starken Wind), und ein Luftentfeuchter läuft, wenn es feucht ist und Lüften nicht hilft. Ein Schalter schaltet alles ab.
- 📊 **Statistik.** Lüftungsdauer und Anzahl der Lüftungen heute für jeden Raum, mit Langzeitverlauf in HA.
- 🤖 **Optional KI.** Wähle eine beliebige [AI-Task](https://www.home-assistant.io/integrations/ai_task/)-Entität (OpenAI, Google, Ollama…), und sie schreibt den Benachrichtigungstext. Entscheidung und Zahlen kommen immer vom eingebauten Modell.
- 📱 **Benachrichtigungen nach Wahl** (Zeit zu lüften / genug gelüftet / Fenster schließen / es regnet), mit den Schaltflächen *Erledigt* und *1 h später*, Ruhezeit, Erinnerungsabstand und Schalter.

Wenn dir Fresh Air Advisor hilft, kannst du seine weitere Entwicklung unterstützen:

<a href="https://www.buymeacoffee.com/poskol"><img src="https://img.buymeacoffee.com/button-api/?text=Buy%20me%20a%20beer&emoji=%F0%9F%8D%BA&slug=poskol&button_colour=FFDD00&font_colour=000000&font_family=Cookie&outline_colour=000000&coffee_colour=ffffff" alt="Buy me a beer" height="60"></a>

## Screenshots

| Raumgerät | Benachrichtigungen | Raum einrichten |
|---|---|---|
| <img src="https://raw.githubusercontent.com/michalpospiech/ha-fresh-air-advisor/master/docs/images/room.png" alt="Raumgerät" width="420"> | <img src="https://raw.githubusercontent.com/michalpospiech/ha-fresh-air-advisor/master/docs/images/options.png" alt="Benachrichtigungen" width="260"> | <img src="https://raw.githubusercontent.com/michalpospiech/ha-fresh-air-advisor/master/docs/images/add-room.png" alt="Raum einrichten" width="260"> |

## Installation

**Home Assistant 2026.11+ (Marketplace):** *Einstellungen → Marketplace*, nach **Fresh Air Advisor** suchen, installieren und die Einrichtung durchgehen.

Oder mit einem Klick (mit eingerichtetem [My Home Assistant](https://my.home-assistant.io/)):

[![Öffne deine Home-Assistant-Instanz und dieses Repository im Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=michalpospiech&repository=ha-fresh-air-advisor&category=integration)

**Ältere Versionen mit HACS:** HACS → nach **Fresh Air Advisor** suchen → herunterladen, HA neu starten, dann *Einstellungen → Geräte & Dienste → Integration hinzufügen → Fresh Air Advisor*.

Danach auf der Integrationskarte mit **Raum hinzufügen** alle Räume hinzufügen. Benötigt Home Assistant 2025.9 oder neuer.

## Einrichtung

**Stockwerke / Haushalte:** Trage bei den Räumen **Personen für diesen Raum** ein (z. B. Obergeschoss = eine Familie, Erdgeschoss = eine andere). Der Raum gilt dann nur als bewohnt, wenn eine von ihnen zu Hause ist, und Erinnerungen, die Schaltflächen *Erledigt*/*1 h später* sowie Schließ-Erinnerungen gehen nur an ihre Telefone. Zusätzliche Notify-Dienste erhalten alle Räume. Ein Raum kann auch eine **eigene Ruhezeit** haben, z. B. ein Kinderzimmer, in dem früher geschlafen wird. Für unterschiedliche Schwellen pro Haushalt die Integration zweimal hinzufügen.

**Heizperiode:** entweder eine eigene Entität (`input_boolean`, Schalter oder `climate`, dessen Modus nicht `off` ist) oder die Außentemperatur unter einer Schwelle (Standard 14 °C). Verwende nicht die Kessel-Entität, die tagsüber an- und ausgeht. Ein Raum mit Thermostat auf `off` gilt als nicht beheizt.

**Fenstersensoren:** nur Sensoren von Fenstern und Außentüren verwenden, keine Innentüren. Öffnungen kürzer als das eingestellte Minimum (Standard 1 min) zählen nicht als Lüften.

**Räume ohne Fenster** (z. B. ein innenliegender Flur): Trage bei **Gelüftet über Räume** die Nachbarräume ein, aus denen er seine Luft bekommt. Der Raum bekommt dann keine eigenen Erinnerungen; braucht er frische Luft, wird der Nachbarraum mit dem Hinweis empfohlen, die Tür offen zu lassen, und jedes Lüften der Nachbarn (Fenstersensor oder *Erledigt*) zählt auch für ihn.

## Übersetzungen

Korrekturen und neue Sprachen sind willkommen, die Anleitung steht im [englischen README](README.md#translations).

## Updates

Neue Versionen erscheinen als GitHub Releases; der Marketplace (oder HACS) findet sie und HA bietet sie unter *Einstellungen → Updates* an. Testversionen (`b`/`rc`) gibt es nur mit eingeschaltetem *Pre-release*-Schalter. Änderungen stehen im [CHANGELOG.md](CHANGELOG.md).

Die ausführliche Dokumentation gibt es [auf Englisch](docs/en/README.md).
