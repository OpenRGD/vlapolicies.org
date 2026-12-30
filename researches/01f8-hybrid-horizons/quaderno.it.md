# Quanto dura il vantaggio dell’ultimo residuo?

**VLA-POLICIES-01F.8 · 30 dicembre 2026 · Esperimenti sintetici**

[Metodo e formule](README.md) · [Tabella completa](synthetic.csv) · [Codice dei modelli](horizons.py) · [Prove riproducibili](reproduce.py)

La [01F.7](../01f7-residual-predictability/quaderno.it.md) ha confrontato le previsioni del prossimo incremento. Qui separiamo due decisioni. Quanti passi vogliamo prevedere dopo l’ultima osservazione? Ogni quanti passi forniamo un nuovo stato a chi prevede sempre il passo successivo?

## Tre letture della stessa sequenza

Nel caso sintetico ibrido la risposta dipende dalla direzione e dall’ampiezza dei cambi. Un disturbo persiste fra campioni vicini. La tabella mostra l’errore relativo del modello che usa entrambi i meccanismi. Più basso è il valore, migliore è la previsione.

| Passi | Incremento con ultimo comando mantenuto | Incremento con comandi futuri disponibili | Un passo avanti con aggiornamento ogni k passi |
| ---: | ---: | ---: | ---: |
| 1 | 0,1359 | 0,1359 | 0,1359 |
| 2 | 0,1660 | 0,1660 | 0,1571 |
| 3 | 0,1790 | 0,1790 | 0,1695 |
| 5 | 0,9787 | 0,1911 | 0,1823 |
| 8 | 0,9998 | 0,1955 | 0,1900 |
| 12 | 1,0000 | 0,1977 | 0,1940 |

A dodici passi, prevedere l’incremento finale con l’ultimo comando mantenuto dà quasi lo stesso errore che prevedere zero. Con la sequenza futura dei comandi disponibile, il modello descrive ancora bene la risposta. La disponibilità degli ingressi futuri cambia la domanda sperimentale.

Abbiamo imposto un ritardo di tre passi nel generatore. Fino al terzo passo gli ingressi necessari sono quindi già noti. Il punto in cui le due colonne si separano dipende da questa scelta. Il tempo fisico di risposta di un robot resta da misurare.

## Come leggere i quattro modelli

- **I** è una risposta del primo ordine con ritardo intero.
- **AR** usa l’ultimo errore di I per correggere la previsione. La correzione si attenua con l’orizzonte.
- **DA** adatta il guadagno ai cambi piccoli e grandi nei due versi. In ogni fascia occorrono almeno 12 cambi per verso nella stima. Con copertura insufficiente si mantiene il guadagno di I.
- **DA_AR** stima una nuova correzione sui residui di DA. Una parità fra due modelli con gli stessi parametri attivi non dimostra l’equivalenza dei meccanismi.

Per ciascuno dei sei casi costruiamo quattro episodi distinti di 601 campioni. I primi due determinano i parametri. Gli altri due forniscono 565 origini a testa. A ogni inizio di episodio azzeriamo la memoria. Le finestre si sovrappongono, perciò l’unità sperimentale rimane l’episodio.

L’errore relativo è la radice del rapporto fra la somma degli errori al quadrato e la somma dei quadrati del segnale da prevedere. Con energia nulla il valore manca. Per la cadenza delle osservazioni calcoliamo prima la media degli errori quadratici sulle possibili fasi di aggiornamento.

## Riproduzione

Dalla cartella dello studio, con Python 3.9 o successivo, eseguire `python3 -I -B -S reproduce.py`. L’opzione `--csv` rigenera 144 righe di risultati. Le prove controllano fra l’altro che modificare i comandi futuri lasci invariata la previsione con comando mantenuto e che la correzione a cadenza ridotta legga solo i due estremi osservati.

I risultati riguardano il generatore. Restano aperti il comportamento su traiettorie fisiche, la provenienza delle latenze e la scelta della policy.
