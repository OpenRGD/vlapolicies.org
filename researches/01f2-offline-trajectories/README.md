# What can one recorded episode tell us about motion?

[Research index](../) · **VLA-POLICIES-01F.2** · 23 December 2026 · [Quaderno in italiano](#quaderno-in-italiano)

**Historical Dataset Analysis & Offline Trajectory Characterization**

Two traces can start and end at the same positions, cover exactly the same distance and differ almost fourfold in peak speed on the nominal sampling grid. A second example shows that a correlation of 0.999687 between same-row increments can coexist with a deliberate one-frame shift.

These results come entirely from six **synthetic controls**. The private reader is designed for the single, non-visual SO-101 recording described in the [OpenRGD evidence register](https://github.com/OpenRGD/openrgd.org/blob/6d8ad97207d182f36dda8f9a6d361c3ce07adbcc/data/research/so101/evidence.json). This archive contains zero physical trials, no lab rows, local results, local digests or calibration files. The [01F pilot inputs](../01f-pilot-readiness/readiness.csv) stay open. SO101-X103 has no policy outcome here.

## What the controls reveal

The [six examples](examples.py) occupy the columns of one deliberately constructed table. Joint names serve as column labels. No example describes the behavior of that anatomical joint. Each channel has 448 samples over 447 intervals at a chosen nominal 30 Hz. The first five use the same action reference. The sixth is constant in both columns.

| Example | State construction | Diagnostic result |
| --- | --- | --- |
| Hold for four samples | Read the reference at the preceding multiple of four, including the current index | Both spans are 1 and both path lengths are 3. There are 339 unchanged intervals against 15 in the reference. The peak absolute nominal slopes are 1.559288 and 0.3905748 units/s. |
| Shift by one | Copy the preceding action and repeat the initial value at row zero | Increment correlation is 0.999687 at zero offset and 1 at +1. A high score alone does not establish synchronization. |
| Round to a grid | Round to the nearest multiple of 1/24 | 375 intervals have no change. Here discretization alone explains the plateaus. |
| Reverse | Subtract the action from 1 | At offset zero the increment correlation is −1. Equal distances do not establish matching directions. |
| Change scale | Multiply the action by 2 and add 10 | Shape discrepancy is below 10⁻¹⁴ even though the span doubles. Normalization discards units and offsets. |
| Constant | Both values stay at 0.5 | Both spans vanish. Shape discrepancy and correlation are undefined. |

[Full numerical table](synthetic.csv) · [Definitions, reuse and limits](method.md) · [Reader source](reader.py)

## Reproduce the study

Run the following from the repository root with Python 3.9 or later.

```sh
python3 -B -S researches/01f2-offline-trajectories/reproduce.py
```

The standard-library run checks the pinned [01F.1 reader](../01f1-local-evidence/audit.py), the portable build, all 12 CSV rows, the complete Italian notebook and 15 synthetic tests. On Linux with PyArrow already installed in the interpreter, add `--parquet` for 17 additional integration tests. They use temporary Parquet files. Neither run inspects an actual home directory.

```sh
python3 -B -S researches/01f2-offline-trajectories/reproduce.py --parquet
```

The full run ends with `SYNTHETIC ONLY | tests=32 | physical trials=0 | policy choice withheld`. The checked implementation was exercised on Linux using Python 3.12 and PyArrow 25.0.1, with and without Python optimization. These checks cover arithmetic and file selection. An independent research review remains open.

## Quaderno in italiano

Scaricare [report.it.html](report.it.html) e aprirlo nel browser, anche senza rete. Le sei schede contengono esempi sintetici. Per vedere come una sequenza a gradini cambia la stima della velocità, partire da `shoulder_pan`, scegliere **Velocità** e poi **Dettaglio ±24**. Il cursore seleziona il campione. La [scheda operativa](operator.it.md) spiega come analizzare i file privati separatamente.

## Relation to the pilot

The purpose is to identify which measurements a later comparison needs. Movement of stored numbers cannot establish motor onset. Action values alone cannot establish what a controller applied. The study leaves physical tracking, latency, calibration, physical smoothness, success and policy choice unresolved. No connection to a robot, simulation run, policy inference or training is needed.

ChatGPT assisted with research, implementation, synthetic calculations, testing and documentation. No third-party model, lab archive or private observation is redistributed.

[Previous study · Local evidence recovery](../01f1-local-evidence/)
