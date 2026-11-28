<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/logo-dark.png">
  <img src="docs/logo.png" alt="Quench" width="360">
</picture>

Irrigazione multiarea per Home Assistant. Ogni area viene irrigata in base a
quanto ha fatto caldo, a quanta pioggia è caduta e a quanta acqua ha già
ricevuto, con valvole, unità di misura e limiti propri.

🇬🇧 [English](README.md)

> [!WARNING]
> **La 0.1.0 è uno scheletro.** Configurazione, entità e persistenza ci sono,
> ma Quench **non accende ancora nessuno switch**. Il pulsante di avvio
> manuale fa una prova a vuoto: scrive nel log e lancia l'evento
> `quench_dry_run`. Logica di irrigazione, pianificazione e servizi arrivano
> con le prossime versioni.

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
| Temperatura di riferimento | massima di ieri, media 3 giorni, media 7 giorni |
| Output della tabella | mm a settimana, minuti al giorno, moltiplicatore |
| Tabella delle temperature | una soglia per riga, es. `24: 20` |

La tabella si legge a gradini: vale la riga con la soglia più alta che non
supera la temperatura. Sotto la prima soglia il valore è 0.

### Area

- uno o più switch, aperti **in serie** o **in parallelo**
- unità: **mm** o **minuti**
- portata in mm/h
- fabbisogno base settimanale (solo con la tabella a moltiplicatore)
- durata minima e massima di un run

Uno switch può stare in una sola area. La portata è obbligatoria quando l'area
lavora in mm, oppure quando la tabella dà mm e l'area ragiona in minuti.

## Entità

| Dispositivo | Entità |
|---|---|
| Impianto | Stato, Irrigazione automatica, Pausa (giorni) |
| Ogni area | Irrigato settimana, Ultima irrigazione, Area abilitata, Durata manuale, Avvio manuale |

## Licenza

[MIT](LICENSE)
