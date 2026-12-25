# Class-A power amp — "what it wanted to be" (exploration)

> **An exploration, not a plan.** Neither board has a place for the extra parts or for their heat.
> The sheet is not a drop-in replacement for the power amplifier. Nothing of it has been built or measured.

The idea comes from the Vox AC15, which is known as a Class-A amplifier. In Class A, current flows through the output stage all the time, whether a note sounds or not.
An ordinary output stage (Class AB) hands the signal from one transistor to another at every zero crossing. That can leave a small notch, the crossover distortion. In Class A there is no such handover.

## What the simulation shows, and what it does not

`spice/tran_classa_output.cir` plays 0.5 W into 8 ohm with two bare transistors:

| Bare output stage | Current at rest | Heat at rest | Distortion |
|---|---:|---:|---:|
| Class AB | 0.006 A | 0.2 W | [1.05 %](../spice/results/tran_classa_output.txt "stage=class_ab ... distortion=") |
| Class A | 0.47 A | 15.9 W | 0.0005 % |
| Class AB plus a 0.5 A current sink, as on the sheet | 0.50 A | 16.6 W | [0.18 %](../spice/results/tran_classa_output.txt "stage=sink_0.5a ... distortion=") |

This only illustrates the principle. The two transistors have no feedback around them. **The LM1875 has a great deal of it**, and its data sheet gives 0.015 % of distortion at 20 W, in ordinary Class AB.
Added to the simulated LM1875, the sink changes next to nothing: 0.015 % instead of 0.021 % at 1 W, 0.021 % instead of 0.023 % at 6 W. The preamp in front of it makes 0.5 % with a loud guitar (0.1 V peak).
So nothing here promises a better sound. Only a comparison by ear could show one.

## What it would cost

The whole amplifier with the sink added, 120 V mains, transformer AS-0524. It was simulated once for this note, before errata #66, and is not in
`spice/results/`. The boards give 9.0 W now.

| | With the sink | As on the boards |
|---|---:|---:|
| Heat at rest | 16 W: LM1875 8.5, `U_ccs` 6.7, `R_set` 0.6 | 2 W |
| Clean output into 8 ohm | 8.3 W | 9.4 W |
| Current in each half of the transformer's winding (rated 1.04 A), at rest | 0.75 A | 0.16 A |
| ... at full output | 1.02 A | 0.76 A |
| Hum at the loudspeaker, at rest | 0.05 to 0.08 mV (calculated) | 0.013 mV |

And it is Class A only up to about 1 W into 8 ohm. Above that the stage works in Class AB as before.

## What the sheet contains

`kicad/power_amp_classa.kicad_sch` is a schematic of its own. It has the LM1875 stage of the boards with its mute and the star point, 33 parts with the same values and connections, because the same code draws both. Four parts are extra:

| Ref | Part | Purpose |
|---|---|---|
| `U_ccs` | a second LM317T | draws 0.5 A from `PA_OUT` to `PGND`, all the time |
| `R_set` | 2.5 Ω, 2 W | sets that current: 1.25 V / 2.5 Ω. The nearest part you can buy is 2.4 Ω, which gives 0.52 A |
| `J_PAIN` | connector | stands for the output of `IC2-B`, where the signal comes from |
| `J_SUP` | connector | stands for the supply page: `VREG_IN` for the bias, `AC1` (one end of the winding) for the mute's mains detector |

KiCad's rule check finds no errors in it. Its extra parts are on no parts list. To write the sheet again:

    python3 kicad/gen/gen_classa.py

## If somebody tries it anyway

- **Insulate the tab of `U_ccs`.** The tab of an LM317 is its output. It is live, 1.25 V above power ground, and needs an insulating kit of its own (pad and shoulder washer). Before the first power-up an ohmmeter must show no connection between tab and heatsink. Bolted bare to grounded metal it shorts `R_set`, and the sink then draws 1.5 A or more.
- **Heatsinks:** one of 1.5 K/W or better for both chips, or one of 2.5 K/W for the LM1875 and one of 3 K/W for `U_ccs`. Both ways the chips stay below 110 °C (calculated for air of 40 °C and 132 V mains). The heatsink on the boards' parts list just does for both if its fins are painted black: it then has about 1.4 K/W with that much heat on it, less than for the LM1875 alone, because a hotter heatsink gives off more for each degree.
- **Ground:** the sink returns to power ground, `PGND`, never to signal ground.
- **Transformer:** the AS-0524 has nothing left at full output, and is over its rating at 132 V mains. Take a larger one with the same voltage.
