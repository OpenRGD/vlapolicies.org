# Come leggere i residui del modello condiviso

[Studio 01F.6](README.md) · 29 dicembre 2026 · [Risultati sintetici](synthetic.csv)

La domanda è se gli errori successivi si assomiglino e se i movimenti registrati permettano di distinguere due risposte simili. Un residuo positivo indica che l’incremento previsto supera quello registrato. Se il movimento ha segno negativo, il significato va letto tenendo conto di quel segno.

## Due controlli prima di interpretare i dati

Nell’esempio sintetico in cui la risposta è esatta, un disturbo aggiunto ai livelli produce una correlazione di −0,526 fra errori consecutivi. I due incrementi usano uno stesso livello con segno opposto. Una deriva costante entro ogni blocco, che cambia verso da un blocco all’altro, porta invece la correlazione a +0,879. Togliendo la media interna ai blocchi, la sola deriva lascia varianza nulla. Per questo la correlazione diventa indefinita.

Nella seconda prova riordiniamo gli stessi 447 incrementi. Con una sola inversione, due modelli vicini si distinguono soprattutto in due blocchi. Con 248 inversioni servono 25 blocchi per raccogliere il 90% della differenza quadratica. L’ordine temporale conta anche a parità di percorso e di numero di cambiamenti. Questi esempi non descrivono un’acquisizione fisica.

## Esecuzione privata

Chi possiede il file autonomo già assemblato può eseguirlo nella cartella in cui lo ha salvato. Usare Linux, una cache locale fidata e ferma e un ambiente con PyArrow già disponibile. Lasciare il robot spento.

```sh
(conda activate lerobot && python -I -B -S SO101-01F6.py)
```

Per riprodurre l’assemblaggio con la sola coppia sintetica di esempio, eseguire dalla radice dell’archivio in una destinazione nuova.

```sh
python3 -I -B -S researches/01f6-residual-coverage/pack.py --reference 3 0.5 > esempio-01F6.py
```

La coppia di esempio vale solo per i controlli costruiti. Il programma autonomo usa i parametri indicati in fase di assemblaggio. Non accetta argomenti. Riutilizza il lettore di [01F.5](../01f5-shared-dynamics/quaderno.it.md) per i metadati, l’indice di episodio e il Parquet dei dati. Non apre canali hardware o di rete. Una seconda lettura controlla che i tre contenuti siano rimasti stabili. Non dimostra l’origine storica dei file. Il sistema può aggiornare i tempi di accesso.

Il JSON privato riporta `compared` al termine dei calcoli, oppure `withheld` e il motivo della sospensione. Un valore `null` indica un risultato indefinito. Il riferimento resta retrospettivo. Nessuna classifica, traslazione dei dati o decisione su una policy. Mantenere separati i dati e i risultati locali dalla tabella sintetica pubblica.

## Dizionario del JSON

I quattro assi seguono `joint_order`. L’indice i indica l’intervallo dalla riga i alla riga i+1, con i da 0 a 446. La scala q = 360/4095 serve al confronto numerico. RMS indica la radice della media dei quadrati. SSE indica la somma dei quadrati dei residui.

| Campo | Valori in ordine |
| --- | --- |
| `reference_d_alpha` | Ritardo intero d in indici e coefficiente α. La coppia rimane fissa. |
| `support_only` | Cambiamenti di azione e di stato per rotazione del polso e pinza. |
| `concurrency` | Per azione, stato e azione di modulo superiore a 4q, istogramma da zero a quattro assi variati e conteggio dei cambiamenti su un solo asse per giunto. |
| `fixed_cross` | Indici dei due giunti da zero, correlazione simultanea sui 447 residui, numero di intervalli recenti per entrambi e correlazione su tale sottoinsieme. |
| `coverage.u` e `coverage.s` | Incrementi positivi, negativi, inversioni ignorando gli zeri, quota negativa del percorso, percorso al quadrato diviso per la somma dei quadrati degli incrementi, quota massima in un blocco e minimo numero di blocchi che copre il 90% di quella somma. |
| `large_pm` e `near_cut` | Per 2q, 4q e 8q, conteggi oltre la soglia per segno positivo e negativo. Il secondo campo conta le variazioni di modulo entro 0,001q dalla soglia, su entrambi i lati. |
| `quiet_isolated` | Avvii dopo 12 intervalli senza cambiamenti di azione o stato e stato fermo anche nell’intervallo corrente. Il secondo numero conta quelli senza ulteriori variazioni di azione nei 12 intervalli successivi. Servono entrambe le finestre complete. |
| `fixed.rel` e `fixed.rms_q` | Radice del rapporto fra SSE e somma dei quadrati degli incrementi di stato, poi RMS in q. Leggerli insieme quando lo stato cambia poco. |
| `bias_q`, `abs95_q`, `over_q` | Media con segno, 95° percentile del modulo in q e numero di moduli strettamente maggiori di q. |
| `sse_blocks` | Quota massima di SSE in un blocco e minimo numero di blocchi per il 90%. Per tutte le concentrazioni si usano il primo tratto di 15 intervalli e i 27 blocchi di 16 successivi. |
| `acf`, `corr_du` | Correlazioni di Pearson fra residui ai ritardi in `acf_lags` e del residuo con incrementi di azione precedenti ai ritardi in `input_lags`. Per gli ingressi si usano gli stessi 441 indici finali. |
| `r1_omit` e `I_r1_omit` | Numero di esclusioni con correlazione definita, minimo e massimo. Si esclude un blocco per volta dal calcolo, lasciando ferme le previsioni. |
| `rounded` | Errore relativo, RMS in q e correlazione a un passo arrotondando solo l’uscita simulata a multipli di q. |
| `phase` e `signed` | Per ogni classe, numero di intervalli, media con segno in q, RMS in q e quota della SSE totale del giunto. Le classi con segno suddividono solo i cambiamenti. |
| `recent_r1` e `changed_tail` | Coppie adiacenti recenti e correlazione. Separatamente, cambiamenti finali che entrerebbero nel modello oltre la fine dell’episodio. |
| `neighbors` | Per d−1/8 e d+1/8, RMS della differenza fra risposte a pari α, α più vicino fra 42 valori, RMS minimo, quota massima in un blocco e numero di blocchi per il 90% della differenza quadratica. Entrambi gli RMS sono in q. |
| `paired` | Numero di blocchi, quota della somma dei quadrati degli incrementi di stato e quota della SSE del riferimento. Per `fixed`, `I`, `F`, `I12` e `F12` seguono errore relativo, RMS in q, correlazione a un passo entro i blocchi e la stessa correlazione dopo aver centrato separatamente i due estremi delle coppie in ciascun blocco. |

## Lettura dei confronti

Il riferimento classifica il residuo i tramite l’incremento di azione i−d. Prima del primo cambiamento si usa la classe `before`. Seguono `change`, da 1 a 12 intervalli dall’ultimo cambiamento e le pause più lunghe. «Recente» include il cambiamento e i 12 intervalli successivi. Per il segno la soglia è 4q, inclusa nella classe piccola. In 01F.5 le bande di F usavano invece l’indice i−1.

Il confronto `paired` usa la stessa selezione di 01F.5 con almeno due assi idonei. Per I si ristima il ritardo intero, per F si ammettono frazioni di 1/8. Il suffisso 12 indica che la stima si ferma 12 intervalli prima del blocco. La simulazione continua, senza azzeramento. Ogni blocco di verifica fornisce 15 coppie consecutive. Il controllo di continuità con 01F.5 è `paired.F[2]` rispetto a `forward.shared_F_residuals`, asse per asse.

Se il segno di una correlazione dipende da un solo blocco, da pause o dall’arrotondamento, registrare questa dipendenza. Una correlazione persistente indica una struttura da approfondire. Anche quando più giunti mostrano lo stesso andamento, la registrazione non basta a distinguere una causa meccanica da una caratteristica dell’acquisizione.
