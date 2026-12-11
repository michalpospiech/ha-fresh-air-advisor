# Začínáme

🇬🇧 [English](../en/getting-started.md) · 🇨🇿 **Čeština** · [Obsah](README.md)

## Požadavky

- Home Assistant 2025.9 nebo novější.
- Pro každou místnost, které má integrace radit: čidlo **teploty** a **relativní vlhkosti**.
- Venkovní podmínky: venkovní **čidlo teploty a vlhkosti**, **entita počasí**, nebo obojí. Místní čidlo je přesnější. Entita počasí se použije, kdykoli čidlo chybí nebo není dostupné.

Volitelné, ale rady s nimi budou lepší:

- **Okenní a dveřní kontakty** nebo **okna na motor** (`cover`), jen venkovní okna a dveře. Jsou potřeba pro učení, pro notifikace *vyvětráno*, *zavři okno* a *prší* a pro přesné statistiky větrání.
- **Čidla CO₂.** Nahradí odhad vydýchaného vzduchu podle času.
- **Entity `person`** lidí, kteří tu bydlí. Notifikace pak chodí jen těm, kdo jsou doma, a vydýchaný vzduch se počítá jen, když je někdo doma.
- **Indikátor topné sezóny** (`input_boolean`, vypínač, binární senzor nebo entita `climate`).

## Instalace

**Home Assistant 2026.11 a novější (Marketplace):** *Nastavení → Marketplace → Přidat přes odkaz* → `https://github.com/michalpospiech/ha-fresh-air-advisor`, nainstaluj **Fresh Air Advisor** a projdi nastavení.

Nebo jedním klepnutím (s nastaveným [My Home Assistant](https://my.home-assistant.io/)):

[![Otevři svůj Home Assistant a tento repozitář v Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=michalpospiech&repository=ha-fresh-air-advisor&category=integration)

**Starší verze s HACS:** HACS → ⋮ → *Vlastní repozitáře* → adresa výše, kategorie *Integrace*. Nainstaluj, restartuj Home Assistant a pak *Nastavení → Zařízení a služby → Přidat integraci → Fresh Air Advisor*.

## První nastavení

První formulář se ptá na věci, které platí pro celý dům:

1. **Název** instance (např. *Větrání*).
2. **Venkovní teplota** a **Venkovní vlhkost** (čidla) a/nebo **Počasí** (entita počasí). Aspoň jeden zdroj je povinný.
3. **Osoby.** Notifikace chodí na telefony těch, kdo jsou doma. Když nevyplníš nikoho, bere se dům jako stále obydlený.
4. **Indikátor topení**, nebo **Topná sezóna pod venkovní teplotou** (výchozí 14 °C).

Všechno ostatní má rozumné výchozí hodnoty a dá se později změnit v možnostech (viz [Nastavení](configuration.md)).

## Přidání místností

Místnosti se přidávají na kartě integrace tlačítkem **Přidat místnost**. Každá místnost je samostatné zařízení s vlastními entitami. U každé nastavíš:

- čidlo teploty a vlhkosti (povinné),
- čidlo CO₂, okenní a dveřní kontakty nebo okna na motor, termostaty, oblast (volitelné),
- **Osoby pro tuto místnost**, když místnost patří jen části domácnosti, třeba jednomu patru dvougeneračního domu,
- **Větrá se přes místnosti**, když místnost nemá vlastní okna, třeba vnitřní chodba (viz [Jak rozhoduje](how-it-works.md#místnosti-bez-oken)).

Místnost se dá kdykoli upravit přes **Upravit místnost** u její položky.

## Co čekat první dny

- Doporučení fungují od první minuty. Používají výchozí hodnoty pro to, jak rychle se místnost vyvětrá (6 min) a vychladne (60 min).
- S okenními čidly se integrace tyto hodnoty učí z každého větrání. Zhruba po pěti použitelných větráních jsou ustálené. Senzor **Stav učení** každé místnosti ukazuje průběh a důvod, proč se nějaké větrání nepoužilo (viz [Učení](learning.md)).
- Tempo přibývání vlhkosti v zavřené místnosti se naučí během několika hodin. Do té doby vychází odhad **Dalšího větrání** jen z času od posledního větrání.
- Během nočního klidu (výchozí 22:00–07:00) se místnost označí k vyvětrání jen při naléhavé potřebě a nechodí žádné výzvy.
