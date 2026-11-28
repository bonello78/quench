<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/logo-dark.png">
  <img src="docs/logo.png" alt="Quench" width="360">
</picture>

Irrigazione multiarea per Home Assistant. Ogni area viene irrigata in base a
quanto ha fatto caldo, a quanta pioggia è caduta e a quanta acqua ha già
ricevuto, con valvole, unità di misura e limiti propri.

🇬🇧 [English](README.md)

> [!NOTE]
> **Modalità ombra.** Fino alla 0.3 Quench **non accende né spegne mai uno
> switch**. Osserva gli switch delle aree (comandati da quello che usi oggi:
> Node-RED, Scheduler, automazioni), conta l'acqua data, tiene il bilancio
> settimanale e calcola cosa farebbe lui. Puoi farlo girare accanto al tuo
> impianto attuale e confrontare prima di affidargli le valvole.

## Installazione

### HACS

1. HACS → menu a tre puntini → **Repository personalizzati**.
2. Aggiungi `https://github.com/bonello78/quench`, categoria **Integrazione**.
3. Installa **Quench** e riavvia Home Assistant.

### A mano

Copia `custom_components/quench` in `/config/custom_components/` e riavvia.

## Configurazione

**Impostazioni → Dispositivi e servizi → Aggiungi integrazione → Quench.**
Poi, dalla pagina dell'integrazione, **Aggiungi area** per ogni zona.

### Impianto

| Campo | Note |
|---|---|
| Sensore temperatura esterna | `device_class: temperature` |
| Sensore pioggia giornaliera | `device_class: precipitation` |
| Entità meteo | facoltativa, per le previsioni |
| Pioggia ultime 24 ore | sensore facoltativo, oltre la soglia il run salta |
| Soglia pioggia | mm (ultime 24 ore o previsti nelle prossime 24) oltre i quali il run salta, 0 spegne il controllo |
| Temperatura di riferimento | massima di ieri, media 3 giorni, media 7 giorni |
| Output della tabella | mm a settimana, minuti al giorno, moltiplicatore |
| Tabella delle temperature | una soglia per riga, es. `24: 20` |

La tabella si legge a gradini: vale la riga con la soglia più alta che non
supera la temperatura. Sotto la prima soglia il valore è 0.

### Area

- uno o più switch, aperti **in serie** o **in parallelo**
- tabella delle temperature propria (facoltativa), che dà direttamente il fabbisogno settimanale dell'area
- erogazioni a settimana (facoltative): ogni run dà fabbisogno / erogazioni, mai più del residuo
- unità: **mm** o **minuti**
- portata in mm/h
- fabbisogno base settimanale (solo con la tabella a moltiplicatore)
- durata minima e massima di un run

Uno switch può stare in una sola area. La portata è obbligatoria quando l'area
lavora in mm, oppure quando la tabella dà mm e l'area ragiona in minuti.

## Come decide

1. La temperatura di riferimento arriva dalle statistiche giornaliere del
   recorder (massima di ieri, oppure media di 3 o 7 giorni).
2. La tabella la trasforma nel fabbisogno settimanale, convertito
   nell'unità di ogni area.
3. Si tolgono la pioggia della settimana e l'acqua già data.
4. Quello che resta diventa il run, salvo uno stop. I controlli seguono
   quest'ordine: irrigazione automatica spenta, pausa, area disattivata,
   pioggia prevista, fabbisogno già coperto, run sotto la durata minima. Il
   run non supera mai la durata massima dell'area.

I totali settimanali ripartono il lunedì.

## Entità

| Dispositivo | Entità |
|---|---|
| Impianto | Stato, Irrigazione automatica, Pausa (giorni), Temperatura di riferimento, Valore tabella, Pioggia settimana, Pioggia prevista oggi |
| Ogni area | Irrigato settimana, Fabbisogno settimana, Fabbisogno residuo, Copertura fabbisogno, Run Quench, Decisione, Ultima irrigazione, Durata ultimo run, Quench all'ultimo run, Decisione all'ultimo run, Area abilitata, Durata manuale, Avvio manuale |

Quando parte un run reale, Quench si segna la decisione che aveva in quel
momento (*Quench all'ultimo run*), così puoi metterla accanto a quello che è
successo davvero. A fine run lancia anche l'evento `quench_run_observed`.

## Dashboard

Quench include una strategia di dashboard che costruisce le viste a partire
dalle aree, solo con card native.

1. **Impostazioni → Dashboard → Aggiungi dashboard → Nuova dashboard da zero.**
2. Aprila, poi **Modifica → tre puntini → Editor di configurazione grezza**, e
   sostituisci tutto con:

   ```yaml
   strategy:
     type: custom:quench
   ```

Ottieni una vista **Irrigazione** (impianto più una sezione per area) e una
vista **Confronto** che mette l'ultimo run reale di ogni area accanto alla
decisione di Quench. Aggiungi o togli un'area e la dashboard si adegua.

## Licenza

[MIT](LICENSE)
