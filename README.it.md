<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/logo-dark.png">
  <img src="docs/logo.png" alt="Quench" width="360">
</picture>

Irrigazione intelligente per Home Assistant che decide in base all'acqua che
ogni area ha ricevuto davvero: i run programmati, la pioggia e le irrigazioni
manuali contano tutti per un fabbisogno settimanale che dipende dalla
temperatura. Più aree, ognuna con il suo programma e le sue valvole, e una
modalità ombra per provarlo senza rischi.

🇬🇧 [English](README.md)

> [!NOTE]
> **Modalità ombra.** Ogni area parte in modalità ombra, in cui Quench **non
> accende né spegne mai uno switch**. Osserva gli switch delle aree (comandati da quello che usi oggi:
> Node-RED, Scheduler, automazioni), conta l'acqua data, tiene il bilancio
> settimanale e calcola cosa farebbe lui. Puoi farlo girare accanto al tuo
> impianto attuale e confrontare prima di affidargli le valvole.

## Schermate

| Indicatori | Statistiche | Admin |
|---|---|---|
| ![Indicatori](docs/screenshots/indicators.png) | ![Statistiche](docs/screenshots/statistics.png) | ![Admin](docs/screenshots/admin.png) |

## Installazione

### HACS

1. HACS → menu a tre puntini → **Repository personalizzati**.
2. Aggiungi `https://github.com/bonello78/quench`, categoria **Integrazione**.
3. Installa **Quench** e riavvia Home Assistant.

### A mano

Copia `custom_components/quench` in `/config/custom_components/` e riavvia.

## Configurazione

1. **Impostazioni → Dispositivi e servizi → Aggiungi integrazione → Quench** e
   dai un nome all'impianto. Lì non serve altro.
2. Crea la dashboard (sotto) e apri la vista **Admin**. Tutto il resto si
   configura da lì e si cambia quando vuoi:
   - **Impianto:** lingua (automatica, italiano, inglese) per la dashboard e i
     nomi delle entità (gli entity ID restano sempre in inglese); sensore della temperatura e riferimento (massima di ieri,
     media di 3 o 7 giorni), sensori di pioggia giornaliera, settimanale e
     delle ultime 24 ore, entità meteo, soglia pioggia, output della tabella
     (mm a settimana, minuti al giorno, moltiplicatore) e tabella delle
     temperature, modificabile riga per riga con l'anteprima del valore di oggi
   - **Aree:** aggiungi, rinomina, elimina; modalità (ombra o attiva);
     programma (giorni e orari di partenza); switch (ognuno in una sola area, in
     serie o in parallelo), unità (mm o minuti), portata, erogazioni a
     settimana, durata minima e massima, tabella propria facoltativa che dà
     direttamente il fabbisogno settimanale dell'area

La tabella si legge a gradini: vale la riga con la soglia più alta che non
supera la temperatura. Sotto la prima soglia il valore è 0.

## Ombra e attiva

Ogni area parte in modalità **ombra**: Quench non tocca i suoi switch, li
osserva, conta l'acqua e agli orari del programma registra cosa avrebbe dato.
Quando ti fidi, passa l'area in **attiva**: agli orari del programma Quench
decide e irriga, un'area alla volta.

In attiva gli switch si spengono sempre a fine run, dopo un errore o dopo
`quench.stop_all`; uno switch che diventa non disponibile ferma il run; dopo un
riavvio gli switch delle aree attive trovati accesi vengono spenti.

## Servizi

| Servizio | Cosa fa |
|---|---|
| `quench.start_area` | Avvia subito un'area (dispositivo dell'area, minuti facoltativi). In ombra è una prova a vuoto |
| `quench.skip_next` | Il prossimo run in programma dell'area non parte |
| `quench.stop_all` | Ferma il run in corso e svuota la coda |
| `quench.pause` | Sospende l'irrigazione automatica per N giorni, 0 la riprende |

Eventi: `quench_run_started`, `quench_run_finished`, `quench_skipped`,
`quench_shadow_run`, `quench_run_observed`.

## Come decide

1. La temperatura di riferimento arriva dalle statistiche giornaliere del
   recorder (massima di ieri, oppure media di 3 o 7 giorni).
2. La tabella la trasforma nel fabbisogno settimanale, convertito
   nell'unità di ogni area.
3. Si tolgono la pioggia e l'acqua già data nella settimana. La pioggia si
   conta da lunedì, oppure sugli ultimi 7 giorni se lo scegli nella vista
   Admin: così un weekend di pioggia vale anche a inizio settimana.
4. Quello che resta diventa il run, salvo uno stop. I controlli seguono
   quest'ordine: modalità inverno, pausa, area disattivata,
   pioggia prevista, fabbisogno già coperto, run sotto la durata minima. Il
   run non supera mai la durata massima dell'area.

I totali settimanali ripartono il lunedì.

## Modalità inverno

Accendi lo switch **Modalità inverno** quando l'impianto si ferma per la
stagione. Finché è accesa Quench non apre nessuna valvola e non simula nessun
run, in tutte le aree e in entrambe le modalità. La accendi e la spegni solo
tu: non dipende da temperatura o data.

- Agli orari del programma ogni area registra un salto con motivo `winter`, e
  la dashboard mostra un avviso in testa agli Indicatori.
- L'avvio manuale funziona ancora, come Ferma tutto. L'acqua data a mano, o da
  un altro sistema su un'area in ombra, viene contata.
- Accenderla ferma un run programmato in corso (l'acqua data fin lì si
  conta). Un run manuale finisce. Spegnerla non recupera i run saltati.
- Un *Salta il prossimo* già chiesto aspetta e si usa al primo run dopo
  l'inverno. Il conto della pausa continua ma non ha effetto.
- Resta dopo i riavvii e lancia `quench_winter_mode_changed` con `enabled`.

## Entità

| Dispositivo | Entità |
|---|---|
| Impianto | Stato, Modalità inverno, Pausa (giorni), Temperatura di riferimento, Valore tabella, Pioggia nel bilancio, Pioggia prevista 24 ore |
| Ogni area | Irrigato settimana, Fabbisogno settimana, Fabbisogno residuo, Copertura fabbisogno, Run Quench, Decisione, Ultima irrigazione, Durata ultimo run, Quench all'ultimo run, Decisione all'ultimo run, Area abilitata, Durata manuale, Avvio manuale |

Quando parte un run reale, Quench si segna la decisione che aveva in quel
momento (*Quench all'ultimo run*), così puoi metterla accanto a quello che è
successo davvero. A fine run lancia anche l'evento `quench_run_observed`.

## Dashboard

Una sola dashboard con tre viste, costruite dalle aree e aggiornate da sole:

| Vista | Per chi | Cosa contiene |
|---|---|---|
| **Indicatori** | tutti | stato e controlli dell'impianto, una sezione per area: copertura, irrigato, pioggia, fabbisogno, ultima irrigazione, run e decisione di Quench, avvio manuale |
| **Statistiche** | tutti | storico di 30 giorni di irrigato e fabbisogno, copertura, temperatura e pioggia; il confronto tra ogni run reale e la decisione di Quench |
| **Admin** | amministratori | tutta la configurazione |

Per crearla: **Impostazioni → Dashboard → Aggiungi dashboard → Nuova dashboard
da zero**, aprila, **Modifica → tre puntini → Editor di configurazione
grezza**, e sostituisci tutto con:

```yaml
strategy:
  type: custom:quench
```

## Sicurezza

Quench gira dentro Home Assistant con i suoi permessi e lo script della
dashboard si carica in ogni pagina della tua sessione, quindi entrambi vengono
controllati a ogni push e prima di ogni release. L'audit Python rifiuta codice
dinamico, processi esterni, client di rete, scritture su file e dipendenze non
fissate: Quench legge solo le entità che scegli, comanda le valvole che gli
assegni e salva il suo stato con lo storage di HA. L'audit dello script
rifiuta chiamate di rete, storage del browser e codice offuscato, ammette
chiamate websocket solo verso l'API Admin di Quench e poi esegue lo script in
una sandbox per confermare che definisce solo la strategia della dashboard e
la card Admin. Ogni audit dimostra anche di bloccare una copia manomessa.

Gli aggiornamenti delle dipendenze arrivano da Dependabot: quelli delle
action ufficiali di GitHub entrano da soli quando tutti i controlli
obbligatori sono verdi, il resto si rivede a mano. Il branch `main` rifiuta
force push e cancellazioni.

Le release non hanno allegati: il Marketplace installa i file del tag. Un job
settimanale controlla che l'ultimo tag punti ancora al commit da cui è nata la
release, che non siano comparsi allegati e che il codice del tag passi ancora
entrambi gli audit.

## Problemi

- **Diagnostica:** Impostazioni → Dispositivi e servizi → Quench → tre puntini
  → *Scarica diagnostica*. Allega il file alle segnalazioni.
- **Log di debug:** stesso menu → *Abilita il log di debug*, riproduci il
  problema, poi disabilitalo.
- **La dashboard non cambia dopo un aggiornamento:** ricarica forzata del
  browser, oppure nell'app *Impostazioni → Reimposta la cache del frontend*.

## Licenza

[MIT](LICENSE)
