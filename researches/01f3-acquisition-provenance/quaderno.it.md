# Che cosa significa uno scarto di tre campioni?

[Studio 01F.3](README.md) · 24/12/2026 · Esempi sintetici, zero prove fisiche

## Come si forma una riga

Nel percorso SO-101 esaminato, il programma legge prima le posizioni del follower, poi quelle del leader. Prepara il comando, lo invia e aggiunge una riga. L’osservazione della stessa riga era già disponibile prima dell’invio. Il primo ciclo ordinario in cui potremmo vedere un effetto di quel comando è il successivo.

La colonna delle azioni usa il valore proveniente dal processore del teleoperatore. L’uscita del processore del robot e il valore restituito dal metodo di invio sono passaggi distinti. Nel controllo sintetico si assegnano intenzionalmente tre valori diversi. In tabella rimane il primo.

## Perché una pausa fra due righe può sparire

Il tempo trascorso regola la durata della registrazione. Il tempo nella riga deriva dall’indice diviso per la frequenza nominale. Due sequenze che durano tempi diversi possono avere le stesse etichette temporali. Anche una corrispondenza perfetta con la griglia lascia aperto il momento effettivo in cui i dispositivi hanno acquisito il dato.

## Tre spiegazioni che un singolo massimo non distingue

Una coda di due cicli prima dell’aggiornamento e una dopo l’aggiornamento danno le stesse righe nei nostri due esempi, pur avendo valori interni diversi. Una terza costruzione aggiorna subito il valore di un terzo della differenza residua, senza alcuna coda. Con un ingresso graduale il massimo è a +3. Passando a un gradino, il massimo si sposta a +1. In entrambi i casi la prima variazione è già visibile alla lettura successiva.

Questo esempio suggerisce di distinguere la prima risposta osservabile dalla somiglianza complessiva delle traiettorie. Il guadagno di un terzo serve a costruire un controesempio. Nessun parametro è stato stimato sul robot.

## Come leggere la prova

La [tabella](synthetic.csv) contiene otto combinazioni di ingresso e risposta. Per ciascuna si confrontano gli stessi 423 incrementi di azione con lo stato a 25 scarti di indice. La [prova opzionale](README.md#reproduction) usa corpi di funzioni verificati di due revisioni LeRobot e dieci file Parquet temporanei. Mantiene fittizi i dispositivi, l’orologio e le operazioni estranee alla verifica.

Per attribuire uno scarto a un componente servirebbero una traccia con tempi di lettura e invio, l’identità della versione in esecuzione e un riscontro indipendente dell’applicazione. Le etichette dei dati originali restano invariate.
