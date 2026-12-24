# Come leggere il confronto fra le quattro risposte

[Metodo e risultati sintetici](README.md) · VLA-POLICIES-01F.4 · 24/12/2026

Il picco della correlazione indica lo scarto che fa assomigliare di più due sequenze di variazioni. Per verificare quale modello riproduce meglio il movimento si confronta invece la grandezza degli errori. I quattro esempi costruiti per le famiglie D, G, DG e Q danno tutti un picco a +3. Ciascuno ha un modello diverso che minimizza l’errore sui blocchi successivi.

## Cosa calcola il programma

D ripete l’azione con uno scarto intero. G recupera una frazione della distanza residua a ogni aggiornamento. DG aggiunge a G uno o più cicli di attesa. Q arrotonda l’uscita di G, mantenendo continuo il valore interno. In ogni modello si assume che l’azione iniziale fosse già mantenuta prima della registrazione e che lo stato fosse assestato. Le differenze di posizione hanno per ipotesi la stessa scala numerica.

La simulazione parte dal primo stato. In seguito legge soltanto le azioni precedenti alla posizione da prevedere. Il controllo usa un solo episodio, sei canali, 448 righe ordinate e 447 variazioni. Per rotazione del polso e pinza riporta solo il numero dei cambiamenti. Non modifica i campioni e non misura il tempo dei motori.

## Lettura del JSON privato

| Campo | Interpretazione |
| --- | --- |
| `changes` | Conteggio degli incrementi diversi da zero per azione e stato, nell’ordine indicato. |
| `full` | Parametri scelti sulle 447 variazioni. `lag` comprende il ciclo tra invio e prima lettura utile. `alpha` è la frazione di aggiornamento. `pos_mae_pct` misura lo scarto medio assoluto di posizione in percentuale dell’escursione dello stato. |
| `rel` | Norma degli errori sugli incrementi divisa per la norma degli incrementi osservati. Zero indica corrispondenza esatta. Un valore di uno equivale all’errore di una previsione sempre ferma. |
| `rel_by_lag` | Errori per ciascuno scarto crescente da 1 a 12 per D e da 2 a 12 per DG. Per DG si usa l’α migliore per quello scarto. |
| `forward` | Confronto sui blocchi successivi di 16 intervalli. I parametri sono scelti solo sul passato di ogni blocco. Leggere insieme copertura, blocchi con movimento e frazione dell’energia osservata. |
| `guard12` | Ripetizione lasciando 12 incrementi fra scelta dei parametri e blocco valutato. La copertura può cambiare. |
| `omit_score_block` | Numero di primi posti togliendo a turno un blocco dal punteggio. Ordine D, G, DG, Q, parità, indefinito. I parametri già usati restano fermi. |
| `events` | Dopo 12 intervalli fermi per entrambe le serie e con stato ancora fermo, conta la prima variazione di stato a 1, 2, 3, 4–12 passi oppure assente. `isolated` richiede anche nessun altro cambio d’azione nei 12 passi successivi. `opposite` conta i primi movimenti di segno opposto tra tutti i casi quieti. |
| `corr_peak_positive` e `corr_at_3` | Ripetizione del controllo su 423 coppie, limitato agli scarti da +1 a +12. |
| `discordant_at_3` | Casi in cui varia una sola delle due serie a +3. |
| `G_zero_conflicts` | Casi in cui G richiederebbe una variazione successiva diversa da zero e lo stato rimane fermo. |
| `lattice_max_fraction` | Massima distanza dalla griglia ancorata allo stato iniziale in frazioni del passo ipotizzato. |
| `Q_at_G_alpha` | Errori a parità di α scelto per G, con fasi di arrotondamento −0,25, 0 e +0,25 del passo. |

Un primo posto su un solo blocco attivo, un cambio di vincitore o punteggi ravvicinati lasciano aperta la distinzione. Un risultato `null` segnala che manca una base di confronto. L’assenza di eventi isolati lascia indeterminato l’inizio della risposta osservabile.

## Generazione e uso locale facoltativo

Con sorgenti fidati, dalla radice della repository si può generare il programma in una cartella di lavoro vuota. Il primo comando crea il file e rifiuta di sovrascriverne uno esistente.

```sh
(set -C && python3 -I -B -S researches/01f4-response-dynamics/pack.py > SO101-01F4.py)
(conda activate lerobot && python -I -B -S SO101-01F4.py)
```

Chi dispone già del programma esegue soltanto il secondo comando nella cartella che lo contiene. Usare Linux, un ambiente con PyArrow già presente e la cache fidata prevista dal [lettore 01F.2](../01f2-offline-trajectories/operator.it.md). Tenere il robot spento e i file stabili.

Il programma controlla descrittore, indice dell’episodio e dati selezionati. Verifica una seconda volta i file e restituisce un solo JSON aggregato a uso interno. Non apre porte del robot e non effettua connessioni di rete. Una lettura può aggiornare i tempi di accesso del filesystem. Le impronte interne verificano la stabilità durante la lettura, senza attestare l’origine storica. In caso di `withheld` il confronto resta sospeso. Non pubblicare risultati privati o file locali.
