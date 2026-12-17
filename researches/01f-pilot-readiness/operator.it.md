# Scheda di preparazione del pilota SO-101

[VLA-POLICIES-01F](README.md) · 18 dicembre 2026 · Solo verifica documentale e prova offline

**Esito attuale — Prerequisiti fisici aperti.** Questa scheda serve a preparare il confronto tra ACT e SmolVLA sincrona. Non autorizza movimenti, connessioni al robot, addestramento o raccolta di dati. Non occorre accendere il banco per il primo passaggio.

## 1. Recuperare ciò che esiste già

L’obiettivo immediato è ricostruire la provenienza delle evidenze. Partire dagli archivi autorizzati del laboratorio. Per ogni voce annotare il riferimento, la revisione, l’eventuale impronta e ciò che resta da verificare. Se un file manca, registrare la lacuna.

| Chi può verificarlo | Che cosa cercare | Che cosa deve risultare chiaro |
| --- | --- | --- |
| Responsabile del banco | Configurazioni di leader e follower, calibrazioni, mappa dei dispositivi | Corrispondenza con gli esemplari attuali e data dell’ultima verifica documentata |
| Responsabile dei dati | Episodio locale indicato come `openrgd/so101-smoke`, eventuali altri episodi, immagini e metadati | Quali dati appartengono al test senza video e quali a eventuali registrazioni sincronizzate |
| Responsabile delle policy | Versioni esatte di ACT e SmolVLA, dati e parametri di addestramento, ingressi visivi | Stessa attività, compatibilità degli ingressi, controllo delle sovrapposizioni con la valutazione |
| Responsabile del software | Revisione LeRobot e adattatori, frequenze, unità delle azioni, modalità sincrona e riferimenti temporali | Possibilità di ricostruire i tempi da osservazione a comando e di distinguere l’effettivo movimento |
| Responsabile dello studio | Immagini delle pose, riferimenti di ripristino, task, scadenza, criteri di esito, tempo disponibile, supervisione | Esistenza di una versione concordata prima di una futura raccolta |

I ruoli sono proposti. Non risultano incarichi assegnati da questo studio. Il [registro dei 18 punti aperti](readiness.csv) distingue ciò che serve prima del pilota dalle decisioni per una conferma successiva.

## 2. Verificare i file offline

Dalla cartella dello studio, con Python 3.9 o successivo, il primo comando ricontrolla i calcoli e gli esempi sintetici. Il secondo calcola l’impronta di un singolo file indicato esplicitamente. Il terzo legge una copia locale di un eventuale registro X103 nel [formato originale](https://openrgd.org/research/so101-embodiment-lab/trial-template.csv). Gli ultimi due percorsi sono esempi da sostituire solo se i materiali esistono.

```sh
python3 -B reproduce.py
python3 -B inventory.py --sha256 "/percorso/locale/configurazione.json"
python3 -B inventory.py --trials "/percorso/locale/prove-x103.csv"
```

- Confrontare l’impronta con una fonte attendibile. Il calcolo da solo non identifica l’hardware.
- Il lettore mostra conteggi e anomalie. Un CSV vuoto con le intestazioni corrette significa zero registrazioni. L’assenza di anomalie non dimostra l’esecuzione, l’abbinamento o la sicurezza del banco.
- Il lettore non segue i collegamenti agli allegati. Conservare file originali, percorsi locali e dati sensibili nell’archivio autorizzato. Rendere pubblici solo materiali verificati e condivisibili.
- Per i valori ammessi e i vincoli del lettore consultare [Local inventory](protocol.md#local-inventory).

## 3. Simulare una sessione su carta

Aprire [report.it.html](report.it.html) dopo averlo scaricato. Nella sezione 02 selezionare una sessione e confrontarla con [order.csv](order.csv). Le etichette sono sintetiche. La prima coppia di SYN-01 riguarda la posa C2, prima SmolVLA e poi ACT. Per ciascuna delle otto posizioni in programma verificare se i documenti disponibili permetterebbero di rispondere a queste domande.

- Quale identificativo del registro ufficiale collegherebbe il tentativo alla posa e al suo ordine?
- Quale prova documenterebbe il ripristino prima del tentativo?
- Quale osservazione distinguerebbe movimento, mancata partenza e stato ignoto?
- Chi potrebbe verificare il rilascio nel bersaglio entro il termine concordato?
- Dove rimarrebbero un intervento, la sua causa, l’esito e il riferimento alla traccia?

Ripetere la verifica ipotizzando un’interruzione al tentativo 27. I primi 27 tentativi restano registrati, l’ultimo è un fallimento osservato. Rimangono 13 coppie complete e 13 tentativi mai eseguiti. Se invece manca solo una riga, l’esecuzione va accertata separatamente.

## 4. Stimare il tempo senza contarlo due volte

| Voce | Ipotesi per il calcolo | Dato da reperire o misurare in futuro |
| --- | ---: | --- |
| Preparazione | 12 min a sessione | Includere il primo caricamento |
| Tentativo | 3 min con ripristino | Separare esecuzione e ripristino nel rilievo |
| Cambio di policy | 1 min aggiuntivo | Contare solo il tempo che non coincide con altre attività |
| Revisione | 5 min a sessione | Distinguere il tempo del revisore dall’occupazione del banco |

L’esempio di 01C richiede 208 minuti di banco e 25 minuti di revisione. Nel quaderno si possono modificare tutti i valori. Il tempo previsto per un tentativo non stabilisce il limite per dichiararne il successo. I 15 secondi del vecchio episodio non sono una scadenza sperimentale.

## 5. Restituire un esito verificabile

Riportare separatamente i materiali recuperati, le lacune e il riferimento alla versione verificata. Specificare se i tempi sono ipotetici oppure misurati. Evidenziare le eventuali condizioni condivise tra sessioni. Prima di considerare un’attività fisica restano in capo al laboratorio le procedure supervisionate di sicurezza, interruzione e recupero previste dal [protocollo OpenRGD](https://openrgd.org/lerobot/so101-evaluation).

Una futura prova pilota potrà portare a una revisione del progetto solo dopo aver riconciliato tutte le assegnazioni, le coppie, gli incidenti, i tempi e la provenienza. La decisione sull’eventuale studio confermativo rimane separata.
