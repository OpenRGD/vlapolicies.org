# Recupero dei file SO-101 su Fedora

[Studio 01F.1](README.md) · 18 dicembre 2026 · Solo documenti e file locali

Il lettore lavora con il robot spento. Non servono un ambiente LeRobot attivo, una connessione seriale o privilegi amministrativi. Il risultato è un inventario parziale. Nessuna riga di questo rapporto può dare il via a una prova fisica.

## Quale versione usare

La versione pubblica [audit.py](audit.py) parte da cartelle convenzionali e non contiene le impronte del laboratorio. Una copia locale predisposta per confrontare materiali storici può includere percorsi relativi e impronte di riferimento. Tenerla nell’archivio privato di lavoro.

Per esaminare una cartella personale con i progetti in `robotics`, aprire il terminale dove si trova il lettore ed eseguire il comando seguente. Se la copia locale ha un nome diverso, usare quel nome.

```sh
python3 -I -B -S audit.py
```

Per esaminare una copia montata in sola lettura, indicare con `--home` la cartella che corrisponde alla home dell’utente. I percorsi di `--work` e `--cache` sono relativi a quella cartella.

```sh
python3 -I -B -S audit.py --home /percorso/copia-home --work robotics --cache .cache/huggingface/lerobot
```

Il programma stampa una sola riga JSON. Non apre connessioni e non crea un file con i risultati. Con `--private` aggiunge percorsi relativi, revisioni e impronte dei file letti per intero. Questo dettaglio deve restare locale.

## Ordine di lettura

| Sezione | Come interpretarla |
| --- | --- |
| `inspection_warnings` | Controllare prima eventuali accessi mancati, limiti o collegamenti simbolici ignorati. Una voce saltata non equivale a un file assente. |
| `calibration` e `copies` | Verificare separatamente struttura, uguaglianza dei byte e provenienza. Una differenza può dipendere anche dalla formattazione del JSON. Non sovrascrivere una versione con un’altra. |
| `datasets` | Il lettore esamina in ordine cache LeRobot e due percorsi alternativi della cartella dati. Un conteggio dichiarato nei metadati non dimostra l’integrità delle righe, la presenza del video o la sincronizzazione. |
| `lerobot` e `adapter` | La versione dichiarata e il riferimento Git sono indizi. Il confronto di tre file per pacchetto può rivelare differenze anche quando la versione dichiarata coincide. |
| `checkpoint_files` | Una configurazione e un file di pesi sono candidati da verificare. Il lettore non carica i modelli. Un collegamento simbolico denominato `last` viene ignorato. |
| `historical_records` | Un riferimento coincidente riconosce una copia di un documento precedente. Le anomalie storiche vanno riconciliate con prove successive e con il responsabile del laboratorio. |

Se un elemento non compare, controllare che le cartelle selezionate corrispondano al notebook. Non ricreare dataset, configurazioni o calibrazioni per ottenere un risultato diverso. In caso di conflitto conservare le copie e le date, verificare la provenienza e tenere aperto il relativo punto di [01F](../01f-pilot-readiness/readiness.csv).

## Eventuali registri di prova

Per un CSV X103 già esistente rimane disponibile [inventory.py di 01F](../01f-pilot-readiness/inventory.py) nel checkout completo. Il lettore di 01F.1 non cerca registri in tutta la home. Il [protocollo ufficiale](https://openrgd.org/lerobot/so101-evaluation) resta il riferimento per prove, interruzioni e responsabilità del laboratorio.
