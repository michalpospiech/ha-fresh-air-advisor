<img src="custom_components/fresh_air_advisor/brand/icon@2x.png" alt="Fresh Air Advisor" width="96" align="right">

# Rádce větrání pro Home Assistant

🇬🇧 [English](README.md)

Řekne ti, **kdy** a **kterou místnost** vyvětrat a **na jak dlouho**, aby ti během topení nevychladl byt.
Stačí čidla teploty a vlhkosti, která už máš. CO₂ čidla a okenní kontakty výsledky zlepší, ale nejsou nutné.

- 💧 **Fyzika, ne odhad.** Porovnává *absolutní* vlhkost uvnitř a venku, takže nikdy nedoporučí větrat, když je venku vlhčeji.
- 🍄 **Riziko plísní.** Odhaduje relativní vlhkost u nejstudenějšího místa stěny (teplotní faktor fRsi podle EN ISO 13788).
- 🫁 **Vydýchaný vzduch.** Když máš CO₂ čidlo, řídí se jím. Jinak počítá, jak dlouho byl od posledního větrání někdo doma.
- 🔥 **Ohleduplné k topení.** Nárazové větrání zkrátí tak, aby vzduch v místnosti vychladl nejvýš o nastavenou hodnotu (výchozí 2 °C). Když je v zimě vzduch suchý, větrá jen krátce kvůli výměně vzduchu.
- 🏠 **Přítomnost.** Vybereš osoby, na kterých záleží. Výzvy chodí jen na telefony těch, kdo jsou doma, a vydýchaný vzduch se počítá jen když je někdo doma. Místnost může mít vlastní osoby, třeba dětský pokoj jen děti.
- 🎓 **Učí se.** Z každého otevření okna se naučí, jak rychle se v dané místnosti vymění vzduch a jak rychle chladne. Sleduje i to, jak rychle přibývá vlhkost. Podle toho počítá dobu větrání a předpověď dalšího větrání.
- 🪟 **Připomínka zavření okna.** Když okno v zimě zůstane otevřené déle, než bylo potřeba, přijde upozornění. Když není nikdo doma, dostanou ho všichni.
- 🤖 **Volitelně AI.** Vybereš libovolnou entitu [AI Task](https://www.home-assistant.io/integrations/ai_task/) (OpenAI, Google, Ollama…) a ta napíše text notifikace. Rozhodnutí a čísla vždy počítá vestavěný model.
- 📱 **Notifikace s tlačítky** *Vyvětráno* a *Odložit 1 h*, noční klid, rozestup připomínek a vypínač.

## Instalace

**Home Assistant 2026.11+ (Marketplace):** *Nastavení → Marketplace → Přidat z odkazu* → `https://github.com/michalpospiech/ha-fresh-air-advisor`, nainstaluj **Fresh Air Advisor** a projdi nastavení.

**Starší verze s HACS:** HACS → ⋮ → *Vlastní repozitáře* → výše uvedená adresa, kategorie *Integrace*, nainstaluj, restartuj HA a pak *Nastavení → Zařízení a služby → Přidat integraci → Fresh Air Advisor*.

Potom na kartě integrace přes **Přidat místnost** přidej všechny místnosti.

Vyžaduje Home Assistant 2025.9 nebo novější.

**Patra / domácnosti:** u místností vyplň **Osoby pro tuto místnost** (např. patro = jedna rodina, přízemí = druhá). Místnost se pak bere jako obsazená jen když je doma někdo z nich a výzvy, tlačítka *Vyvětráno*/*Odložit* i připomínky zavření okna chodí jen na jejich telefony. Další notify služby dostávají všechny místnosti. Pokud chceš pro každou domácnost jiný noční klid nebo prahy, přidej integraci dvakrát.

Popis entit, služeb, událostí a výpočtu najdeš v [anglickém README](README.md).
