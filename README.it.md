# Consulente di aerazione per Home Assistant

![Fresh Air Advisor](https://raw.githubusercontent.com/michalpospiech/ha-fresh-air-advisor/master/docs/images/hero.png)

🇬🇧 [English](README.md) · 🇨🇿 [Čeština](README.cs.md) · 🇸🇰 [Slovenčina](README.sk.md) · 🇵🇱 [Polski](README.pl.md) · 🇩🇪 [Deutsch](README.de.md) · 🇭🇺 [Magyar](README.hu.md) · 🇮🇹 **Italiano**

📖 **[Documentazione](docs/en/README.md)** (English) · [česky](docs/cs/README.md)

Ti dice **quando** arieggiare **quale stanza** e **per quanto tempo**, senza raffreddare la casa mentre il riscaldamento è acceso.
Bastano i sensori di temperatura e umidità che hai già. Sensori di CO₂ e contatti delle finestre migliorano i risultati, ma non sono necessari.

- 💧 **Fisica, non tentativi.** Confronta l'umidità *assoluta* dentro e fuori, quindi non consiglia mai di arieggiare quando fuori è più umido.
- 🍄 **Rischio di muffa.** Stima l'umidità relativa nel punto più freddo della parete (fattore di temperatura fRsi secondo EN ISO 13788).
- 🫁 **Aria viziata.** Se hai un sensore di CO₂ lo usa. Altrimenti conta per quanto tempo qualcuno è stato in casa dall'ultima aerazione.
- 🔥 **Amico del riscaldamento.** L'aerazione a finestre spalancate viene limitata in modo che l'aria della stanza si raffreddi al massimo del valore impostato (predefinito 2 °C). Se d'inverno l'aria è secca, arieggia solo brevemente per il ricambio d'aria.
- 🌦️ **Aspetta un tempo migliore.** Con una previsione oraria un'aerazione non urgente può attendere qualche ora (3 h di default) quando fuori sarà nettamente più secco, più caldo con il riscaldamento acceso, più fresco nelle giornate calde, o quando sta piovendo (secondo l'entità meteo o un tuo sensore di pioggia).
- 🚪 **Prima di uscire.** Dalla cronologia delle presenze impara quando di solito uscite e rientrate, e un'ora prima di uscire ricorda di arieggiare le stanze che ne avrebbero bisogno mentre non c'è nessuno.
- 🏠 **Presenza.** Scegli le persone che contano. I promemoria vanno solo ai telefoni di chi è in casa, e l'aria viziata si accumula solo quando c'è qualcuno. Una stanza può avere persone proprie, ad es. un piano o un nucleo familiare. Puoi anche scegliere chi riceve le notifiche, ad es. solo i genitori, mentre i tablet dei bambini contano comunque per la presenza.
- 🎓 **Impara.** Da ogni apertura della finestra impara quanto velocemente la stanza ricambia l'aria e si raffredda. Segue anche quanto velocemente sale l'umidità e calcola di conseguenza la durata e la prossima aerazione.
- 🪟 **Con la finestra aperta.** Avviso *Arieggiato* quando la finestra raggiunge il tempo consigliato e promemoria *Chiudi la finestra* se d'inverno resta aperta molto più a lungo. Se non c'è nessuno in casa, li ricevono tutte le persone della stanza. Quando inizia a piovere, avvisa dove c'è una finestra aperta. Anche le finestre motorizzate (`cover`) valgono come sensori di finestra.
- 🌀 **Comanda i dispositivi, se vuoi.** Per stanza: un ventilatore o interruttore funziona per il tempo consigliato invece di un promemoria, le finestre motorizzate si aprono e si richiudono (solo con qualcuno in casa, fuori dalle ore di silenzio, senza pioggia né vento forte) e un deumidificatore si accende quando è umido e aerare non aiuterebbe. Un interruttore spegne tutto.
- 📊 **Statistiche.** Tempo e numero di aerazioni di oggi per ogni stanza, con lo storico a lungo termine in HA.
- 🤖 **IA facoltativa.** Scegli qualsiasi entità [AI Task](https://www.home-assistant.io/integrations/ai_task/) (OpenAI, Google, Ollama…) e sarà lei a scrivere il testo delle notifiche. Decisioni e numeri vengono sempre dal modello integrato.
- 📱 **Notifiche a scelta** (è ora di arieggiare / arieggiato / chiudi la finestra / piove), con i pulsanti *Fatto* e *Rimanda di 1 h*, ore di silenzio, intervallo tra i promemoria e interruttore.

Se Fresh Air Advisor ti è utile, puoi sostenerne l'ulteriore sviluppo:

<a href="https://www.buymeacoffee.com/poskol"><img src="https://img.buymeacoffee.com/button-api/?text=Buy%20me%20a%20beer&emoji=%F0%9F%8D%BA&slug=poskol&button_colour=FFDD00&font_colour=000000&font_family=Cookie&outline_colour=000000&coffee_colour=ffffff" alt="Buy me a beer" height="60"></a>

## Screenshot

| Dispositivo della stanza | Notifiche | Impostazione della stanza |
|---|---|---|
| <img src="https://raw.githubusercontent.com/michalpospiech/ha-fresh-air-advisor/master/docs/images/room.png" alt="Dispositivo della stanza" width="420"> | <img src="https://raw.githubusercontent.com/michalpospiech/ha-fresh-air-advisor/master/docs/images/options.png" alt="Notifiche" width="260"> | <img src="https://raw.githubusercontent.com/michalpospiech/ha-fresh-air-advisor/master/docs/images/add-room.png" alt="Impostazione della stanza" width="260"> |

## Installazione

**Home Assistant 2026.11+ (Marketplace):** *Impostazioni → Marketplace*, cerca **Fresh Air Advisor**, installalo e completa la configurazione.

Oppure con un clic (con [My Home Assistant](https://my.home-assistant.io/) configurato):

[![Apri la tua istanza di Home Assistant e questo repository nel Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=michalpospiech&repository=ha-fresh-air-advisor&category=integration)

**Versioni precedenti con HACS:** HACS → cerca **Fresh Air Advisor** → scarica, riavvia HA, poi *Impostazioni → Dispositivi e servizi → Aggiungi integrazione → Fresh Air Advisor*.

Poi aggiungi tutte le stanze con **Aggiungi stanza** nella scheda dell'integrazione. Richiede Home Assistant 2025.9 o successivo.

## Configurazione

**Piani / nuclei familiari:** imposta **Persone di questa stanza** nelle stanze (ad es. piano di sopra = una famiglia, piano terra = un'altra). La stanza è considerata abitata solo quando una di loro è in casa, e i promemoria, i pulsanti *Fatto*/*Rimanda di 1 h* e i promemoria di chiusura vanno solo ai loro telefoni. I servizi di notifica aggiuntivi ricevono tutte le stanze. Una stanza può avere anche **ore di silenzio proprie**, ad es. la cameretta dei bambini, che vanno a letto prima. Per soglie diverse per nucleo familiare, aggiungi l'integrazione due volte.

**Stagione di riscaldamento:** un'entità a scelta (`input_boolean`, interruttore o `climate` la cui modalità non è `off`) oppure la temperatura esterna sotto una soglia (predefinita 14 °C). Non usare l'entità della caldaia che si accende e si spegne durante il giorno. Una stanza con il termostato su `off` non è considerata riscaldata.

**Sensori delle finestre:** usa solo i sensori di finestre e porte verso l'esterno, non delle porte interne. Le aperture più brevi del minimo impostato (predefinito 1 min) non contano come aerazione.

**Stanze senza finestre** (ad es. un corridoio interno): in **Arieggiata attraverso le stanze** indica le stanze vicine da cui riceve l'aria. La stanza non riceve più promemoria propri; quando ha bisogno di aria fresca viene consigliata la stanza vicina con l'invito a lasciare la porta aperta, e ogni aerazione delle stanze vicine (sensore della finestra o *Fatto*) vale anche per lei.

## Traduzioni

Correzioni e nuove lingue sono benvenute, la guida è nel [README in inglese](README.md#translations).

## Aggiornamenti

Le nuove versioni escono come GitHub Release; il Marketplace (o HACS) le trova e HA le propone in *Impostazioni → Aggiornamenti*. Le versioni di prova (`b`/`rc`) si ricevono solo con l'interruttore *Pre-release* attivo. Le modifiche sono nel [CHANGELOG.md](CHANGELOG.md).

La documentazione dettagliata è disponibile [in inglese](docs/en/README.md).
