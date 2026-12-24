# Vox Cambridge Reverb — Part 9: Transformers & Magnetic Components

> Reconstructed document — see `PROVENANCE.md`. Corrected in December 2026. The figures come from the makers' data and
> from the simulations; the parts of the original amplifier have not been measured yet.

## Power transformer T1

> **Before you touch the old one:** pull the plug, empty the big filter capacitor, measure below 1 V. The three steps are
> at the top of [docs/03](03-wiring-harness.md#every-time-before-you-touch-anything-inside). Give it mains voltage only as
> described there: when the new mains side is finished, through the fuse and a series lamp, the secondary leads in a
> terminal strip, nothing else connected.

The board needs a secondary with a **centre tap**: 24 to 25 V AC from each end to the tap, without load at 120 V mains.
More than 26 V is too much: the 50 V capacitors lose their reserve.

One winding of 24 V without a tap works too, with the wire link `JP_BR`. **With a tap this link stays open**: together they
short the transformer through the bridge (errata #26). A winding of 48 V without a tap cannot be used. Which lead goes to
which pad: [docs/03](03-wiring-harness.md#transformer-and-jp_br-errata-26).

**Test the original first.** It fed an 18 W amplifier at the same supply voltage, so it is big enough if it is sound and
made for your mains voltage. Windings and insulation before you order, the voltage when the new mains side is finished:
[docs/03, "Transformer"](03-wiring-harness.md#transformer).

**If it fails: AnTek AS-0524** (`T1_NEW` on the parts list, $20 at antekinc.com), a 50 VA toroid. From its data sheet
(`datasheets/AS-0524_AnTek.pdf`):

| | |
|---|---|
| Primary | two windings of 115 V, RED and BLACK twice: in parallel for 120 V mains |
| Secondary | two windings of 24 V, GREEN and BLUE twice: in series, the joint is the centre tap |
| Voltage of each secondary at 120 V mains | 25.0 V without load, 23.0 V at 1.8 A, 21.9 V at 2.7 A (both in parallel) |
| Screen between primary and secondary | PURPLE, to the earth stud |
| Size | 3.95 in (100 mm) across, 1.5 in (38 mm) high, 2 lb (0.9 kg); leads 12 in (30 cm) |

Which lead goes where, and the test that finds a winding turned round: [docs/03](03-wiring-harness.md#transformer).
Another make will do if it has two secondaries of 24 V and at least 50 VA, and gives not more than 26 V per half without
load.

**With the original loudspeaker of 4 Ω the AS-0524 is fully loaded:** each half of its winding carries 1.1 A during a held note at full power
(rated 1.04 A), 1.5 A if you overdrive the amplifier all the time. Music has pauses, and a transformer of this size needs the better part of
an hour to get hot (estimate), so it will do. If you play very loud for hours, take the larger **AnTek AS-1224**: 100 VA, $30 at antekinc.com, the
same voltages (25.0 V without load, 23.2 V at 3.5 A, both windings in parallel) and the same wires. It is 4.1 in (104 mm) across, 1.9 in (48 mm)
high and weighs 3.5 lb (1.6 kg).

**Mounting it:** rubber pad, transformer, rubber pad, holding disk, bolt; all of that comes with it. Tighten the bolt
until the transformer no longer turns by hand.

- **The bolt may touch metal at one end only.** If its upper end also touches the lid or a bracket, bolt and chassis
  close a loop through the hole of the core: a short-circuited turn. The transformer then gets very hot.
- Put it at the end of the chassis away from the input jacks, the reverb tank and the MRB inductor.

## Eliminated audio transformers

- **Driver transformer T2** — eliminated; the LM1875 needs no phase splitter.
- **Reverb transformer T3** — eliminated; a TL072 drives the coil of the tank directly, through `R_drv3` (1 kΩ).

There is no output transformer either: the loudspeaker is connected through `C_out`.

## Reverb tank

It must have the **high-impedance input coil, type F: about 200 Ω with an ohmmeter.** (The "1475 Ω" of the
catalogues is the impedance of that coil at 1 kHz.) The part is the **Accutronics / Belton 4FB2A1C**, `REV1_NEW` on
the parts list.

**Measure the old one**, core to shell of its INPUT socket, cable off:

| Ohmmeter | |
|---|---|
| about 200 Ω | right: keep it |
| anything from under 1 Ω to about 60 Ω | another type, made for a transformer or a power stage. Next to no reverb: buy the 4FB2A1C |
| open | the coil or its wire is broken |

The original was driven through a transformer (T3), so expect a low-impedance one. 8 Ω tanks such as the 4AB3C1B do
not work here.

The last letter of the type says how the tank is meant to be mounted: A flat, open side up; B flat, open side down; C
upright, sockets up; D upright, sockets down. Look how yours sits before you order. 4FB2A1A, B, C and D are the same
electrically.

Input and output are joined to the metal of this tank. That is why the input screen has its own path through `R_tg`:
[docs/03, rule 6](03-wiring-harness.md#ground-loops--eight-wiring-rules).

## MRB inductor

- **The original**, about 1 H, is good if it reads 50 to 100 Ω. An open one is dead. (The amplifier works without it; only the MRB button does nothing.)
- **The replacement:** two Dunlop FL-02R wah inductors (red Fasel, `L1_NEW`) in series. Each has 563 mH and 17.5 Ω, so
  together 1.13 H and 35 Ω; those are right although they read less than the original. The boost is then
  [13.7 dB](../spice/results/ac_mrb.txt "fasel_pair ... pressed - open: best=") at [581 Hz](../spice/results/ac_mrb.txt "fasel_pair ... pressed - open: ... dB at") instead of
  [13.4 dB](../spice/results/ac_mrb.txt "smd ... pressed - open: ... best=") at [617 Hz](../spice/results/ac_mrb.txt "smd ... pressed - open: ... dB at").
- **Mounting:** neither fits into the two holes of `L1`. Put the inductor beside the board, the Fasels on a scrap of
  perfboard, away from the transformer, with two short twisted wires to the pads of `L1`.

The tuning capacitor is made for 1 H: 66 nF on the SMD board (`C_mrb_600`, `C_mrb_600b`, `C_mrb_600c`, 22 nF each), 68 nF
on the THT board (`C_mrb_600`). What the MRB does to the sound: [docs/01, section 6](01-modernization-guide.md).
