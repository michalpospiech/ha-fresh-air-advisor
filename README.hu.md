# Szellőztetési tanácsadó Home Assistanthoz

![Fresh Air Advisor](https://raw.githubusercontent.com/michalpospiech/ha-fresh-air-advisor/master/docs/images/hero.png)

🇬🇧 [English](README.md) · 🇨🇿 [Čeština](README.cs.md) · 🇸🇰 [Slovenčina](README.sk.md) · 🇵🇱 [Polski](README.pl.md) · 🇩🇪 [Deutsch](README.de.md) · 🇭🇺 **Magyar** · 🇮🇹 [Italiano](README.it.md)

📖 **[Dokumentáció](docs/en/README.md)** (English) · [česky](docs/cs/README.md)

Megmondja, **mikor**, **melyik helyiséget** és **mennyi ideig** szellőztesd, hogy fűtés közben ne hűljön ki a lakás.
Elegendők a meglévő hőmérséklet- és páratartalom-érzékelőid. A CO₂-érzékelők és ablakérzékelők javítják az eredményt, de nem kötelezők.

- 💧 **Fizika, nem találgatás.** Az *abszolút* páratartalmat hasonlítja össze bent és kint, így soha nem javasol szellőztetést, ha kint párásabb van.
- 🍄 **Penészkockázat.** Megbecsüli a relatív páratartalmat a fal leghidegebb pontján (fRsi hőmérsékleti tényező, EN ISO 13788).
- 🫁 **Elhasznált levegő.** Ha van CO₂-érzékelőd, azt használja. Egyébként azt számolja, mennyi ideig volt otthon valaki a legutóbbi szellőztetés óta.
- 🔥 **Kíméli a fűtést.** A lökésszerű szellőztetést úgy korlátozza, hogy a helyiség levegője legfeljebb a beállított értékkel hűljön le (alapértelmezés 2 °C). Ha télen száraz a levegő, csak röviden szellőztet a levegőcseréhez.
- 🌦️ **Kivárja a jobb időt.** Óránkénti előrejelzéssel a nem sürgős szellőztetés néhány órát várhat (alapból 3 h), ha kint jóval szárazabb, fűtéskor melegebb, kánikulában hűvösebb lesz, vagy ha éppen esik (az időjárás-entitás vagy saját esőérzékelő szerint).
- 🚪 **Mielőtt elmész.** A jelenléti előzményekből megtanulja, mikor szoktatok elmenni és hazaérni, és egy órával indulás előtt emlékeztet a helyiségek kiszellőztetésére, amelyeknek szükségük lenne rá, amíg senki sincs otthon.
- 🏠 **Jelenlét.** Kiválasztod a fontos személyeket. Az emlékeztetők csak az otthon lévők telefonjára mennek, az elhasznált levegő pedig csak akkor gyűlik, ha valaki otthon van. Egy helyiségnek saját személyei is lehetnek, pl. egy emelet vagy háztartás. Azt is kiválaszthatod, ki kap egyáltalán értesítést, pl. csak a szülők, míg a gyerekek tabletjei továbbra is számítanak a jelenlétbe.
- 🎓 **Tanul.** Minden ablaknyitásból megtanulja, milyen gyorsan cserélődik a levegő és hűl ki a helyiség. Azt is figyeli, milyen gyorsan nő a páratartalom, és ebből számolja a szellőztetési időt és a következő szellőztetést.
- 🪟 **Nyitott ablaknál.** *Kiszellőztetve* értesítés, amikor az ablak eléri a javasolt időt, és *Csukd be az ablakot* emlékeztető, ha télen jóval tovább nyitva marad. Ha senki sincs otthon, a helyiség minden személye megkapja. Ha esni kezd, szól, hol van nyitva ablak. Ablakérzékelőként a motoros ablak (`cover`) is használható.
- 🌀 **Eszközöket vezérel, ha szeretnéd.** Helyiségenként: a ventilátor vagy kapcsoló emlékeztető helyett a javasolt ideig fut, a motoros ablakok kinyílnak és újra bezáródnak (csak ha valaki otthon van, csendes időszakon kívül, eső és erős szél nélkül), a párátlanító pedig bekapcsol, ha párás a levegő és a szellőztetés nem segít. Egy kapcsoló mindent kikapcsol.
- 📊 **Statisztika.** Mai szellőztetési idő és szellőztetések száma minden helyiségben, hosszú távú előzményekkel a HA-ban.
- 🤖 **Opcionális MI.** Válassz bármilyen [AI Task](https://www.home-assistant.io/integrations/ai_task/) entitást (OpenAI, Google, Ollama…), és az írja meg az értesítés szövegét. A döntés és a számok mindig a beépített modelltől származnak.
- 📱 **Értesítések választás szerint** (ideje szellőztetni / kiszellőztetve / csukd be az ablakot / esik az eső), *Kész* és *Halasztás 1 órára* gombokkal, csendes időszakkal, emlékeztetési szünettel és kapcsolóval.

Ha a Fresh Air Advisor segít, támogathatod a további fejlesztését:

<a href="https://www.buymeacoffee.com/poskol"><img src="https://img.buymeacoffee.com/button-api/?text=Buy%20me%20a%20beer&emoji=%F0%9F%8D%BA&slug=poskol&button_colour=FFDD00&font_colour=000000&font_family=Cookie&outline_colour=000000&coffee_colour=ffffff" alt="Buy me a beer" height="60"></a>

## Képernyőképek

| Helyiség eszköze | Értesítések | Helyiség beállítása |
|---|---|---|
| <img src="https://raw.githubusercontent.com/michalpospiech/ha-fresh-air-advisor/master/docs/images/room.png" alt="Helyiség eszköze" width="420"> | <img src="https://raw.githubusercontent.com/michalpospiech/ha-fresh-air-advisor/master/docs/images/options.png" alt="Értesítések" width="260"> | <img src="https://raw.githubusercontent.com/michalpospiech/ha-fresh-air-advisor/master/docs/images/add-room.png" alt="Helyiség beállítása" width="260"> |

## Telepítés

**Home Assistant 2026.11+ (Marketplace):** *Beállítások → Marketplace*, keresd meg a **Fresh Air Advisor**-t, telepítsd, és menj végig a beállításon.

Vagy egy kattintással (beállított [My Home Assistant](https://my.home-assistant.io/) mellett):

[![Nyisd meg a Home Assistantot és ezt a repót a Marketplace-ben.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=michalpospiech&repository=ha-fresh-air-advisor&category=integration)

**Régebbi verziók HACS-szal:** HACS → keresd meg a **Fresh Air Advisor**-t → letöltés, HA újraindítása, majd *Beállítások → Eszközök és szolgáltatások → Integráció hozzáadása → Fresh Air Advisor*.

Ezután az integráció kártyáján a **Helyiség hozzáadása** gombbal add hozzá az összes helyiséget. Home Assistant 2025.9 vagy újabb szükséges.

## Beállítás

**Emeletek / háztartások:** a helyiségeknél töltsd ki **A helyiség személyei** mezőt (pl. emelet = egyik család, földszint = másik). A helyiség ekkor csak akkor számít lakottnak, ha közülük valaki otthon van, és az emlékeztetők, a *Kész*/*Halasztás* gombok és az ablakbezárási emlékeztetők csak az ő telefonjukra mennek. A további notify szolgáltatások minden helyiséget megkapnak. Egy helyiségnek **saját csendes időszaka** is lehet, pl. gyerekszoba, ahol korábban fekszenek le. Ha háztartásonként eltérő küszöböket szeretnél, add hozzá az integrációt kétszer.

**Fűtési szezon:** vagy egy saját entitás (`input_boolean`, kapcsoló vagy `climate`, amelynek módja nem `off`), vagy a küszöb alatti kültéri hőmérséklet (alapértelmezés 14 °C). Ne a kazán napközben ki-be kapcsoló entitását használd. Az `off` állású termosztáttal rendelkező helyiség nem számít fűtöttnek.

**Ablakérzékelők:** csak ablakok és kültéri ajtók érzékelőit add meg, belső ajtókét ne. A beállított minimumnál (alapértelmezés 1 perc) rövidebb nyitás nem számít szellőztetésnek.

**Ablak nélküli helyiségek** (pl. belső folyosó): a **Szellőztetés ezeken a helyiségeken át** mezőben add meg a szomszédos helyiségeket, ahonnan a levegőt kapja. A helyiség ekkor nem kap saját emlékeztetőt; ha szellőztetni kell, a szomszédos helyiség javasolt azzal, hogy maradjon nyitva az ajtó, és a szomszédok minden szellőztetése (ablakérzékelő vagy *Kész*) neki is beszámít.

## Fordítások

A fordítások javítását és új nyelveket szívesen fogadok, az útmutató az [angol README-ben](README.md#translations) található.

## Frissítések

Az új verziók GitHub Release-ként jelennek meg; a Marketplace (vagy a HACS) megtalálja őket, a HA pedig a *Beállítások → Frissítések* alatt kínálja fel. Tesztverziókat (`b`/`rc`) csak bekapcsolt *Pre-release* kapcsolóval kapsz. A változások a [CHANGELOG.md](CHANGELOG.md) fájlban vannak.

A részletes dokumentáció [angolul](docs/en/README.md) érhető el.
