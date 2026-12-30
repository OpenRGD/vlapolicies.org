# Il residuo precedente aiuta a prevedere il prossimo incremento?

[Studio 01F.7](README.md) · 30 dicembre 2026 · [Risultati sintetici](synthetic.csv)

Un residuo positivo indica che l’incremento previsto supera quello registrato. Nella verifica principale l’ultimo stato osservato è disponibile solo per la correzione AR. Gli altri modelli continuano a ricevere le azioni passate e simulano lo stato a partire dall’inizio. Per distinguere l’effetto delle nuove osservazioni si calcola anche AR senza aggiornamenti.

## Esecuzione privata

Chi possiede il programma autonomo può eseguirlo direttamente nella cartella in cui lo ha salvato. Usare Linux, una cache locale fidata e ferma e un ambiente con PyArrow già installato. Lasciare il robot spento.

```sh
(conda activate lerobot && python -I -B -S SO101-01F7.py)
```

Per ottenere lo stesso file dall’archivio, usare una destinazione nuova ed eseguire dalla radice della repo.

```sh
python3 -I -B -S researches/01f7-residual-predictability/pack.py > SO101-01F7.py
```

Il lettore di [01F.6](../01f6-residual-coverage/quaderno.it.md) controlla i tre file selezionati e la loro stabilità alla rilettura. Il programma non usa la rete o le porte del robot. Le letture possono aggiornare i tempi di accesso. Il risultato è un unico JSON privato. `compared` indica il completamento del calcolo, `withheld` riporta una causa di sospensione. Un valore `null` indica un risultato non definito. Tenere separati i dati locali e i controlli sintetici.

## Interpretazione

| Modello | Parametri stimati sul passato | Informazioni durante il blocco |
| --- | --- | --- |
| I | Ritardo intero e coefficiente comuni ai giunti idonei | Azioni passate |
| AR | I e un coefficiente autoregressivo per giunto | Azioni passate e ultimo residuo osservato di I |
| S2 | Ritardo intero, guadagno e coefficiente del secondo ordine comuni | Azioni passate e due livelli simulati |
| DA | Ritardo di I e guadagni locali per segno e ampiezza ove ammessi | Azioni passate e ultimo livello simulato |

1. Leggere prima `guard12`. La stima si ferma 12 intervalli prima di ogni blocco di verifica da 16. In `forward` si ferma subito prima del blocco. Le due valutazioni usano gli stessi giunti e gli stessi blocchi di 01F.5 e 01F.6.
2. Confrontare I con AR e `AR_no_updates`. AR aggiorna il residuo anche durante i 12 intervalli di separazione, con i parametri fermi. Il controllo senza aggiornamenti proietta l’ultimo residuo del prefisso applicando ripetutamente il coefficiente stimato. Un vantaggio solo con aggiornamenti richiede nuove osservazioni dello stato.
3. Confrontare I con S2 e DA usando le stesse azioni. S2 include I quando il termine del secondo ordine è nullo. DA distingue le variazioni di azione fino a 4q e oltre 4q. Una classe di ampiezza si abilita solo se il prefisso ha almeno 12 variazioni per segno già entrate nel modello. Negli altri casi si usa il guadagno di I. Una parità in assenza di copertura lascia la direzione mancante senza verifica.
4. Controllare i singoli giunti, i cambiamenti e la sensibilità alle esclusioni. Un risultato sostenuto da un solo blocco resta fragile. `full447` ristima i quattro modelli su tutti gli incrementi. Serve per descrivere e controllare il calcolo. Non dimostra la capacità di prevedere campioni successivi.

## Dizionario del JSON

La scala ipotetica q = 360/4095 serve al confronto numerico. Un incremento i va dalla riga i alla riga i+1. Gli ordini dei modelli, dei miglioramenti e dei giunti sono indicati da `model_order`, `gain_order` e `joint_order`.

| Campo | Valori in ordine |
| --- | --- |
| `changes_action_state` e `support_only` | Cambiamenti di azione e stato. Per rotazione del polso e pinza si riportano solo i conteggi. |
| `pool_size_2_3_4` | Numero di blocchi temporali con almeno due giunti ammessi, distinto per gruppi di due, tre e quattro. |
| `macro` | Radice della media dei quattro errori relativi al quadrato. Ogni giunto pesa allo stesso modo. Il valore più basso indica l’errore minore. |
| `gain_pct` | Riduzione percentuale dell’errore rispetto a I per AR, S2 e DA. Positivo indica miglioramento. Una base quasi nulla può produrre percentuali ingannevoli. |
| `AR_no_updates` | A livello complessivo, errore macro e miglioramento percentuale senza nuovi stati dopo la stima. Per giunto, solo errore relativo. |
| `omit_gain_pct` | Per ognuno dei tre confronti, esclusioni definite, minimo, massimo e numero di miglioramenti positivi, togliendo un blocco temporale alla volta con previsioni ferme. Non è un intervallo di confidenza. |
| `S2_nonzero_blocks` | Blocchi dove S2 sceglie un secondo coefficiente diverso da zero. |
| `per_joint` | Contiene i campi seguenti separati per asse. |
| `n` e `state_fraction` | Intervalli valutati e quota della somma degli incrementi di stato al quadrato rispetto all’intero episodio. |
| `rel`, `rms_q` e `r1` | Per ogni modello, radice del rapporto fra somma degli errori al quadrato e somma degli incrementi di stato al quadrato, RMS in q e correlazione a un passo. La verifica usa 15 coppie interne per blocco, senza unire blocchi diversi. |
| `changes` | Numero di intervalli su cui entra un cambiamento dell’azione al ritardo di I. Seguono i quattro RMS in q sugli stessi intervalli. |
| `DA_supported` | Come `changes`, limitato alle ampiezze con entrambe le direzioni ammesse in stima. Zero indica assenza di confronto diretto su quelle variazioni. |
| `DA_active` | Numero di blocchi in cui il prefisso ammette la classe piccola e quella grande. Può esserci un blocco abilitato senza cambi della classe durante la verifica. |
| `rho_range` | Valori minimo e massimo del coefficiente autoregressivo fra i blocchi di un giunto. |
| `full447.I` e `full447.S2` | Ritardo e guadagno del modello comune, con il coefficiente aggiuntivo per S2. |
| `rho` e `DA_gains` | Nella sola stima completa, coefficiente AR e guadagni di DA per positivo piccolo, positivo grande, negativo piccolo e negativo grande. |

Per controllare la continuità con 01F.6 confrontare i primi valori di `rel`, `rms_q` e `r1` nelle due verifiche con i primi tre valori di `paired.I12` e `paired.I`. I parametri sono stimati di nuovo su ciascun prefisso. Il riferimento completo non entra nelle scelte per le finestre successive.

Autocorrelazione, differenze tra modelli e miglioramenti a un passo non stabiliscono l’origine dell’errore, la latenza fisica o l’idoneità di una policy. Tutta la verifica resta interna a un singolo episodio.
