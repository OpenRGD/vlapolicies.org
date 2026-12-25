# SO-101 · Parametri comuni e identificabilità

[Studio 01F.5](README.md) · [Tabella dei casi sintetici](synthetic.csv) · 25/12/2026

Il confronto riguarda la relazione tra azione registrata e stato osservato. Tutti gli indici sono riferiti alle righe. Un picco di correlazione, un ritardo d e il baricentro della risposta hanno significati diversi. Nessuno dei tre misura da solo il tempo fra comando fisico e movimento.

Nei controlli sintetici, due sistemi con parametri distinti producono le stesse osservazioni arrotondate quando ogni gradino di ingresso vale un solo passo della griglia. Il rango dei modelli va quindi letto insieme al numero di coppie quasi equivalenti, alla varietà del movimento e alla copertura dei blocchi.

## Uso locale facoltativo su Fedora

Robot spento. Usare un ambiente Linux fidato con Python 3.9 o successivo, PyArrow già disponibile e la cache locale prevista dal [lettore 01F.2](../01f2-offline-trajectories/operator.it.md). Mantenere fermi i file dell’episodio. Se il programma è già disponibile, eseguire soltanto il secondo comando dalla cartella in cui si trova. Il primo lo genera dalla radice della repository e rifiuta di sovrascrivere un file esistente.

```sh
(set -C && python3 -I -B -S researches/01f5-shared-dynamics/pack.py > SO101-01F5.py)
(conda activate lerobot && python -I -B -S SO101-01F5.py)
```

Il generatore accetta facoltativamente `--reference D ALPHA` con una coppia valida della griglia. In quel caso il programma include un confronto retrospettivo extra. L’eseguibile Python generato non accetta argomenti. La coppia facoltativa non partecipa alla selezione e alle classifiche.

Il programma controlla descrittore, indice dell’episodio e dati selezionati. Accetta un solo episodio di 448 righe, con etichette attese, indici coerenti, sei valori finiti per serie e tempi sulla griglia nominale in float32. Ricontrolla i tre file al termine. Non scrive sul dataset, non si collega alla rete e non importa LeRobot o driver. Come per ogni lettura, il filesystem può aggiornare i tempi di accesso. La rilettura verifica la stabilità durante il calcolo. L’origine storica rimane da accertare.

Il risultato è un unico JSON privato. `compared` segnala la fine del calcolo. `withheld` accompagna una causa di sospensione. Un punteggio `null` indica che manca un denominatore utilizzabile. Nessuno stato dell’analisi abilita hardware, pilot o scelta della policy. Conservare i risultati locali separati dalla tabella sintetica pubblica.

## Come leggere i risultati

L’ordine dei quattro giunti è in `joint_order`. Rotazione del polso e pinza restano in `support_only`. I conteggi delle variazioni seguono l’ordine azione, stato. Per ciascuna famiglia il programma prova una coppia per giunto e una comune. I punteggi più piccoli sono migliori.

| Campo | Interpretazione |
| --- | --- |
| `dg_01f4` | Replica di DG con d da 2 a 12 e criteri precedenti. Per ciascun giunto, la stima complessiva riporta d, α ed errore. Ogni verifica riporta numero di blocchi ed errore. |
| `fit447` | Risultati sui 447 incrementi. I e IQ usano ritardi interi da 1 a 12. F e FQ aggiungono frazioni di 1/8. Q arrotonda la sola osservazione. |
| `individual` e `shared` | Terne d, α, errore. La prima lista contiene quattro terne. La seconda riporta il modello condiviso ed il suo errore aggregato. `shared_rel` lo scompone per giunto. |
| `individual_macro` | Radice della media dei quattro errori relativi al quadrato. Ogni giunto pesa allo stesso modo. |
| `held_joint_rel` | Errore sul giunto escluso, con parametri stimati sugli altri tre per l’intero episodio. Questa verifica riguarda la trasferibilità fra giunti. |
| `near` | Prima il modello comune, poi i quattro individuali. Ogni riga riporta numero di coppie, minimo e massimo di d, di α e del baricentro teorico d + (1−α)/α. Tolleranza relativa 2% più 10⁻¹². Gli estremi descrivono proiezioni che possono avere lacune. |
| `phase_at_shared` | A parametri FQ comuni fissi, errore senza arrotondamento e con fasi −0,25, 0 e +0,25 del passo. |
| `profile447` | Per ogni intervallo [m,m+1], da m = 1 a 11, limite inferiore continuo e minimi di griglia F e FQ comuni. `integer_relaxed` usa α libero per giunto a ciascun intero. Sottrarre `rounding_cap` dal limite continuo e tagliare a zero per ottenere un limite prudente con arrotondamento a fase zero. |
| `paired_support` | Numero di blocchi di 16 intervalli con due, tre o quattro giunti idonei. Per ogni giunto, blocchi valutati, blocchi con variazioni di stato e quota dell’energia degli incrementi coperta. |
| `forward` e `guard12` | Identici giunti e blocchi di verifica. La scelta dei parametri usa solo il prefisso disponibile, con separazione rispettiva di 0 e 12 intervalli. Anche durante la separazione la simulazione prosegue con gli ingressi registrati. |
| `macro` e `per_joint` | Otto punteggi nell’ordine indicato da `model_order`. `all4_macro` usa soltanto i blocchi in cui i quattro giunti sono tutti idonei. |
| `omit_one_time_block` | Conteggio dei primi posti unici, nello stesso ordine, eliminando un blocco temporale alla volta dal punteggio. Le ultime due celle contano pareggi e risultati indefiniti. Le previsioni restano fisse. |
| `shared_picks` | Per F e FQ, numero di blocchi con ritardo comune non intero, estremi di d ed estremi di α selezionati sui prefissi. |
| `shared_F_residuals` | Correlazione a un passo dei residui entro i blocchi. Seguono cinque classi dell’ultimo incremento di azione disponibile, nell’ordine fermo, positivo piccolo, positivo grande, negativo piccolo e negativo grande. Piccolo significa modulo fino a quattro passi ipotetici. Ogni classe riporta numerosità, media con segno e valore quadratico medio in passi. |
| `retrospective_reference` | Eventuale confronto con una coppia fissata in precedenza, con e senza arrotondamento. La coppia potrebbe dipendere dalla visione dell’intero episodio. Rimane esclusa dalle classifiche. |

Confrontare prima gli otto punteggi `forward` e poi `guard12`, leggendo la copertura. Verificare anche la sensibilità alle esclusioni. A parità di prestazione, un insieme ampio di parametri quasi equivalenti rende debole l’interpretazione della singola coppia selezionata. Uno scarto tra giunti può dipendere dagli ingressi disponibili. Una sola traiettoria non permette di concludere che le dinamiche meccaniche coincidano o differiscano.
