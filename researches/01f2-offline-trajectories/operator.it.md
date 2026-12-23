# Analisi dell’episodio SO-101 su Fedora

[Studio 01F.2](README.md) · 23/12/2026 · [Metodo](method.md)

## Leggere il riepilogo

Lavorare con il robot spento e i file fermi. Usare l’ambiente Python già predisposto con PyArrow. Non occorrono installazioni, privilegi amministrativi, periferiche, simulatore o accessi al servizio Hugging Face. Se si dispone già del file singolo `SO101-01F2.py`, basta aprire il terminale nella sua cartella.

```sh
(conda activate lerobot && python -I -B -S SO101-01F2.py)
```

Il programma stampa una sola riga JSON. Un riepilogo `described` contiene i risultati numerici dei sei giunti. Se compare `withheld`, conservare `reason` e `review`. Eventuali differenze vanno esaminate sui file originali. Evitare di rigenerare il dataset o cambiare i valori per far superare i controlli.

Il JSON contiene numeri aggregati, inclusi gli estremi per canale. Va trattato come materiale interno. Non contiene righe complete, percorsi locali, impronte dei file, descrizioni delle attività o dati di calibrazione. Nessun risultato autorizza l’avvio del robot.

## Esplorare le serie in privato

Facoltativamente, con una shell Bash nella stessa cartella, salvare una pagina locale con nome nuovo. La shell limita i permessi al proprietario e impedisce di sovrascrivere un file esistente.

```sh
(umask 077; set -C; conda activate lerobot && python -I -B -S SO101-01F2.py --html > SO101-01F2-locale.html)
```

Aprire il file nel browser solo se il comando è riuscito. In caso di errore la shell può aver creato un file vuoto. L’HTML contiene tutte le serie di stato e azione e un’impronta locale dei tre file. Non caricarlo in una repository, su un sito o in una chat pubblica. Il grafico funziona senza rete. La versione [report.it.html](report.it.html) di questo archivio contiene soltanto esempi sintetici.

## Come interpretare i dati

1. Prima di leggere i valori, verificare `sources_stable_on_reread` e `checks.review`. Una seconda lettura uguale riguarda i file disponibili in quel momento. L’origine storica rimane da documentare.
2. Leggere separatamente `state` e `action`. Per ciascuno, `span` dà l’escursione, `travel` la somma delle variazioni assolute e `flat` il numero di intervalli uguali. Le unità restano quelle memorizzate. La pinza ha una scala propria.
3. Osservare il verso dei passi e le mediane delle loro ampiezze. Confrontare i picchi con il 95° percentile e ispezionare il campione indicato da `peak_step_end`. Uno scatto numerico può avere più spiegazioni.
4. Per confrontare le forme leggere `shape_mae` dopo aver controllato entrambe le escursioni. Un risultato vicino a zero è compatibile con ampiezze molto diverse. Una correlazione elevata a uno spostamento di un campione non misura il tempo di risposta del motore.
5. Con un solo episodio senza video rimangono aperte la sincronizzazione, l’interpretazione fisica delle azioni e la valutazione di ACT e SmolVLA.

## Riprodurre il lettore

Da un checkout della repository, nella cartella principale, questo comando crea esclusivamente il sorgente portatile. Il nome di destinazione deve essere libero.

```sh
(set -C; python3 -I -B -S researches/01f2-offline-trajectories/pack.py > SO101-01F2.py)
sha256sum SO101-01F2.py
```

Impronta SHA-256 del programma pubblicato

```text
ca8af0dccafb6c06f1faeb8ac62e19e4613f7a8e5d0a97c35d9b53f163b1f096
```

Il programma seleziona la cartella convenzionale `openrgd/so101-smoke` nella cache LeRobot della home. Legge soltanto `meta/info.json`, un Parquet sotto `data` e uno sotto `meta/episodes`. Limite di 2 MiB per file, cartelle e nomi controllati. I collegamenti simbolici vengono esclusi. La lettura può aggiornare i tempi di accesso del filesystem. Per conservare anche questi tempi usare una copia già disponibile in sola lettura. Il calcolo richiede un ambiente locale e file di provenienza fidata.
