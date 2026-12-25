# Vox Cambridge Reverb — Errata & Sanity Check

> Everything that was found wrong in this project, why, and what changed. The newest
> entries are at the end.
>
> Issues 1–8 are recovered nearly word for word. Issues 9–17 were written again on
> 2026-06-14 (see [`PROVENANCE.md`](PROVENANCE.md)). Everything from Issue 18 on was found
> later, in the design itself. Old entries keep their numbers and their figures: they are
> history. Where a later entry changed the answer, a line "→ changed by #n" stands under
> the heading.
>
> The circuit as it is now: the schematics and `kicad/gen/gen_kicad.py`. Its figures:
> `spice/results/` and `kicad/reports/`. **Nothing has been built or measured yet:** every
> figure here is calculated, simulated or from a data sheet.
>
> "The gate" in the newer entries is the project's check program,
> `python3 kicad/gen/verify.py`. It has nothing to do with the gate of a JFET.

## The ones that would have hurt

| What was wrong | What it would have done | Entry | Now |
|---|---|---|---|
| The guide allowed lifting the mains earth through a capacitor, and did not say that the wiring of the old line-reverse switch must come out | a fault in the insulation puts the strings at mains voltage, and no fuse opens | #45, #53 | the earth is never lifted; mains side and tests in [Part 3](03-wiring-harness.md) |
| Diodes numbered the wrong way round; centre tap and bridge both on ground | a short at the first power-up | #25, #26 | corrected on both boards |
| The LM1875 has its leads in two rows, its footprint had one | the power amplifier cannot be fitted | #44 | new footprint, chip at the edge of the board |
| Op-amp inputs left their range, and the LM1875's feedback capacitor charged too slowly | crackle on hard notes, and a bang in the loudspeaker: 28 V at every start, 25 V after a short power cut | #46, #50, #66 | half a volt from cold and after any power cut, 4 V in the worst case calculated |
| A short behind a resistor opened no fuse | a one-watt resistor at 10 W until somebody pulls the plug | #51 | resettable fuse F2, fusible `R_zobel` |
| The two clips of the fuse holder were too close together, and their bare metal lay on ground copper | the fuse does not fit in. A short in front of F1, which only the fuse in the mains lead can end | #65 | the right hole distance; no other copper under the clips |
| Both TO-220 tabs are live, and the texts contradicted each other | LM317 on the chassis: the +17 V rail is shorted. LM1875 on the chassis: a ground loop | #40, #54 | LM1875 insulated, LM317 stands free |
| The parts list named parts that do not fit, do not exist or are something else | a second order, or the wrong part in the right holes | #57 | every part has a checked number and size |

## Issue 1 — Part 1 referenced external FX-loop / headphone jacks
> → changed by #63: the boards have no effects loop. IN3 is a tap behind the volume control,
> usable as a line output.

The user keeps the original panel with no new holes. FX loop must be internal-only
(IN3 repurposing); headphone output removed; MRB internal-only.
**Severity:** MEDIUM. *(Folded into Part 1 §7.)*

## Issue 2 — Part 1 key-improvements list mentioned external features
> → changed by #63 (IN3 is a tap, not a loop) and #48 (nobody can see the rate LED blink).

Change to: internal FX-loop provision (IN3), on-board tremolo rate LED
(diagnostic, not panel), remove headphone output.
**Severity:** LOW.

## Issue 3 — Bridge rectifier naming (KBU4M vs KBP410G)
> → changed by #57: KBP410G only. The board has no holes for a KBU4M or for four single
> diodes.

Both are 4A/1000V; different packages (KBP410 inline 4-pin, KBU4M SIP 4-pin).
PCB footprint should accommodate both. Part 8 prefers KBP410G for availability.
**Severity:** LOW.

**Update (2026-09-06):** the board now carries a real, datasheet-derived
**KBP footprint** (`cambridge_reverb:Bridge_KBP_P3.81mm`, from Diodes DS39310
KBP404G–KBP410G: 3.81 mm pitch, 0.86 × 0.55 mm leads → 1.2 mm drill, 14.5 × 3.5 mm
body, pins **+ ~ ~ −** as marked). The schematic bridge symbol was renumbered to
that physical order (pin 1 = +, 2 = ~, 3 = ~, 4 = −) so pad and pin numbers agree.
One footprint **cannot** accommodate both parts: KBU is 5.08 mm pitch, and
overlapping the two hole patterns would put holes 1.27 mm apart (violates the
0.25 mm hole-to-hole rule). To build with a KBU4M instead, swap the `BRIDGE`
footprint in `kicad/gen/gen_kicad.py` for a 5.08 mm-pitch one and regenerate.

## Issue 4 — Part 2 listed 2N5457 TO-92 (discontinued) — HIGH
Through-hole 2N5457 is discontinued; the Mouser P/N would show no stock. Primary
options are MMBF5457 on adapter or J113; keep 2N5457 only "if you find genuine."
**Severity:** HIGH. *(Folded into Parts 1, 2, 8.)*

## Issue 5 — Part 1 listed TIP41C/TIP42C discrete output as an option
The rest of the suite assumes the LM1875 as the sole power amp. Clarify the
discrete stage is reference-only, not developed (no BOM/SPICE/wiring).
**Severity:** MEDIUM. *(Folded into Part 1 §3.)*

## Issue 6 — Part 1 mentioned LM13700 OTA tremolo modulator
No BOM/SPICE/wiring exists for it; LED/LDR (VTL5C1) is used throughout. Note as
an undocumented advanced alternative.
**Severity:** LOW.

## Issue 7 — Part 2 said 2200µF output cap was "only for discrete output" — HIGH
The LM1875 in single-supply mode ALSO requires the 2200µF output coupling cap.
Remove the qualifier.
**Severity:** HIGH. *(Folded into Part 2 BOM + Part 1 §3.)*

## Issue 8 — Part 1 §6 described MRB with a panel rotary switch
> → changed by #27 (the pedal switches the filter), #53 (the line-reverse switch carried
> mains), #63 (the filter makes the amplifier quieter, not louder) and #67 (a boost now).

Implies a new panel control. Default is hardwired 600 Hz; any selector is
internal-only (inside chassis or repurposing the line-reverse switch).
**Severity:** MEDIUM. *(Folded into Part 1 §6.)*

## Issues 9–17 — consistency pass (2026-06-14)

The original Issues 9–17 were not recovered verbatim. Rather than leave them as
a stub, the topics flagged in the project record were re-derived by a fresh
cross-document consistency pass over the *reconstructed* docs, the BOM, the
SPICE netlist, and `kicad/netlist-notes.txt`. These resolutions are **newly
authored** (not recovered originals); the underlying values they reconcile are
recovered. Re-verify before fabrication.

## Issue 9 — Board dimensions: 190×115 vs 155×90 mm
> → changed by #24, #30 and #63: the boards are 170 × 105 mm (SMD) and 190 × 115 mm (THT). The
> parts do not fit on 155 × 90 mm.

Part 4 (and the Part 5 floor plan) use **190 × 115 mm** to match the original
25-5274-2 footprint; Part 7 recommends **155 × 90 mm** as a measure-first "safe
bet." These are not contradictory — the outline is a measurement-gated decision
point, not a fixed value. **Resolution:** measure the chassis (Part 7 procedure),
then set `Edge.Cuts` to the largest size your measured chassis supports; default
to 155×90 only if you cannot measure. Both numbers are intentionally retained.
**Severity:** MEDIUM (decision point — must be closed before the PCB outline is final).

## Issue 10 — 17 V rail: LM317 set resistors yield 16.9 V, below the stated 17.0–17.5 V band — re-verify
> → changed by #34: 3.0 kΩ is right.

Part 2 specifies `R_reg1 = 240 Ω`, `R_reg2 = 3.0 kΩ`. With the LM317
(`Vout = 1.25 × (1 + R_reg2/R_reg1)`, I_adj negligible) this gives
**1.25 × (1 + 3000/240) = 16.88 V** — about 0.13 V *below* the 17.0–17.5 V
window quoted in Part 2 §setup and the Part 3 troubleshooting table.
**Resolution:** either (a) accept ~16.9 V and widen the stated window to
**16.8–17.5 V**, or (b) to actually land in 17.0–17.5 V, use `R_reg2 ≈ 3.09 kΩ`
(E96 → 17.34 V) or 3.01–3.07 kΩ. Recommended: **R_reg2 = 3.09 kΩ (E96)**.
**Severity:** MEDIUM.

## Issue 11 — Net-class table is missing a high-current (speaker/PA) class
> → changed by #24: HighCurrent is 1.5 mm, Power 1.0 mm (THT) and 0.5 mm (SMD), and there are
> classes `HiZ` and `TankDrive`. What counts are the two `.kicad_pro` files.

Part 4's net-class table defines only **Default (0.30 mm)** and **Power
(1.50 mm)** and assigns +33V5/VREG_IN/+17V/GND/SPK_P/SPK_N all to Power. But the Part 4
pre-order checklist *and* `netlist-notes.txt` both call for **2.5 mm** on the
speaker / power-amp current path. The single 1.5 mm Power class can't satisfy
that. **Resolution:** add a third **HighCurrent (2.50 mm)** class for
`+33V5`, `SPKR+`, `SPKR-`, and the LM1875 output; keep **Power (1.50 mm)** for
`VREG_IN`, `+17V`, `GND`. This three-class split is encoded in
`kicad/cambridge_reverb.kicad_pro`.
**Severity:** MEDIUM.

**Update (2026-09-06):** `VRAW` (bridge output → fuse → `C_main`) and the
transformer secondary nets `AC1`/`AC2` carry the same current as `+33V5` (more,
as RMS: rectifier charging pulses) but had fallen into the 0.5 mm Default class.
They are now in **HighCurrent** too (`.kicad_pro` pattern list).

**Addendum (SMD variant, 2026-09-06):** `kicad/smd/cambridge_reverb_smd.kicad_pro`
uses **HighCurrent 2.0 mm / Power 1.0 mm** (0.25 mm clearance) instead of 2.5 / 1.5.
The wider classes were sized for the 190×115 THT board; on the 155×90 mixed-SMD
board they cannot pass between 0805/1206 pads and starved the router. Electrically
2.0 / 1.0 mm on 1 oz copper carry several amps — ample for ~1.7 A peak / <1 A RMS.

## Issue 12 — Via-drill specs disagree between Part 4 and netlist-notes
> → changed by #24: the vias in force are those of the net classes in the two `.kicad_pro`
> files.

Part 4 design rules give min via drill **0.3 mm** and a Power-class via drill of
**0.5 mm**; `netlist-notes.txt` instead says **signal vias 0.5 mm**, **power
vias 1.0 mm**, **ground-stitch 0.8 mm**. **Resolution** (reconciled, encoded in
the `.kicad_pro`): Default via **0.4 mm drill / 0.8 mm dia**; Power via
**0.8 mm drill / 1.4 mm dia**; HighCurrent via **1.0 mm drill / 1.6 mm dia**;
ground-stitch vias **0.8 mm**. All are ≥ JLCPCB minimums and surcharge-free.
**Severity:** LOW.

## Issue 13 — Signal trace width: 0.30 mm (net class) vs 0.50 mm (netlist-notes)
> → changed by #24: high-impedance nets have a class of their own, `HiZ`, with 0.3 mm.

Part 4's Default net class is 0.30 mm; `netlist-notes.txt` suggests 0.50 mm for
signal. Both pass DRC and exceed JLCPCB's 0.127 mm minimum. **Resolution:** adopt
**0.50 mm** as the working signal default for hand-assembly robustness (more
copper, easier rework); the net-class minimum stays 0.30 mm so tight spots are
still legal. Encoded in the `.kicad_pro` Default class.
**Severity:** LOW.

## Issue 14 — Reverb-pan part number consistency — confirmed, no action
> → changed by #47: the tank's input is a coil. 1475 Ω is its impedance at 1 kHz only.

Cross-checked Part 1 §4, Part 9, and `bom/bom.csv`: all specify the
high-impedance **Accutronics 4FB2A1C (~1475 Ω)** and all explicitly flag the
8 Ω-input **4AB3C1B as incompatible** with the direct TL072 driver. Consistent
across every document. **No change required.**
**Severity:** NONE (verified consistent).

## Issue 15 — JFET bias values across Part 2 and netlist-notes — consistent; preamp SPICE absent
> → changed by #28 (the two preamp stages have no bypass capacitor) and #52: no trimming. All
> three source resistors stay 2.2 kΩ; 8.5 to 14 V at the drain is right.

Part 2's preamp self-bias (`R_g = 1 MΩ`, `R_d ≈ 10 kΩ`, `R_s ≈ 2.2 kΩ`,
`C_s = 10 µF`) matches the reverb-recovery JFET in `netlist-notes.txt`
(`R_rec_bias = 1 MΩ`, `R_rec1 = 10 kΩ`, `R_rec2 = 2.2 kΩ`, `C_rec_byp = 10 µF`).
**Caveat:** only the *power-amp* SPICE netlist was recovered, so there was no
preamp/recovery SPICE to cross-check the bias point against.

**Update (ngspice, 2026-06-14):** a preamp sim now exists
(`spice/dc_preamp_jfet.cir`). With a nominal 2N5457 (Idss ≈ 3 mA, Vp ≈ −1.8 V),
the recovered `R_s ≈ 2.2 kΩ` / `R_d = 10 kΩ` bias the **drain at ~12 V**
(Id ≈ 0.49 mA) — *colder* than the 8–9 V target in Part 2/Part 3. Simulated fix:
**R_s ≈ 1.0 kΩ → Vd ≈ 8.5 V**, **R_s ≈ 1.2 kΩ → Vd ≈ 9.5 V**. The 2N5457 has a
wide Idss/Vp spread, so treat R_s ≈ 1–1.2 kΩ as the nominal and **trim per device
on the bench**. The BOM keeps the recovered 2.2 kΩ with this note.
**Severity:** LOW (bias trim) — but verify before relying on the stated 8–9 V.

## Issue 16 — Main filter cap: 4700 µF (Part 2) vs 2× 2200 µF split (Part 7)
> → changed by #57: the boards have one place for one 4700 µF can, not for two smaller ones.

Part 2's BOM gives **C_main = 4700 µF/50 V**; Part 7 notes the original ~5000 µF
cap was chassis-mounted and suggests **2× 2200 µF side-by-side** *only if* you
PCB-mount it and vertical clearance to the control panel is tight. Not a conflict
— 4700 µF is canonical; the 2× 2200 µF is a mechanical fallback. **Resolution:**
BOM keeps 4700 µF; clearance check in Part 7 decides whether the split is needed.
**Severity:** LOW.

## Issue 17 — "Bypass on each supply pin" wording vs single-supply reality
> → changed by #32 (pin 3 is power ground, `PGND`) and #49 (the 100 nF sits right across pins
> 5 and 3).

Part 1 §3 says "100 nF + 10 µF on **each** supply pin." In the single-supply
LM1875 design, V− (pin 3) **is** ground, so the bypass pair lands on **V+ (pin 5)
only**, exactly as Part 2 and the netlist show (`C_byp1`, `C_byp2` on pin 5 → GND).
**Resolution:** read "each supply pin" as "the V+ supply pin"; no extra parts.
**Severity:** LOW (wording).

## Issue 18 — JFET symbol pin numbers did not match the TO-92 / SOT-23 parts (2026-09-06) — HIGH
The generated schematic's JFET symbol numbered its pins **1 = Drain, 2 = Gate,
3 = Source**, and the board used the stock `TO-92_Inline` footprint with pads 1-2-3
in a row. The onsemi datasheets for **both** specified parts number the leads
**1 = Drain, 2 = Source, 3 = Gate** — 2N5457/J113 (TO-92, straight-lead) and
MMBF5457 (SOT-23) alike — so a real part fitted to the old board would have had
its gate on the source pad and vice-versa (Q1, Q2, Q_rec). ERC/DRC cannot see
this; it was caught while adding the SOT-23 footprint for the mixed-SMD variant.
**Resolution:** symbol renumbered to 1 = D, 2 = S, 3 = G; all three JFET net maps
updated; both boards regenerated. If you populate the THT board with a SOT-23 on a
TO-92 adapter, wire the adapter D-S-G to pads 1-2-3.
**Severity:** HIGH (silent wiring fault) — fixed in the generator; verify against
the datasheet of whatever JFET you actually buy (J113: also D-S-G).

## Issue 19 — The tremolo LFO as recovered cannot run at tremolo rates (2026-09-07) — HIGH
> → changed by #22 (two red LEDs limit the swing) and #48 (gain 3.56). Now 0.58 to 10.2 Hz,
> and 4.9 to 5.8 V pp at test point `LFO` (`spice/results/sweep_lfo_speed.txt`).

The recovered Wien-bridge LFO put the speed pot in **one** arm only: series arm
`R_lfo_ser` 10 k + `POT_SPD` 0–500 k with `C_lfo1` 100 nF, shunt arm a fixed
`R_lfo1` 33 k with `C_lfo2` 100 nF, amplifier gain 1 + 10 k/4.7 k = 3.13. For an
asymmetric Wien network the loop only starts when gain > 2 + R1/R2, i.e. while the
series arm stays under ~37 k — the bottom **5 %** of the pot — and there it runs at
**45–80 Hz** (f₀ = 1/(2π√(R1R2)C)). Everywhere else it does not oscillate at all.
Part 2's "~1 Hz to ~10 Hz" was never reachable with those values. Swept and shown
in `spice/sweep_lfo_speed_recovered.cir` (results in `spice/results/`).
**Resolution:** symmetric network with a **dual-gang 250 k lin speed pot**, one gang
in each arm, `R_lfo_ser` = `R_lfo_sh` = 15 k floors, `C_lfo1` = `C_lfo2` = **1 µF**.
The attenuation is then exactly 1/3 at every setting, the existing gain-3.13 /
diode-limited amplifier starts everywhere, and f = 1/(2π(15 k + pot)·1 µF) =
**10.6 Hz (fast) … 0.60 Hz (slow)** at constant 0.96 Vpp
(`spice/sweep_lfo_speed.cir`). The dual-gang pot goes in the original speed-pot
hole (no new holes); the original single pot is no longer reused. Alternative if
you insist on the single pot: a one-op-amp Schmitt relaxation LFO — square/
exponential waveform, harder tremolo; not adopted. `POT_SPD_A`/`POT_SPD_B` in the
schematic and BOM are the two gangs of **one** part.
**Severity:** HIGH (the effect did not work as drawn) — fixed in the generator;
both boards regenerated and re-routed.

## Issue 20 — Tone: the single "cut" pot did not match the panel, and the recovered coupling had no bass (2026-09-07) — HIGH
> → changed by #23 (gyrator 2.2 nF / 180 k), #39 (the switch did click), #46 (half the signal
> in front of IC3-A, `R_inb` 100 k, gain 4 in IC3-D) and #53 (what has to come out of the
> switch's hole).

Two problems in the tone sheet, one recovered and one designed. **(a)** The
recovered preamp coupled Q2's drain to the tone/volume network through
`C_treble` **470 pF alone** — into the ~250 k volume pot that is a **1.3 kHz
high-pass**: no bass or low-mids at all reached the reverb, tremolo or power amp.
`C_treble` is the Vox "chime" cap; it belongs *across the top of the volume pot*
as a bright cap, not in series as the only coupling. **(b)** The Cambridge Reverb's
panel has **Bass and Treble** pots, but the designed substitute (cross-check §4)
was a Volume + single treble "cut" pot: the Bass hole had nothing to drive.
**Resolution (built design, `kicad/gen/gen_kicad.py` tone sheet):**
- `C_cpl_out` **1 µF** couples Q2D → `PREAMP_OUT` (flat to ~16 Hz into the 1 M
  bias resistor); `C_treble` 470 pF moves across the top half of the volume pot
  (bright cap: treble lift at low volume, transparent at full).
- A **passive James (Thomas-Vox style) Bass/Treble network** driven by a TL074
  buffer (`IC3`-A) and followed by a ×2 make-up stage (`IC3`-B) — the topology the
  originals used, deliberately **not** an active Baxandall: asymmetric, more cut
  than boost, a slight bright tilt at noon, both pots **250 k lin** in the original
  holes. `R_j1`/`R_j2` 10 k, `C_j1`/`C_j2` 22 nF, `R_j3` 68 k (bass ladder);
  `C_j3`/`C_j4` 2.2 nF, `R_j4` 1 k (treble ladder). Swept in
  `spice/sweep_tonestack.cir`: bass −7.5 … +4.9 dB @ 100 Hz, treble −16.5 … +5.6 dB
  @ 10 kHz, noon flat within 0.3 dB (`spice/results/`).
- A **switchable MID CUT** for honky pickups: `R_mid` 10 k then a series-resonant
  shunt to mid-rail — `C_res` 22 nF + a gyrator (`IC3`-C, `R_gL` 4.7 k, `C_gg`
  1.8 nF, `R_gg` 220 k → L = 1.86 H). **−9.6 dB at ~800 Hz, Q ≈ 0.6** (broad:
  −3 dB from ~400 Hz to ~1.7 kHz), flat within 0.05 dB when off. `SW_MID` is an
  SPST mini toggle in the **original line-reverse switch hole** (that position
  was reserved for "internal repurposing" in Issue 8 — no new holes). The switch
  sits on a node at mid-rail DC on both sides, so it does not pop.
- `IC3`-D buffers the result into the volume pot; `TONE_OUT` still feeds the
  summer, the tank driver and the FX send as before. `IC3` gets its own mid-rail
  (`VBIAS_3`, split-bias policy) and a DIP-14 socket; test points `TMK`
  (make-up output) and `VB_3` join the strip.
**Severity:** HIGH ((a) alone made the amp sound like a treble-only transistor
radio) — fixed in the generator; both boards regenerated and re-routed. The
"designed substitute" wording in cross-check §4 is superseded.

## Issue 21 — Hum and hiss: the LM1875 bias divider had no bypass, and the LM317's noise reached the JFETs (2026-09-07) — HIGH
> → changed by #59: the hum figures left out the LM1875's own share, and the noise was that of
> the hot preamp. Now [0.02 mV](../spice/results/ac_hum_psrr.txt "path=typical_sum ... idle=")
> of hum at idle with a typical chip, up to
> [2.2 mV](../spice/results/ac_hum_psrr.txt "path=lm1875_guaranteed ... idle=") with one at
> the limit of its data sheet, and 21 mV without `C_bref`. Hiss 0.52 mV, 84.5 dB below full
> power, and 16.5 mV without the filters.

Found by the first noise / hum models (`spice/ac_hum_psrr.cir`, `spice/noise_frontend.cir`,
Part 6c). **(a) Hum.** The power-amp input was biased by `R_bias1`/`R_bias2` (22 k/22 k
from +33V5) with the LM1875's + input sitting *on* the divider node and no bypass
capacitor: half the rail ripple went straight into the amplifier, ×23, to the speaker —
**+4 dB ripple-to-speaker, 0.4 Vrms of 100 Hz at idle (−28 dB below full power)**. Fix:
the textbook single-supply network — divider node bypassed by `C_bref` **100 µF**, then
`R_bias3` **22 k** into the + input (input impedance unchanged, LF corner 7 Hz with
`C_in_pa`): **−58 dB**, 0.3 mV. **(b) Hiss.** The LM317 puts out ~510 µV rms of noise
(TI: 0.003 % of V_out, 10 Hz–10 kHz) and the JFET common-source stages have ~0 dB PSRR,
so the regulator — not the JFETs — set the preamp noise floor, **23 dB above** the JFETs'
own: input-referred 37 µV rms, SNR 34 dB at 12 W. Fix: `C_adj` **10 µF** on the LM317 ADJ
pin (TI: ripple rejection 65 → 80 dB, noise ÷ ~10) and an RC-decoupled rail for the
three JFET stages, `R_pre` **100 Ω** + `C_pre` **220 µF** (`+17V_PRE`, 7 Hz corner) —
EIN 2.7 µV, SNR 57 dB, hum path B −95 dB. Four cheap parts. **Severity:** HIGH (the amp
would have hummed audibly at idle and hissed like a much worse design).

## Issue 22 — Tremolo had no depth: the vactrol LED ran at 7 mA DC (2026-09-07) — HIGH
> → changed by #27 (`R_qb`), #38 (`C_dc_blk`, `R_tb`) and #48: the vactrol's LED is biased ON
> (0.49 mA), the rate LED is no indicator, DEPTH at zero did not switch the tremolo off. About
> 16 dB of depth, 11 to 21 dB from part to part.

`spice/tran_tremolo_depth.cir` (a behavioural VTL5C1 added to the errata #19 LFO) shows
the tremolo as drawn: the LFO output sits at the 8.5 V mid-rail with a ±0.5 V swing
(1N4148 limiter), and the vactrol LED was returned to **ground** through 1 k — so it
carried **6.4–7.4 mA DC**, the LDR sat at ~1 kΩ, and the "tremolo" was a permanent
**−19.5 dB pad with 1.7 dB of wobble**. The rate LED (2.2 k to ground) glowed steadily
for the same reason. Fix: the limiter diodes become two antiparallel **red LEDs** across
`R_lfo_fb1` (knee ~1.6 V → **2 V** LFO swing; `LED_rate` is one of them and now really
blinks; `LED_lim` is the other; `D_lfo1`/`D_lfo2`/`R_led_diag`/`R_led` are gone) and the
vactrol LED gets a driver: `Q_trem` (2N3904; MMBT3904 on the SMD board, on a SOT-23
footprint renumbered to the TO-92's E-B-C order) as an emitter follower, AC-coupled from
the depth pot by `C_drv` **100 µF** into a **180 k/10 k** base bias (~0.9 V, just below
conduction), `R_e` **470 Ω**, vactrol LED from +17 V via `R_c` **100 Ω** in the collector.
Result: LED 0…4.7 mA at the LFO rate, LDR 1.9 k…50 MΩ, **15 dB depth**, 0.8 dB insertion
loss. The LM317 sees ≤ 6 mA more at the LFO peak (Part 6c §5). **Severity:** HIGH (the
effect did not work); the depth pot and the footswitch tap are unchanged.

## Issue 23 — Fab rules: two footprints under JLCPCB's annular-ring minimum; assembly cost knobs (2026-09-07) — MEDIUM
> → changed by #30 and #36 (parts and cost), #31 (JLCPCB's limits), #44 (the LM1875's
> footprint) and #57 (holes of the JFETs and the LM317).

Checking both boards against JLCPCB's published 2-layer limits (Part 4, updated): the stock
`TO-92_Inline` (1.05 mm pads on 0.75 mm holes) has a **0.15 mm** ring and the project's
LM1875 footprint (1.45 mm pads on 1.1 mm holes) **0.175 mm** — both under JLC's 0.18 mm
absolute minimum (0.25 recommended). Fixes: JFETs and the new `Q_trem` on
`TO-92_Inline_Wide` (2.54 mm pitch — which also matches the SOT-23→TO-92 adapters —
1.5 mm pads, 0.35 mm ring); LM1875 pads 1.5 × 2.6 mm (0.20 mm ring; the 1.7 mm pitch
cannot give 0.25 without a 1.0 mm drill that the 0.97 mm lead diagonal would not
survive — JLC's absolute minimum is met, the recommendation is not, and it is stated on
the footprint). Both `.kicad_pro` files now carry the JLC limits as DRC constraints
(hole-to-hole 0.5, hole-to-copper 0.3, annular 0.18, mask dam 0.1, silk 0.15 / 1.0 mm),
so the check is automatic. Cost: on the assembled SMD board the price is driven by
part **types** (an "extended" library part costs $3 per type per order) rather than
board area, so the 1210 capacitor line (an extended part) is folded into 1206, the two
optional MRB caps are marked **DNP** (not placed, not in the assembly BOM), and the
gyrator moves to E24 values (2.2 nF / 180 k, same 1.86 H): 31 → 29 lines, 7 → 3
extended types (`kicad/gen/jlc_cost.py`; the MMBF5457, the 3.09 k E96 set resistor and
the 68 nF MRB cap). Three fiducials were added for the
pick-and-place camera. **Severity:** MEDIUM (a fab would have flagged the rings or
produced breakouts; the rest is money).

## Issue 24 — Layout: traces threaded between component leads; no RF reference plane (2026-09-08) — MEDIUM (design change)
> → changed by #30 (170 × 105 mm), #31 (which layer is a plane) and #55 (a third antenna, the
> footswitch cable).

The two-layer boards routed the way two-layer boards do: signal traces between the legs of
resistors, under DIPs, beside the toroid, and the bottom "ground plane" was a pour
sliced by every jumper — the first crosstalk audit (Part 6c §4) put the reverb drive
0.3 mm from the reverb return and the power-amp output 0.25 mm from the recovery gate.
Resolution (`kicad/gen/gen_pcb.py`, `route_board.py`, both boards):
- **Four copper layers** (JLCPCB JLC04161H-7628, 1.6 mm): F.Cu signal — **In1 solid GND
  plane** — In2 inner signal layer — B.Cu signal with a GND pour. Every F.Cu / In2 trace
  now sits 0.21 mm from the GND plane instead of 1.5 mm: trace-to-trace coupling falls
  ~10× and the plane is a real RF/EMI reference and return. Perimeter **GND stitching
  vias** every 15 mm tie the B.Cu pour to the In1 plane (Part 4's rule, now generated).
  In2 was a +17 V plane in the first cut; with the keepouts below, two routing layers left
  33–43 links open on the THT board, so In2 routes signals (under the plane) and +17 V is
  a 1.0 mm Power trace — `IN2_PLANE = "+17V"` in `gen_pcb.py` restores the plane.
- **No routes through footprints.** For every real part the generator writes rule areas
  (no tracks / vias, F.Cu + B.Cu) over the space *between* its pads — the strips between
  the pins of a row and the body between two rows, across the full courtyard. A trace can
  reach any pad from outside; it can no longer pass between the legs of a resistor, under
  an IC, or through the MRB toroid. The router sees them as Specctra keepouts; KiCad DRC
  checks them.
- **Rules by impedance.** New `HiZ` net class (0.3 mm, 0.3 / 0.25 mm clearance) for the
  high-impedance nodes — JFET gates and the RF nodes ahead of them, the tank return, the
  tone ladder and wipers, the LFO timing nodes, the MRB tank, the LM1875 + input; `Power`
  (1.0 / 0.8 mm) for the rails, `HighCurrent` (1.5 mm — 1 oz copper carries ~2.5 A at that
  width, the amp peaks at 1.7 A; Part 4's 2.5 mm was sized for a two-layer board with no
  plane) for PA_OUT / ZOB / SPK / +33V5 / VRAW / AC; `Default` = low-impedance signal
  (op-amp outputs, drains). `.kicad_dru`: HighCurrent ≥ 0.6 mm from any signal trace,
  tank drive ≥ 0.8 mm from the return (SMD board: 0.4 / 0.6), tracks and vias only; the
  router is given the same numbers per class. On the 0.21 mm plane spacing, 0.6 mm
  couples like ~2 mm did on the two-layer boards; a wider first attempt (1.0 mm / 0.5 mm
  HiZ) left ~70 links open because a 0.5 mm clearance cannot enter a DIP pin between its
  neighbours.
- **RF stoppers** at the two antennas: `R_rf1` 1 k + `C_rf1` 100 pF at Q1's gate (guitar
  cable) and `R_rf2` 1 k + `C_rf2` 100 pF at the recovery JFET's gate (tank cable) —
  1.6 MHz corners, nothing at audio, 4 nV/√Hz against the pickup's own 10.
**Board size:** the SMD variant grows from Part 7's 155 × 90 to **170 × 100 mm** (1.0 mm
part gap): at 0.5 mm no ground / rail via fitted beside an SMD pad and 30 of 52 links
stayed open; 170 × 100 still fits any chassis the 190 × 115 original did (Issue 9).
**Cost:** a 4-layer 170 × 100 / 190 × 115 board is area-priced above JLC's $7 100 × 100 mm
tier (Part 4). **Severity:** MEDIUM — the two-layer boards worked on paper; this is the
layout a low-noise guitar amp should have.

## Issue 25 — Diode, LED and vactrol pads were numbered against their footprints (2026-11-11) — CRITICAL
> → changed by #56: which lead of the vactrol that is on sale is the marked one. `verify.py`
> checks the pins of every such part now (#58).

The generator's `D` and `LED` symbols were numbered **1 = anode, 2 = cathode**. Every KiCad
diode footprint the boards use — `D_SMA`, `D_DO-41_SOD81`, `LED_D3.0mm` — follows the
library convention **pad 1 = cathode** (the silk bar, the printed "K", the LED's flat). So
on both boards the anode net sat on the pad *marked* as the cathode. Built to the
silkscreen — or placed by JLCPCB, whose machine follows the footprint — the two output
clamps `D1` / `D2` would have gone in backwards: forward-biased from `+33V5` through
`PA_OUT` to GND, a short across the 33.5 V rail through two 1 A diodes. ERC and DRC are
both blind to this (a net on a pad is a net on a pad); the JFET version of the same
mistake was errata #18.

The vactrol had the same fault and a second one. The PerkinElmer drawing
(`datasheets/VTL5C1_VTL5C2_PerkinElmer_Vactec.pdf`, p. 43) numbers **pin 1 = LED
cathode**, pin 2 = anode, 3 / 4 = photocell; the symbol had 1 = anode. And the footprint
was four pads in a row on a 2.54 mm pitch, where the part is **axial**: the LED leads leave
one end (1–3 mm apart), the cell leads the other end (5.08 mm apart), with a 9.1–9.9 mm
body between them.

Fix: `D` / `LED` renumbered to the KiCad convention (1 = K, 2 = A) with the nets swapped to
match; `VTL5C1` symbol renumbered to the datasheet and the footprint redrawn — LED pads
2.54 mm apart at one end, cell pads 5.08 mm apart 15.24 mm away, 1.0 mm drills (the LED
leads are up to 0.64 mm square), "K" on the silk beside pad 1. `kicad/gen/verify.py` now
carries a hand-entered table of what every polarised pad physically is, per footprint,
straight from the datasheets, and compares it with the symbol pin wired to that pad on
the finished board — plus net-level assertions (clamp-diode direction, electrolytic
polarity against the DC operating point). **Severity:** CRITICAL — an assembled board
would have blown its fuse or its clamp diodes at first power-up, and the tremolo would
not have worked.

## Issue 26 — Centre tap and bridge "−" both on GND: each half-winding shorted through a diode (2026-11-11) — CRITICAL
> → changed by #32 (centre tap and `JP_BR` go to power ground, `PGND`) and #45 (measure the
> transformer before it is connected).

The power-supply sheet wired the transformer's centre tap (`T1` pad 2, "CT") to GND **and**
the bridge's "−" pin to GND. With a centre-tapped secondary — the original transformer
("~48 VAC", Part 9) or a 2 × 24 V toroid in series — that is the classic mistake: on each
half-cycle one end of the winding swings 34 V below the tap, and the bridge's "−" diode on
that end conducts straight from GND into it, with only the winding resistance in the
loop. The intended rail (33.5 V from a 24-0-24 V secondary) is the **two-diode** full-wave
rectifier; the bridge's "−" pin must float.

Fix: the "−" pin ends on its own net `BR_NEG`; a wire link **`JP_BR`** (two 3 mm power
pads on the wiring edge, beside the transformer pads, silk "NO CT ONLY") joins it to GND.
**Default: link open** — centre tap to the `CT` pad, the bridge works as a two-diode
full-wave. Fit the link only for a transformer with a **single 24 V winding and no
tap** (a dual-secondary toroid wired in parallel), and then leave the `CT` pad empty.
Never both. `verify.py` asserts that the two are not hard-wired together.
**Severity:** CRITICAL — with the original transformer the first power-up would have been
a dead short across the secondary, limited by the mains fuse.

## Issue 27 — The footswitch switched nothing, and the MRB band-pass was permanently in the signal path (2026-11-11) — HIGH
> → changed by #48 (without a pedal DEPTH at zero left some tremolo), #55 (an RF filter
> against the pedal cable), #63 (the filter fed as in the amplifier: −32 dB at 100 Hz,
> −15 dB at 1 kHz) and #67 (no filter any more: the button boosts the middle).

`FS_REV` / `FS_TREM` / `FS_MRB` left the DIN connector and each ended on a 100 k
pull-down — "defined control lines so they aren't single-ended" (SCHEMATIC-BUILD). No
effect was switched by anything. Reverb and tremolo at least follow their panel pots,
but the MRB tank (`L1` ∥ `C_mrb_600`) went straight to GND: the signal passed through a
577 Hz band-pass at all times, −29 dB at 100 Hz and −10 dB at 1 kHz
(`spice/ac_mrb.cir`). There was no way to play the amplifier without it.

Fix — three switches to ground, the way the pedal's contacts work, no added active parts:
- **MRB:** the tank's ground return *is* the footswitch line. Switch closed → MRB on
  (the response above). Switch open, or no pedal → the tank floats on `R_fs_mrb` (now
  1 M, a DC return so closing the switch does not pop) and the path is flat within
  1.3 dB from 100 Hz to 5 kHz with a metre or three of pedal cable hanging on it. No
  pedal and MRB wanted: link `FS1` pads 3–4.
- **Reverb:** `FS_REV` is the recovery stage's output, the top of the reverb-level pot
  (~10 k source impedance — the lowest in the wet path, which matters for a line that
  leaves the chassis). Closed → reverb off; open → reverb on. `R_fs_rev` is gone (the
  pot is the DC return).
- **Tremolo:** `FS_TREM` is the LED driver's base. Closed → `Q_trem` off, the vactrol
  goes dark, the signal passes at full level; the LFO keeps running, so there is no
  thump and no restart delay. New **`R_qb` 1 k** between `C_drv` and the base keeps that
  short off the depth-pot wiper (without it the LFO output would be shorted through
  100 µF at full depth). Depth 15.1 → 14.1 dB; with the switch closed 0.02 dB
  (`spice/tran_tremolo_depth.cir`, cfg 2). `R_fs_trem` is gone (`R_b2` is the base
  return).

With no pedal plugged in the amp is a normal amp: reverb and tremolo on their pots, MRB
out. The pedal's own wiring was never recovered (Part 3): if a button does not short its
line to the common, rewire the button — the board side needs one contact to GND per
effect. **Severity:** HIGH — as drawn the amplifier had a telephone-band frequency
response and a dead footswitch.

## Issue 28 — 45 dB of gain ahead of the volume control (2026-11-11) — HIGH (build option, no board change)
> → changed by #52: there is no trim, and it is not "a DC matter"; `R_s1` and `R_s2` stay
> 2.2 kΩ. Full output from about 70 mV peak since #46.

Both JFET stages had their source resistors bypassed (`C_s1`, `C_s2`): 22 dB each, 45 dB
in front of the tone stack and the volume pot. `spice/tran_preamp_headroom.cir` drives
the two stages with a 1 kHz sine at pickup levels: **8 % THD at 20 mV peak, 35 % at
100 mV** — the second stage is overdriven by any guitar, at any volume setting. With both
bypass caps left out the preamp has 21 dB of gain and stays under 1.1 % THD up to
200 mV peak (4.7 % at 500 mV); the power amp still reaches full output from ~55 mV peak.
With only `C_s1` fitted: 33 dB, 1 % at 100 mV, 14 % at 200 mV.

Resolution: the two caps are through-hole electrolytics fitted by hand, so this is a
**voicing option, not a layout change**. They are now marked "(opt)" — do-not-place by
default — and the three choices are tabulated in `kicad/PCB-NOTES.md`. The bias trim of
errata #15 is unaffected (it is a DC matter). **Severity:** HIGH — built as drawn, a
clean amplifier would have had no clean sound.

## Issue 29 — Four controls turned the wrong way (2026-11-11) — MEDIUM
The tone pots were wired with pad 3 as the clockwise end; volume, reverb, depth and both
speed gangs had pads 1 and 3 the other way round, so wiring lug-to-pad would have given
clockwise = quieter / less reverb / shallower / slower. All seven pot footprints now
follow one rule — **pad 1 = CCW end, pad 2 = wiper, pad 3 = CW end, clockwise = more** —
and the silkscreen prints `CCW` / `W` / `CW` under the pads. **Severity:** MEDIUM
(caught at first power-up, fixed with a soldering iron — but on every board).

## Issue 30 — "Ready for JLCPCB" was not: no part numbers, no silkscreen, open links, unverified claims (2026-11-11) — MEDIUM
> → changed by #36 and #57 (32 lines now; the order-number text is gone) and #58: a rule keeps
> the tracks that carry the power at 0.5 mm or more. On the SMD board of November 2026 the
> whole transformer current went through single vias with a 0.4 mm hole: the autorouter likes to
> use the short connection of a small part (a snubber capacitor, `R_gnd`) as the main way. On
> these nets such connections have the size of a power track now.

What the SMD board lacked to be an order, and what each item is now:
- **Part numbers.** The assembly BOM's LCSC column was empty "for the parts picker".
  `kicad/gen/jlc_parts.py` now holds one looked-up part per line — stock, class and
  package read from JLCPCB's library on 2026-11-11, re-checkable with `--check`. The
  earlier cost claim (3 extended types, ~$20 per five boards) assumed that 1206 C0G
  capacitors are basic parts; they are not, in any of the packages checked. Real count:
  **30 lines — 15 basic, 2 preferred, 13 extended**; fees ≈ $50 per five boards plus
  parts (`jlc_cost.py`). The policy that costs the money (C0G on the high-impedance and
  frequency-setting nodes, 100 V X7R on the 33.5 V rail) is argued in `jlc_parts.py`.
- **Silkscreen.** Reference designators were hidden on both boards. Every part now has
  its reference on the front silk at JLCPCB's legend minimum (1.0 mm / 0.15 mm), in a
  strip the placer reserves above it, so no label sits on a pad or under a neighbour;
  the wiring pads carry what each pad is for (`T` / `S`, `CCW` / `W` / `CW`, `IN` / `G` /
  `OUT`, `REV` / `TRM` / `MRB`, `AC` / `CT` / `AC`, `+` / `−`); the board carries its
  name and revision, and `JLCJLCJLCJLC` on the bottom silk for the order number.
- **Routing.** 216 of 226 connections, 1 DRC error. Both boards are now **fully routed
  with 0 DRC errors and 0 warnings**: Freerouting does the bulk, and a small maze router
  (`kicad/gen/finish_routes.py`) closes what it leaves — signal-level branches of power
  nets, necked down to 0.5 mm where they only feed a resistor or a test point, and the
  tank-drive nets, whose spacing rule the autorouter had to apply to everything.
- **Order package.** `kicad/gen/fab_jlcpcb.py` writes the Gerber + drill zip, the CPL in
  JLCPCB's column format with the SOT-23 rotation offset, and an assembly drawing, and
  refuses a board that is not clean.
- **Size.** The SMD board is **170 × 105 mm** (was 170 × 100): the labels, the axial
  vactrol and the link did not pack into 100 mm of height.
- **One command.** `kicad/gen/build.sh smd` rebuilds everything;
  `kicad/gen/verify.py smd` is the gate — rule checks, schematic-to-board parity pin for
  pin, the pin-function audit, the electrical assertions, the order-package consistency
  checks and the SPICE suite with a schematic-to-netlist value cross-check.
**Severity:** MEDIUM — none of it dangerous, all of it between the design and an order.

## Issue 31 — Ground system: slotted plane, a signal layer over a chopped pour, sparse stitching; scripted fills ignored the rules (2026-11-11) — MEDIUM (design change)
> → changed by #44 (the LM1875's row of pins is gone) and #46 (`R_mixfb` 180 k: without
> `C_mixfb` the stage would peak by 3 to 12 dB at 290 to 670 kHz; with it 0.35 dB are lost at
> 7.5 kHz).

The question was whether the traces sit too close to the pours and lose signal to
capacitance. Measured on the board as committed (`kicad/gen/rf_audit.py`, new), the
answer to that is no — and the measurement found four other things that were wrong.

![The inner ground plane and the bottom layer of the SMD board, before and after](ground-planes-before-after.png)

**What was not wrong.** Every pour was already 0.5 mm from every trace (a render at
board scale makes the gap look like a hairline). The capacitance that matters is the
trace over its plane, about 1 pF per cm, not the pour beside it; summed over every
sensitive net it comes to 3–26 pF, and the lowest corner any of them makes with its
node impedance is 100 kHz (the volume-pot wiper). Nothing reaches the audio band.

**What was.**
1. *The ground plane was slotted.* The In1 plane used KiCad's default 0.5 mm zone
   clearance, so each 1.6 mm pad got a 2.6 mm opening — on a 2.54 mm pitch. Every row
   of pins had merged into one slot: **31 openings longer than 5 mm, the longest
   17.8 mm, under the TL074.** Return current has to walk round a slot; that is where
   a board picks up and radiates.
2. *The inner signal layer had no plane.* JLC04161H-7628 is 0.21 mm prepreg / 1.07 mm
   core / 0.21 mm prepreg, so In2 is 0.21 mm from **B.Cu** and five times further from
   the In1 plane — and B.Cu carried 1.1 m of traces, which left its pour with openings
   up to 80 mm across. (PCB-NOTES said every In2 trace sat 0.21 mm from the GND plane.
   It sat 0.21 mm from that.) The crosstalk audit's assumption that no two signal
   layers face each other without a plane between was also false for In2 and B.Cu.
3. *Stitching was thin.* 27 perimeter vias on a 15 mm pitch with a 56 mm gap, 48 ground
   vias on the whole board, and a point 33 mm from the nearest one.
4. *Scripted zone fills ignored the project's rules.* pcbnew's filler asks the board's
   rule engine for each clearance; in a script the engine is empty until something
   initialises it, and the fill then keeps only each zone's own clearance — no net
   classes, no hole clearance, no `.kicad_dru`. It was invisible while every zone had
   a blanket 0.5 mm, and it appeared the moment the planes were tightened: 411 clearance
   errors. `route_board.refill()` now initialises the engine first (one `WriteDRCReport`
   call), so a scripted fill is what pressing B in the editor gives.

**Fix — the copper rebuilt to RF practice:**
- **Stack:** `F.Cu` signal + ground pour / `In1` solid ground / `In2` signal / `B.Cu`
  **solid ground**. Nothing is routed on a plane. Each signal layer is 0.21 mm from its
  own plane and In2 is buried between the two. Both boards still route completely on two
  signal layers.
- **Plane openings follow the holes.** Plane clearance 0.2 mm to copper and 0.35 mm to a
  hole, and the unused pad copper is removed from the inner layers (pads and vias keep a
  ring only where something connects), so the opening round a foreign pin is hole +
  0.7 mm: a 1.0 mm web survives between 2.54 mm pins. In1: **3 openings over 5 mm**
  (was 31) — the footswitch and tank pad rows, where the ground pads' own thermal
  reliefs join their neighbours, and the LM1875's 1.7 mm pin row; longest 10 mm.
  B.Cu, where pads cannot be removed: 11, all under the 2.0 mm wiring pads on the board
  edge and the LM1875; coverage 80 → 92 %, one piece.
- **Top pour:** 0.5 mm from every trace, **1.0 mm from high-impedance (HiZ) nets**
  (`.kicad_dru` rule `pour_to_hiz`, top layer only — on a plane the wider opening would
  bring the slots back), no sliver narrower than 0.4 mm.
- **Edge:** copper 0.5 mm back on all four layers, against JLCPCB's 0.2 mm from a routed
  edge that is itself ±0.2 mm (and 0.4 mm should they add V-cut rails). A **ground via
  fence every 5 mm** round the perimeter (95 vias on the SMD board; gaps only at the
  corner holes and the edge wiring pads).
- **Stitching:** every SMD ground pad gets its own via beside it before routing
  (`stitch.fanout`), and after routing ground vias go on a 7.5 mm grid wherever one fits
  on every layer, 1 mm clear of any pad (`stitch.py`): **326 ground vias (was 48), no
  point further than 14 mm from one (was 33), mean 3.3 mm.**
- **Through vias only.** Shown two layers, the autorouter returns vias that span just
  those two — blind vias, which the standard process does not drill. The drill-count
  check in the order package caught 75 of them; `route_board.py` now makes every via a
  through via, and `fab_jlcpcb.py` / `verify.py` refuse a board with any other kind.
- **The one node where a few pF do matter.** The reverb summer's three 100 k resistors
  meet at `SUMJ`; 10 pF there (op-amp input + socket + 6 pF of copper) puts a pole
  inside the feedback loop and the stage peaks **5.3 dB at 620 kHz**
  (`spice/ac_summer_stability.cir`). New **`C_mixfb` 33 pF C0G** across `R_mixfb`: no
  peaking for 5–25 pF of stray, −0.09 dB at 7 kHz, −0.7 dB at 20 kHz.
- **JLCPCB's limits re-read** from their capability page and applied where the project
  was looser: hole-to-copper 0.30 → 0.35 mm, annular ring 0.18 → 0.20 mm, silkscreen
  text 0.15 mm off every pad (rule `silk_to_pad`). Part 4 has the table.
- **Completion router:** routes short links first and, if a link finds no path, starts
  again from the autorouted board with the failed links first (two routing layers leave
  less room for a fixed order); treats an unconnected through-hole pad on In2 as the
  hole it now is; signal links fall back to 0.3 mm before giving up.

`verify.py` gained the "RF rules" and "JLCPCB limits" groups (64 checks on the SMD
board, 55 on the THT board). Crosstalk after re-routing, now with the tank driver's
own output counted as an aggressor: worst pair `R_DRVO` → `TANK_OUT` −61 dB (SMD),
`R_DRVO` → `DRVP` −75 dB (THT). **What this is not:** an impedance-controlled board.
No trace here is long enough to be a transmission line below a gigahertz, and none
needs to be; the point of the exercise is a ground that stays one ground at radio
frequency, so that what arrives on the guitar, tank, pedal and speaker cables finds a
short way home instead of a detour through the audio path.
**Severity:** MEDIUM — the old copper would have worked as an audio board; it would
have been needlessly open to hum fields and radio pickup, and three of the four
defects were invisible to DRC.

## Issue 32 — One ground net: the reservoir's charging pulses and the speaker current ran through the planes the preamp is referenced to (2026-11-12) — HIGH (design change)
> → changed by #43, #49 (the distances in the table are straight lines) and #58: the tool was
> written again. It reads 10 / 13 µV (SMD / THT) for the ground copper of the boards of this
> entry, and 76 / 81 µV for the supply hum on all its ways together.

A ground plane is not an equipotential. The rectifier refills `C_main` in pulses
(0.7 A peaks at idle, 3 A at full power), and they returned from the reservoir's
negative pin to the transformer's centre-tap pad **through the planes, 57 mm
apart**; the loudspeaker current took the same copper from `R_spk_rtn` to the reservoir
and to the LM1875's ground pin. Part 3 has always said "single star-ground point near
C_main … all ground returns land at the star"; the board never had one.

New tool **`kicad/gen/ground_audit.py`**: it rasterises the routed ground copper of all
layers, joins them through every via and solves the resistor network (finite
differences, 738 000 nodes). For each current loop it reports the voltage that appears
*between the two ground references of each stage*, multiplies by that stage's gain to
the speaker (from `spice/results/`), and sums — with a time-domain rectifier model for
the pulse spectrum. On the boards as committed on 2026-11-11:

| | SMD board | THT board |
|---|---:|---:|
| Buzz at the speaker at idle, standard build | **4.4 mV rms** (31 dBA at 1 m) | **7.4 mV** (36 dBA) |
| … with `C_s1` / `C_s2` fitted | 6.9 mV (35 dBA) | 23.9 mV (46 dBA) |
| Speaker current → ground drop → back into the amplifier: loop gain | -49 dB | -42 dB (-31 dB with the bypass caps) |
| LM1875 0.1 µF decoupling / Zobel, distance from the IC | 66 / 62 mm | 71 / 62 mm |

Largest shares: the reverb recovery stage (tank return pad against the JFET's source
bypass, ×575 to the speaker) and the preamp rail filter `C_pre`, whose negative pin sat
in the power-supply corner although a resistor-loaded JFET stage has no supply rejection
— wherever that pin is, is the reference of Q1's and Q2's output.

**Resolution** (both boards):
- **Three ground nets.** `PGND` (power ground: T1 centre tap, `JP_BR`, `C_main` −,
  snubbers `C103`/`C104`, LM1875 pin 3 with `C_byp1`, `C_byp2`, `C_zobel`, `D2`),
  `SPK_N` (the speaker's return pad) and `GND` (everything else = the planes). `PGND`
  and `SPK_N` are 1.5 mm traces. `R_spk_rtn` (0 Ω) links `SPK_N` to `PGND`; the new
  **`R_gnd` (0 Ω) links `SPK_N` to the planes — the star.** The planes take their
  reference from the speaker's own "−" terminal, so no drop on the power ground is in
  series with anything. The star is in the netlist, not in the placement: however the
  router lays the traces, the pulses have no path through `SPK_N` or `GND`.
- **LM1875 parts at the LM1875** (data sheet: "as close as possible"): `C_byp1`,
  `C_zobel`, `R_zobel`, `C_byp2` lead the packing order of the power-amp zone, on the
  SMD board also the feedback and input-filter parts and the LM317's set resistor and
  capacitors (`gen_pcb.CLOSE`). Pin 3 gets its own escape stub on the inner signal layer.
- **SMD board: `R_pre` / `C_pre` move to the preamp** (`SHEET_OVERRIDE_BY_PROFILE`), and
  the reverb op-amp's feedback and summing parts sit directly beside it
  (`NEAR_BY_PROFILE`): height-class sorting had put them 35–40 mm away behind four
  electrolytics — a long inverting-input node, and tank-drive nets the routers could
  no longer get across the column. Worst crosstalk pair on the re-routed board:
  `R_DRVO` → `SUMJ` **−84 dB** (was `R_DRVO` → `TANK_OUT` −61 dB).
- A chassis-bond pad pair `J_CHS` on signal ground (SMD board) and a `PGND` test point.

| After | SMD board | THT board |
|---|---:|---:|
| Buzz at the speaker at idle, standard / with bypass caps | **13 µV / 22 µV** | **31 µV / 82 µV** |
| Loop gain through the ground copper (the tool of that day printed "none"; calculated for these boards in December 2026) | −88 dB | −95 dB |
| `C_byp1` / `R_zobel` from the IC | 20 / 15 mm | 25 / 25 mm |

![Signal-ground potential for 1 A of charging current, before and after](ground-return-before-after.png)

*The signal-ground plane under 1 A of reservoir charging current, colour = microvolts
against the power amp's feedback ground. Before: a gradient across the whole board.
After: the current stays on the power-ground traces (pink); the plane is flat.*

`verify.py` has a new "grounding" group: the three nets are bridged by exactly the two
0 Ω links, the heavy returns are on `PGND`, no plane carries anything but `GND`, the
audit's hum and loop-gain figures are inside limits, the decoupling is at the IC.
**What the audit is not:** a field solver or a measurement. It is a DC sheet model with
simulated gains and a resistive transformer; it compares layouts and gives an order of
magnitude. Magnetic pickup from the transformer and chassis loops are outside it.
**Severity:** HIGH — an audible buzz that no amount of filtering would have removed,
and on the THT board enough ground feedback to matter with the hot preamp option.

## Issue 33 — F1: a 1 A fuse in a path that carries 1.1–1.5 A rms (2026-11-12) — MEDIUM
> → changed by #59 (1.07 A rms at full power, 1.42 A overdriven into a loudspeaker) and #63: the sentence about
> 110 % is wrong. T1.6A holds 2.4 A for an hour. It clears a short; it does not protect the
> transformer against an overload.

`F1` sits between the bridge and the reservoir, so it carries the charging pulses, not
the average rail current. The rectifier model in `ground_audit.py` (24-0-24 V, 2.8 Ω per
half winding, 4700 µF): 0.24 A rms at idle, **1.11 A rms at full sine power (0.64 A
average), 1.54 A rms driven into clipping.** A T1A fuse runs above its rating exactly
when the amplifier is played hard and fails after hours, not seconds — the kind of fault
that reads as "the amp died at the gig". (The roast, R5, already called it marginal.)
**Resolution:** `F1` = **T1.6A 250 V time-lag** (5 × 20 mm; silkscreen note updated).
That is 69 % loading at full sine power, and it still opens at about 110 % of the 50 VA
transformer's secondary rating; a short behind it draws over 8 A and clears it at once.
**Severity:** MEDIUM — nuisance blowing; no hazard either way.

## Issue 34 — LM317 set resistor: errata #10 "corrected" 3.0 kΩ to an E96 value the regulator cannot resolve (2026-11-12) — LOW
Issue 10 computed 1.25 × (1 + 3000/240) = 16.88 V, found it 0.13 V under the
"17.0–17.5 V" quoted in Part 2, and specified 3.09 kΩ (E96). Two things were missing:
the adjust-pin current (50 µA typ, × 3.0 kΩ = +0.15 V, so the original value gives
**17.03 V** typical), and the reference tolerance (1.20–1.30 V): any LM317 lands between
**16.4 and 17.7 V** whichever of the two resistors is fitted. The E96 part was also the
SMD board's only 1206 resistor and an extended part of its own.
**Resolution:** `R_reg2` = 3.0 kΩ — on the SMD board as 2 × 1.5 kΩ 0805 in series
(`R_reg2`, `R_reg2b`: 42 mW each; one 0805 would run at 83 mW of its 125). Part 2 / 3
now quote 17.0 V typical, 16.4–17.7 V.
**Severity:** LOW.

## Issue 35 — LM1875: the 1 nF across the feedback resistor takes its noise gain to 1; the IC is stable for gains ≥ 10 (2026-11-12) — HIGH
> → changed by #50 (`R_fb` 220 k, `R_gain` 10 k), #59 (a model with the data sheet's figures:
> 80 to 56 degrees of phase margin as built, 16 to −9 with the 1 nF; −3 dB at 7.8 kHz) and #60
> (the Class-A sheet is drawn by the same function).

`C_fb_hf` (1 nF across `R_fb` 22 k) set the 7.2 kHz "guitar" roll-off. It also makes the
feedback network's attenuation fall with frequency: the noise gain 1 + Z_f/R_gain is 23
in the audio band, **below 10 above 16 kHz and 1 above about 160 kHz**. The LM1875 "is
designed to be stable when operated at a closed-loop gain of 10 or greater" (data
sheet, Application Hints) — it is not unity-gain compensated, and with this network the
loop closes at its unity-gain frequency. `spice/ac_power_amp_lm1875.cir` could not see
it: a one-pole op-amp model has 90° of phase margin at any gain.

New `spice/ac_pa_stability.cir` with a three-pole model (`models/opamp3p.sub`; GBW 5.5 MHz
from the data sheet, the non-dominant poles set so the amplifier has 45° — or,
generously, 60° — of phase margin at a noise gain of 10):

| | phase margin (45° / 60° model) | loop crosses unity at |
|---|---:|---:|
| calibration: plain gain of 10 | 48° / 61° | 0.46 / 0.51 MHz |
| **as drawn: 1 nF across R_fb** | **−9° / −1°** | 1.8 / 2.3 MHz |
| resistive feedback, roll-off at the input | **+68° / +76°** | 0.23 MHz |

**Resolution:** `C_fb_hf` removed; the roll-off is an RC in front of the + input —
**`R_lp` 1 k** between `C_in_pa` and the pin, **`C_lp` 22 nF C0G** from the pin to
ground (7.7 kHz with `R_bias3`; simulated). The feedback is `R_fb` / `R_gain` and
nothing else, which `verify.py` now asserts. Side effects: 0.6 dB less gain (input
divider), and the input finally has the series resistor and shunt capacitor the same
data-sheet section recommends against RF pickup. The class-A variant schematic
(`gen_classa.py`) had the same capacitor — and still carried the pre-#25 diode pin
order — both corrected.
**Severity:** HIGH — an output stage that would probably have oscillated in the
megahertz range, cooking the Zobel resistor; the Part 3 troubleshooting table even
lists "high-frequency squeal — LM1875 oscillating".

## Issue 36 — JLCPCB assembly: 14 extended part types where 3 are needed (2026-11-12) — LOW (cost)
> → changed by #57: 32 lines and 113 parts now, prices in `production/smd/README.md`.
> Snubbers, `C_in_pre`, `C_rev2` and `R_reg2` are as listed here.

The 2026-11-11 part selection looked for C0G capacitors in the footprint the board
already had (1206) and found every one of them "extended" ($3.07 loading fee per part
type per order). JLCPCB's **basic** library does hold C0G 33 pF, 100 pF and 2.2 nF and a
**100 V** X7R 100 nF — in 0805. Re-selected, with every part looked up live again:

| Change | Why it is free |
|---|---|
| 100 pF, 2.2 nF, 33 pF C0G and the 100 V 100 nF X7R: 1206 → **0805** basic / preferred parts | same dielectric and rating, smaller pad |
| Snubbers `C101`–`C104` 10 nF → **100 nF** (the same 100 V part as the rail bypass) | any value from 10 to 100 nF does this job |
| `C_in_pre` 47 nF → **100 nF** C0G (existing line) | 1.6 Hz corner instead of 3.4; less of `R_g1`'s noise reaches the gate |
| `C_rev2` 10 nF → **22 nF** C0G (existing line) | 7 Hz corner instead of 16; halves `R_rec_bias`'s noise at the gate |
| `C_mrb_600` 68 nF → **3 × 22 nF** (SMD board) | the 68 nF C0G had 215 pieces in stock; 620 Hz instead of 610 |
| `R_reg2` 3.09 k 1206 → 2 × 1.5 k 0805 | errata #34 |
| `C_fb_hf` 1 nF → gone | errata #35 (`C_lp` is on the 22 nF line) |
| **`C_treble`** 470 pF: hand-fitted on both boards | no basic C0G of that value in any size; and the bright cap is the first part a player changes |

Left as extended, because nothing basic replaces them: 22 nF and 100 nF C0G, and the
JFET. **26 lines (20 basic, 3 preferred, 3 extended), 99 placed parts; assembly fees for
five boards $54 → $21, with parts about $45** (`kicad/gen/jlc_cost.py`, with JLCPCB's
price table as updated 2026-10-22). Part 2's snubber row also listed a 50 V Y5V part
number for a capacitor that sees twice the secondary peak; corrected to 100 V X7R.
The THT board keeps one 68 nF film capacitor and one 3 k resistor (and has no `J_CHS`
or `PGND` test point): it is full — the three parts this pass adds there fit only with
2.5 mm instead of 3.0 mm channels between the columns.
**Severity:** LOW — money, and two parts that could have held an order up.

## Issue 37 — The output buffer was biased from the tremolo oscillator's own reference (2026-11-12) — HIGH
> → changed by #48 (`C_dpt`) and #50 (dividers of 4.7 k): the oscillator moves `VBIAS_T` by
> 0.2 to 1.0 V pp now.

Roast R6 split the mid-rail reference into `VBIAS_R` (reverb, mixer) and `VBIAS_T`
(tremolo) "so LFO current on the tremolo reference cannot modulate the reverb stage" —
and left the **output buffer**, the last stage of the audio path, on `VBIAS_T`. The LFO
pulls its own frequency on that node through `R_lfo_fb2`, the Wien shunt arm and the
depth pot: **0.7–1.0 V pp** on a 100 k / 100 k / 47 µF divider. The buffer followed it.
New `spice/tran_tremolo_thump.cir` — the whole chain to the loudspeaker at its real DC
levels, with **no audio signal**:

| | as drawn | as built |
|---|---:|---:|
| LFO at the loudspeaker, tremolo running (any depth, including zero) | **0.37 V pp** | 8 mV pp |
| Footswitch pressed, depth at minimum (`C_drv` dumps 0.9 V into the rail) | **2.5 V pp** | 5 mV pp |

**Resolution:** `R_obuf_b` returns to `VBIAS_R`. No part added.
**Severity:** HIGH — sub-audio, so not heard as a tone, but it is cone movement and
headroom at any setting with the tremolo merely switched on, and an audible thump from
the footswitch.

## Issue 38 — The vactrol's DC-blocking capacitor charged its own node while the tremolo was off (2026-11-12) — HIGH
> → changed by #59, calculated again: 13 mV pp as built, 2.4 V pp without `R_tb`
> (`spice/results/tran_tremolo_thump.txt`).

`C_dc_blk` (10 µF electrolytic) holds off the 8.5 V of the mixer output; behind it,
`TREM_S` is tied to ground by the vactrol's LDR and nothing else. With the LED dark the
LDR is 50 MΩ, the capacitor's leakage has nowhere to go, and `TREM_S` creeps up with a
500 s time constant — to 3 V with a typical capacitor (0.1 µA), 7 V with one at its
data-sheet limit. The next time the LED lights, the LDR drops to 2 kΩ in milliseconds and
that charge goes through `R_trem1` into the audio:

| engaging the tremolo after a few minutes' pause | thump at the loudspeaker |
|---|---:|
| as drawn, typical capacitor (0.1 µA) | **8.2 V pp** |
| as drawn, leaky capacitor (1 µA) | **19 V pp** (rail to rail) |
| as built, ceramic at its worst-case insulation resistance | 38 mV pp |

**Resolution:** `C_dc_blk` = **2.2 µF 50 V X7R** (JLCPCB basic `C50254`; THT board: a
radial ceramic or box film — not an electrolytic), and **`R_tb` 220 k** from `TREM_S` to
ground. Depth 14.1 → 13.8 dB.
**Severity:** HIGH — a full-power thump from a footswitch.

## Issue 39 — Three nodes with no DC path (2026-11-12) — MEDIUM
> → changed by #50 (there was a fourth such node, the loudspeaker side of `C_out`), #57
> (`R_jb` and `R_g1` are 2.2 MΩ), #63 (both boards carry `R_jb` and `R_midb`, nothing is
> soldered to a jack or a switch) and #67 (the node `MRB_OUT` is gone, and `R_mrb_b` with it).

New `kicad/gen/offset_audit.py` walks the netlist for nets that reach a defined DC level
only through capacitors. Such a node drifts, and the first switch, plug or meter probe
that pins it sends the difference through the amplifier.

| node | between | what pinned it | fix |
|---|---|---|---|
| `MIDSW` | the open mid-cut switch and `C_res` | closing the switch: up to a 5.8 V, 0.3 ms click at the tone output | `R_midb` 1 M across the switch |
| `GUITAR_IN` | the jack tips and `C_in_pre` (nothing plugged in) | plugging in a guitar, ahead of ×210 … ×5250 of gain | `R_jb` 10 M to ground (input impedance 0.9 M) |
| `MRB_OUT` | `C_mrb_out` and `C_obuf_in` | a meter on its test point | `R_mrb_b` 1 M to ground |

Part 2 said of the mid-cut switch "an audio shunt sitting at mid-rail DC → no pop"; that
holds only while something keeps the far plate of `C_res` there. The SMD board has all
three resistors. **The THT board is full** (0.05 mm of column width left): there `R_jb`
goes across the lugs of input jack 1 and `R_midb` across the lugs of the toggle switch
(Part 3), and `TP MRB` should not be probed with the volume up.
**Severity:** MEDIUM — clicks, not damage.

## Issue 40 — Ground loops through the hardware: copper under the mounting screws, live tabs, wiring that bridges the star (2026-11-12) — HIGH
> → changed by #54 (tabs and heatsink), #58 (the grid was too coarse for these figures; those
> of the present boards are in `kicad/reports/loops-smd.md` and `loops-tht.md`), #61 (the THT
> board did have a closed ring) and #65 (the clips of the fuse holder are bare metal too). In
> the standard build a bare tab makes no hum that could be heard: only the ohmmeter finds it.

New `kicad/gen/loop_audit.py`. On the board itself it finds **no closed loop** in the
copper of any routed net (the rings the routers do leave now and then — 30 mm² in
`VBIAS_R`, 37 mm² in `TANK_IN`, 11 mm² at the reverb driver's output on three fresh
routings — are opened by the new ring step in `tidy_tracks.py`), and the big current
loops are small:
reservoir charging 5.2 cm² on the SMD board (11.4 on the THT board) =
0.02 µT at 10 cm, against the 1 µT and more of the mains transformer itself.
The loops are in the **hardware and the wiring**:

- **Ground copper ran to 0.55 mm from every mounting hole, on both outer layers.** A
  screw head, a metal standoff or a washer then bears on solder mask over ground copper
  — up to four chassis bonds nobody planned. Now a copper-free land of 3.8 mm radius
  round each hole on `F.Cu` and `B.Cu` (the inner plane is not touched).
- **The LM1875's tab is its pin 3, and since errata #32 pin 3 is power ground.** Bolted
  bare to a chassis that the input jacks also ground, it bridges the star. The silkscreen
  now says `TAB = PGND: MICA + BUSHING` under the IC (and `TAB = +17V: INSULATE` under the
  LM317).
- The solver puts numbers on the mistakes — one off-board connection added to the board
  as built, same charging pulses, same speaker current (SMD board as it is now, with the
  power-ground star of errata #43; hum at the speaker, standard / hot preamp; speaker
  current fed back through the grounds, hot preamp):

| | hum | feedback loop gain |
|---|---:|---:|
| as built | 13 / 21 µV | none |
| LM1875 tab bare on the chassis | **89 / 2054 µV** | −6.1 dB |
| metal speaker jack on the chassis | **69 / 1594 µV** | −17.2 dB |
| transformer centre tap also to the chassis | **10703 / 218598 µV** | −8.2 dB |
| chassis bonded twice (jacks AND the chassis pad) | **13 / 19 µV** | none |

**Severity:** HIGH for the wiring (hum tens to thousands of times higher, and speaker
current in the input ground within a few dB of oscillation with the hot preamp option),
MEDIUM for the mounting holes.

## Issue 41 — Loops that close off the board: the reverb tank's two shields, jack sleeves, a second chassis bond (2026-11-12) — MEDIUM (design change on the SMD board)
> → changed by #68: "DIN pins 4-6" in the table are pads 4 to 6 of `FS1`, not pins of the plug.
> → changed by #63: both boards have `R_tg` now. Solder both shields, on both boards. The
> figures of the present boards are in `kicad/reports/loops-smd.md` and `loops-tht.md`.

A stray field drives a current round any closed ground loop; where that current shares
a conductor with a signal, its drop is amplified. `loop_audit.py` solves the board for a
current between each pair of off-board ground pads and adds the off-board conductor
that is in series with the signal. For a reference field of 1 µT at 50 Hz through
100 cm² of loop (3.1 µV; a toroid at 10–15 cm — an EI-core transformer is 10–50 times
that), at the loudspeaker:

| loop, if it is closed | SMD board | THT board | keep it open by |
|---|---:|---:|---|
| two input-jack sleeves joined by a metal panel | 332 µV (8310 hot) | 331 µV (8280 hot) | non-insulated jacks: ONE sleeve wire to the board (the panel joins the sleeves); insulated jacks: all three |
| input jack 1 and the FX jack sleeves joined by the panel | 336 µV (8363 hot) | 330 µV (8267 hot) | as above |
| the two reverb-tank cable shields joined at the tank (4FB2A1C: both connectors grounded) | 7 µV (7 hot) | 903 µV (902 hot) | solder only the OUTPUT cable's shield at the board (pad 4) and leave the input shield open at this end; run the two cables together |
| chassis bonded at the input jacks and again at the chassis pad | 327 µV (8008 hot) | 311 µV (8176 hot) | ONE chassis bond: the jacks if they are not insulated, otherwise the chassis pad |
| footswitch cable shield / DIN shell on the chassis | 62 µV (1442 hot) | 31 µV (1426 hot) | DIN pins 4-6 are the pedal's commons; do not tie them to the connector shell |
| volume-pot case soldered to its ground lug (case on the panel) | 54 µV (1434 hot) | 44 µV (1363 hot) | do not solder pot lugs to pot cases; the panel already holds the cases at chassis potential |
| reverb-pot case soldered to its ground lug | 46 µV (1411 hot) | 13 µV (1385 hot) | as above |

The largest by far is the **reverb tank**: the 4FB2A1C grounds both its connectors to
the tank chassis (grounding code "A"), so the two cable shields and the board are a
closed turn, and its current returns along the output cable's shield — in series with
a millivolt signal ahead of ×575.
**Resolution (SMD board):** the input-cable shield pad (`REV1` pad 2) returns to ground
through **`R_tg` 10 Ω** — 250 times the resistance of a shield, so the loop is open for
hum, while the drive coil keeps its return (through the output shield with an "A" tank,
through `R_tg` with an insulated-input one). **THT board** (no room): solder only the
output cable's shield (pad 4). Everything else in the table is a wiring rule; Part 3
has them in one list.
**Severity:** MEDIUM — hum that depends on how the cables happen to lie.

## Issue 42 — Geometric offsets: tracks that reached their pads off-centre; two faults in the completion router (2026-11-12) — LOW
> → changed by #57 (do not order 1 oz inner copper, it is another stack-up) and #61 (one
> closed ring escaped this pass).

New `kicad/gen/tidy_tracks.py`, run after routing and stitching:

| on the boards as committed on 2026-11-12 (SMD / THT) | before | now |
|---|---:|---:|
| track ends that land in a pad but not on its centre | 15 / 25 | 0 |
| … of those, touching the pad with the rounded end cap only | 2 / 0 | 0 |
| track ends inside a via, off its centre | 6 / 0 | 0 |
| largest offset | 0.93 / 1.28 mm | 0 |

KiCad's connectivity and DRC only ask whether copper overlaps, so none of this was an
error. It is a neck narrower than the trace at the joint, and a trace that stays behind
unnoticed when a part is moved. The pass adds a short segment from each such end to the
centre (never wider than what it lands on), removes via escapes the router did not use,
opens closed rings, and lets KiCad's DRC veto every change. `min_connection` 0.2 mm is
now a board constraint (no copper neck narrower than that anywhere).
Placement file: all 107 SMD footprint origins are the centre of their pads
(0.000 mm) and every part sits at a multiple of 90°; the rotation offsets applied for
JLCPCB (SOT-23 +180°, everything else 0°) are the usual ones and still need the
placement preview.

Found on the way, in `finish_routes.py`:
- it kept only the 0.35 mm *hole* clearance from a pad that is not flashed on the inner
  layer, where KiCad also applies the copper clearance of the two nets (a 1.5 mm
  `PA_OUT` track 0.43 mm from a signal pad's hole: an `hc_to_signal` error on one
  candidate, caught by the DRC gate);
- it could put a via right beside a through-hole pad of its own net, leaving a sliver
  between the two. A through-hole pad is a via: none within 0.2 mm now.

And in the routing: twice in three runs the autorouter boxed the bias divider's `+33V5`
pad in with a `PA_OUT` trace. Small parts that only tap a high-current net (the bias
divider, the feedback resistor, the star link, the bridge snubbers — 11 pads) now get
a via and a 0.5 mm stub **before** routing (`stitch.fanout_taps`); unused ones are
removed afterwards.

Supply-trace voltage drops at the DC operating point (`reports/offsets-*.md`): +17 V
rail at most 3.22 mV down at any consumer (SMD), reservoir to the LM1875
24.6 / 29.7 mΩ supply / return. The power traces on the inner layer are 0.5 oz copper:
order 1 oz inner copper if the amplifier is to run at full power continuously.
**Severity:** LOW.

## Issue 43 — Power ground was a star only by luck: the charging pulses shared a trace with the amplifier's return (2026-11-12) — MEDIUM
> → changed by #58: calculated on the tracks themselves, limit 1 mΩ. The last column of the
> table came from a grid that was too coarse.

Errata #32 made power ground (`PGND`) a net of its own, joined to signal ground at one
point. *Inside* that net nothing was decided: an autorouter joins the pads of a net in
whatever order is shortest. `loop_audit.py` now drives 1 A of charging current from the
transformer's centre tap to the reservoir's minus pad and reads how far the other
power-ground pads move against that pad — the copper they share with the pulses:

| board | shared with the LM1875's pin 3 | shared with the star link | hum if the tab touches the chassis (standard / hot preamp) |
|---|---:|---:|---:|
| SMD as committed on 2026-11-12 | 0.1 mΩ | 0.1 mΩ | 84 µV / 2.0 mV |
| THT as committed on 2026-11-12 | 0.09 mΩ | 35.66 mΩ | 5.5 mV / 295 mV |
| SMD, routed again | 14.84 mΩ | 51.34 mΩ | 22.6 mV / 464 mV |
| THT, routed again | 0.09 mΩ | 46.58 mΩ | 7.3 mV / 360 mV |
| **now, SMD** | **0 mΩ** | **0 mΩ** | **89 µV / 2.1 mV** |
| **now, THT** | **0 mΩ** | **0 mΩ** | **61 µV / 1.9 mV** |

As built none of this is audible — the star link is still the one connection, and the hum
figure is the same 13 µV on every board in the table. It decides how bad a *fault* is: a
punctured mica washer, or the bare tab of errata #40, makes the tab a second ground at a
place that moves by tens of millivolts with every charging pulse. One board in four had
come out right by chance.

![Power ground before and after](power-ground-star-before-after.png)

**Resolution:** `stitch.split_ct()` — while the routers work, the rectifier's side of
power ground (centre tap, bridge link, the two snubbers on it) is a net of its own,
`PGND_CT`, with one locked 2.5 mm run on the inner layer to the reservoir's minus pad
(49.8 mm on the SMD board, 74.9 mm on the THT board), laid before anything else.
Two nets cannot share copper. `stitch.join_ct()` then adds the last 3 mm into the pad and
makes it `PGND` again: the finished board has the schematic's netlist and a power ground
that is a star **at the reservoir** by construction. `verify.py` holds it there (at most
2 mΩ shared).
Also new in the tidy pass: the inner ground plane could be left with a strip of copper
0.14 mm wide between the clearances of two vias (KiCad's `connection_width` warning names
the zone, not the place). `tidy_tracks.close_necks` finds such necks and joins the two
openings with a 0.6 mm no-pour dot.
**Severity:** MEDIUM — fault tolerance, not as-built performance.

## Issue 44 — The LM1875's leads stand in two rows, its footprint had one (2026-12-23) — HIGH
An `LM1875T/NOPB` comes with formed leads. Leads 1, 3 and 5 stand 8.24 to 8.70 mm from the
back of the tab, leads 2 and 4 at 4.47 ± 0.23 mm (TI SNAS524A, p. 16, drawing NDH0005D).
They are 1.70 mm apart, and one lead is at most 1.02 × 0.63 mm, 1.20 mm from corner to
corner. Both boards had five 1.1 mm holes in one straight line and called the package
"inline". Found by holding every package, lead by lead, against the drawing in its data
sheet. The chip would have gone in only after somebody had straightened five short, stiff
leads right beside its case.

**Resolution:** new footprint `TO-220-5_StaggerOdd_P3.4x4.0mm_Vertical_LM1875`: two rows
4.0 mm apart, 1.3 mm holes. The chip now stands at the edge of the board with its tab
outwards, so that a heatsink with a flat back fits against it (#54). Order exactly
`LM1875T/NOPB`; the endings `/LF02` and `/LF05` are formed differently. `verify.py` holds
the place and the size of every hole of such a package against the typed-in drawing (rows
"packages").
**Severity:** HIGH — the power amplifier did not fit on either board.

## Issue 45 — The guide allowed lifting the mains earth through a capacitor (2026-12-23) — CRITICAL (text)
Part 1 said: "A ground-lift, if used for hum, must keep the chassis grounded through a
100 nF/400 V safety capacitor." The line above it said the opposite. 100 nF is 26 kΩ at
60 Hz. If the insulation of a mains wire or of the transformer fails, 4.5 mA flow to earth
through it (7.2 mA at 230 V, 50 Hz), and the T800 mA fuse is only sure to open at about
1.7 A. So the fuse holds, and the chassis, the jacks and the strings of the guitar stand
at mains voltage.

Part 1 named a fuse and a three-wire cord. How the mains side is wired stood nowhere, nor did a
warning of two mistakes with the transformer: a 48 V winding without a tap together with
`JP_BR`, and the tap exchanged with one end. Each puts more than 60 V on capacitors made for
50 V (calculated). A series lamp does not prevent it, because the board draws too little.

**Resolution:** [Part 3](03-wiring-harness.md) begins with the mains side. The earth has a
stud of its own and is never lifted or interrupted, not even through a capacitor. The fuse
is in the line wire: T800 mA at 120 V, T400 mA at 230 V. The transformer is measured
before the board is connected. From the earth pin of the plug to the sleeve of input 1
there must be less than 0.5 Ω. No script can check this. Your meter can.
**Severity:** CRITICAL — danger to life.

## Issue 46 — Op-amp inputs outside their range: the output turns over (2026-12-23) — HIGH
A TL07x is specified for inputs down to 4 V above its negative supply (TI SLOS080W, 5.8;
typically it works down to 3 V). Below that the output of the older type does not clip, it
jumps to the other rail. With one 17 V supply and the signal round 8.5 V that leaves 4.5 V
of swing, and the followers of this circuit got more. In the simulation IC3's input buffer
left the range from 0.4 V peak of guitar, at any volume setting; its output buffer from
0.22 V with BASS full up. The input of the tank driver went down to 0.9 V, that of the output
buffer IC2-B to 2.4 V. It would have been a crackle on hard notes, with some op-amps and not
with others. Found by comparing the swing at every op-amp input with the data sheet; the
simulations until then had looked at the outputs only.

**Resolution:** each of these inputs gets half the signal (`R_ina` / `R_inb` 100 k,
`R_drvser` / `R_drvbias` 220 k, `R_rf3` / `R_obuf_b` 100 k), and the gain sits behind it:
4 in IC3-D (it was 2 in IC3-B), 22 in the tank driver, `R_mixfb` 180 k in the summer.
`C_drvin` is gone. With 1 V peak from the guitar and everything full up the inputs stay
between [4.25 V](../spice/results/full_amp.txt "range.lowest =") and
[12.30 V](../spice/results/full_amp.txt "range.highest ="). The price is 0.7 dB more hiss.
With both `C_s1` and `C_s2` fitted IC3's input still comes down to
[3.2 V](../spice/results/tran_preamp_headroom.txt "build=both_caps in=0.5 V pk ... down to"):
inside the typical range, outside the guaranteed one.
**Severity:** HIGH — audible with a normal guitar.

## Issue 47 — The reverb tank is a coil, not a 1475 Ω resistor (2026-12-23) — MEDIUM
1475 Ω is the impedance of the 4FB2A1C's input at 1 kHz. What is in there is a coil: 200 Ω
of wire and 0.23 H. The simulation had used a resistor and could not show what a coil
does. With `R_drv3` = 10 Ω it resonated with `C_rev1` at 330 Hz:
[+15.6 dB](../spice/results/ac_reverb_driver.txt "response R_drv3=10 ... peak=") against
1 kHz, 30 mA peak in a coil rated for 6 mA, and 15 dB less at 5 kHz, where the splash is.
The reverb would have been boomy, dull and overdriven.

**Resolution:** `R_drv3` is 1 k. It drives a current into the coil instead of a voltage:
[+3.4 dB](../spice/results/ac_reverb_driver.txt "response R_drv3=1k ... peak=") at 330 Hz and
6.3 mA peak at full output, 6.7 mA when the driver clips. `R_wetmix` 30 k (it was 100 k)
gives the level back. The treble still falls, by 12 dB at 5 kHz: that is the coil. Checked
in `spice/ac_reverb_driver.cir`, with limits in the gate.

Before you connect the tank of the old amplifier, measure its input with an ohmmeter. About
200 Ω is right. Anything from under 1 Ω to about 60 Ω is another type and gives next to no
reverb: use a 4FB2A1C.
**Severity:** MEDIUM — a poor reverb, no damage.

## Issue 48 — Tremolo: a rest of it at zero depth, and an oscillator with hardly any margin (2026-12-23) — MEDIUM
**(a)** The cold end of the DEPTH pot stood on `VBIAS_T`, and the oscillator's own current
moves that node. With DEPTH at zero 1.7 dB of tremolo were left at medium speed and 6.4 dB
at the slowest (simulated with the values of that time). Without a pedal nothing could
switch it off. The old simulation only ever ran with the pot full up.
**(b)** The oscillator had a gain of 3.13, and it needs 3 with perfect parts. 13 % of
mismatch between the two arms of its network stops it; two gangs 10 % apart with two 10 %
capacitors can come to that, and then it dies within 11 s. The old check counted zero
crossings, and a dying oscillation has those as well.

**Resolution:** the pot's cold end rests on a capacitor of its own, `C_dpt` 100 µF:
[0.1 dB](../spice/results/tran_tremolo_depth.txt "settled speed=0.85 depth_pot=0 | ... DEPTH=")
are left, 0.9 dB at the slowest speed. `R_lfo_fb2` is 3.9 k: gain 3.56, and the worst case
starts by itself and reaches 2.2 V peak (`spice/tran_tremolo_lfo.cir`).

What to expect now: 0.58 to 10.2 Hz and about
[16 dB](../spice/results/tran_tremolo_depth.txt "settled speed=0.85 depth_pot=1 ... DEPTH=") of
depth at medium speed, 11 to 21 dB from one vactrol to the next. Too shallow: make `R_e`
smaller (330 or 220 Ω). `LED_rate` is no indicator: with 14 µA on average nobody sees it
blink. Look at test point `LFO` with a meter: it wanders between about 5.6 and 11.4 V. With one
of the two limiter LEDs turned round, one half of the swing is not limited: `LFO` then rises to
14 V (`LED_rate`) or falls to 2 V (`LED_lim`), simulated. The tremolo gets lopsided and deeper;
nothing is damaged. Both have a printed `K` now.
**Severity:** MEDIUM.

## Issue 49 — Decoupling: the distance was measured in a straight line (2026-12-23) — MEDIUM (board)
The gate printed "25 mm" from the LM1875 to its 100 nF on the THT board. Along the copper
it was 114 mm of supply track, past the reservoir, and 20 mm of return: a loop of 12 cm²
with 17 to 20 nH. At 5.5 MHz that is 0.6 to 0.7 Ω, where the capacitor itself has 0.3 Ω
(calculated). On the SMD board it was 31 + 21 mm. The data sheet wants this capacitor "as
close as possible" to the chip and names the layout as the usual cause of oscillation
(SNAS524A, p. 7). Whether this layout would have oscillated is not known. IC1 and IC2 had
no 100 nF of their own; the nearest one was 28 to 77 mm away along the rail. Found by
following the tracks on the finished board files.

**Resolution:** `C_byp1` sits right across pins 5 and 3, with about a millimetre of copper on
each side, `C_byp2` (47 µF now) close beside it. `C_byp3`, `C_byp4` and `C_byp5` stand at the
supply pins of IC3, IC1 and IC2. A short distance alone is not enough: the autorouter joins the
pads of a net in any order, and with `C_byp3` 14 mm from its pin it once went 50 mm round. On the
THT board that track is laid before the router runs. `loop_audit.py` measures both ways along the copper and the area between
them; figures and limits are in section 3 of `kicad/reports/loops-smd.md` and `loops-tht.md`.

If you have a THT board of November 2026: solder a 100 nF directly between pins 3 and 5 on
the solder side.
**Severity:** MEDIUM — the layout the data sheet warns of.

## Issue 50 — A bang in the loudspeaker at switch-on (2026-12-23) — HIGH
> → changed by #66: the bang after a short power cut is cured on the board. No waiting, no relay.

The first simulation of the whole amplifier with its supply (`spice/full_amp.py`) showed
28 V at the loudspeaker for 15 ms at every start from cold. The LM1875 begins to amplify a
third of a second after the mains comes. `C_gain` (22 µF, charged through 22 k) was still
nearly empty then, and the output ran to the rail. The op-amps added a second bang: their
mid-rail dividers of 100 k took 2.4 s, so their inputs came into range (#46) with a step of
10 V, long after the LM1875 was awake.

**Resolution:** `R_fb` 220 k, `R_gain` 10 k, `C_gain` 2.2 µF, close to the data sheet's own
single-supply circuit: same gain, same corner, charged ten times more easily. The mid-rail
dividers are 2 × 4.7 k and up after 0.1 s. From cold
2.9 V are left, 4.2 V in the worst
variant: a soft thump. `R_spk_bl` 1 k keeps the loudspeaker side of `C_out` at 0 V; without it
16 V stood there and waited for a loudspeaker to be plugged in. The price is 5 to 11 degrees
of phase margin (#35).

**The bang after a short power cut is still there.** If the mains comes back after 2 to 12 s,
the supplies are half empty: 14, 23, 22, 11 and 9 V after 2, 3, 4, 6 and 12 s, up to
25 V in the worst variant.
VOLUME at zero does not help. Three remedies on the board were simulated, and none works: a
diode from `C_bref` to the rail, a transistor that empties `C_bref` when the mains goes, a
slowly rising limit at the input of the LM1875. What helps: **after switching off wait half a
minute before switching on again**, or a relay module for loudspeaker protection between
`C_out` and the loudspeaker.
**Severity:** HIGH for an old loudspeaker; the electronics do not mind.

## Issue 51 — Supply faults that no fuse would clear (2026-12-23) — HIGH
F1 does not see a short behind the 100 Ω resistor `R_27V`: it draws 0.3 A, and the 1 W resistor
would have stood at 9 to 10 W for as long as the amplifier was on. The likeliest parts to
cause it sat right there: two tantalum beads, a type that fails short. A shorted `C_zobel` was
the same trap: 13 to 20 W in an ordinary 10 Ω resistor, and 2.0 to 2.4 A through F1, which it
holds for an hour. And `R_bleed`, which should empty the reservoir, returned to signal ground:
with a ground link open it did nothing. Found by simulating one shorted or open part after the
other.

**Resolution:** `F2`, a resettable fuse (Bourns MF-R010, normal load 24 mA), stands before
`R_27V` and opens after about
[9 s](../spice/results/full_amp.txt "fault.VREG_IN_short.120V.F2_trips_after =") at 120 V, 7 to
25 s in all cases calculated. No tantalum is left. `C_zobel` is a film type and `R_zobel` a
fusible resistor that burns open without a flame. `R_bleed` lies across `C_main`, on power
ground: below 1 V about three minutes after switching off.

Two values are there for a probe that slips. `C_reg_out1` is 22 µF of aluminium and not more: when
`VREG_IN` is shorted, it discharges backwards through the LM317, with 47 µF at 11 to 17 A
(calculated). Up to 25 µF such a chip takes that without a protection diode (TI SNVS774Q, LM317-N,
section 8.4). `R_mixp` 1 k is new. It stands before pin 5 of IC1, the only op-amp input that lay
straight on a reference capacitor (`C_vbr`). With +17 V shorted, that capacitor would have driven
0.2 to 2 A through an input made for 10 mA. Now it is 8 mA (simulated).

**Not cured:** a shorted `C_out` puts
[12.2 V](../spice/results/full_amp.txt "fault.C_out_short.120V.loudspeaker =") DC on the
loudspeaker, 23 W, and F1 is too slow for that. You hear a loud hum and see the cone stand
out: switch off at once. Only a relay module for loudspeaker protection would do it for you.
If the LM317 loses its ADJ connection, +17 V rises to 25 to 32 V: that is why this rail is
read before the op-amps go into their sockets.
**Severity:** HIGH — two resistors that would have glowed until somebody pulled the plug.

## Issue 52 — The drain target of 8 to 9 V was wrong (2026-12-23) — HIGH (text)
Several documents told the builder to change the source resistors until the drains of the
JFETs read 8 to 9 V. That fits a stage with a bypass capacitor. Since #28 `C_s1` and `C_s2`
are left out, and then the source resistor sets the gain as well. Both stages together
(`spice/results/sweep_preamp_bias.txt`):

| JFET | Source resistors | Drain | Gain | Distortion at 0.2 V peak |
|---|---|---:|---:|---:|
| typical | **2.2 k** | 12 V | 20.7 dB | 1.1 % |
| typical | 1 k ("trimmed") | 8.4 V | 31.6 dB | 6.9 % |
| weak | **2.2 k** | 14.9 V | 19.9 dB | 3.8 % |
| weak | 100 Ω ("trimmed") | 8.6 V | 50 dB | 75 % |

The trimming would have brought back the fault that #28 had removed.

**Resolution:** leave `R_s1`, `R_s2` and `R_rec2` at 2.2 k. A drain between 8.5 and 14 V is
right. 14 to 15 V is a weak JFET that still works. Below 8.5 V fit 3.3 k, and 4.7 k if that
is not enough. Above 15 V fit another JFET, never a smaller resistor. A J113 works by the
same rule (22 to 24 dB with 2.2 k), a J112 does not.
**Severity:** HIGH — nothing wrong on the boards, but the text led to an amplifier without a
clean sound.

## Issue 53 — The MID CUT switch takes the hole of a mains switch (2026-12-23) — HIGH (text)
The MID CUT toggle goes into the hole of the original line-reverse switch. On amplifiers of
that time this switch chose which of the two mains wires a small capacitor tied to the
chassis. (That is common practice; nobody has opened this amplifier yet.) After sixty years
such a capacitor can be a short circuit from the mains to the strings. The documents called
the hole free and did not say that anything has to come out of it.

**Resolution:** [Part 3](03-wiring-harness.md) says it, and the row `SW_MID` of the parts list
points there. The switch, all its wires and any capacitor from it or from the line to the
chassis come out. Nothing at mains potential may remain at that place, and the two wires of
the toggle keep away from the mains entry. The toggle on the list is a change-over type with
three lugs: use the middle one and one outer one, and never join the two outer ones.
**Severity:** HIGH — with an earthed chassis the fuse opens; without one it is a danger to
life (#45).

## Issue 54 — Two live tabs, contradicting texts, and a heat simulation without its pulses (2026-12-23) — MEDIUM
The tab of the LM1875 is its pin 3, power ground. The tab of the LM317 is its output, +17 V.
Part 3 said to insulate both. Part 5 said that an LM1875 bolted bare to a grounded heatsink
saves 6 K, and that the LM317 may be bolted to the chassis, which would short the +17 V. And
the thermal deck had never applied its pulses: ngspice wrote "Cannot alter parameters" into
the results file and went on, so the 113 °C quoted for a set of loud songs belonged to a
constant load.

**Resolution:** one rule for each part.
- **LM1875:** insulating pad and shoulder washer. Then the meter: tab to heatsink open. Do
  not rely on your ears; in the standard build a bare tab makes no hum that could be heard.
- **LM317:** stands free on the board, takes 0.33 W, needs no heatsink, and nothing may touch
  its tab.
- **Heatsink for the LM1875:** flat back, fins on one side only, 4 K/W or better
  (`HS_LM1875` in the parts list). It is fastened to the chassis before the chip is soldered:
  five thin leads must not carry it. With 4 K/W in air of 40 °C the chip reaches
  [106 °C](../spice/results/tran_thermal_lm1875.txt "loud_set ... highest=") in ten loud minutes
  and 116 °C with the worst endless tone. The limit is 150 °C.

**Severity:** MEDIUM — a dead +17 V rail and a burning `R_27V`, or a ground loop.

## Issue 55 — Radio and static on the lines that leave the board (2026-12-23) — LOW
> → changed by #67: the MRB line of the pedal carries DC only, behind a filter of its own.

Errata #24 put RF filters at the two antennas, the guitar cable and the tank cable. There is
a third: with the MRB filter switched on, the footswitch cable hangs on the input of the
output buffer IC2-B, through `C_mrb_out`. And two lines that people touch, the tip of the
input jack and the tremolo line of the pedal, ended at the gate of a JFET and at the base of
a transistor with nothing against static discharge. Found by following every wire that
leaves the board to the first semiconductor behind it.

**Resolution:** `R_rf3` 100 k with `C_rf3` 100 pF at the input of IC2-B, corner 32 kHz (the
resistor is half of the divider of #46 as well). On the SMD board also two 5 V diodes of
20 pF, placed by JLCPCB: `D_in` behind `C_in_pre`, where a pedal's DC cannot reach it, and
`D_fst` on `FS_TREM`. The THT board has no such diodes. `FS_REV` cannot have one on either
board: up to 6 V of audio stand on it.
**Severity:** LOW — a precaution; no calculation says that it was needed.

## Issue 56 — Vactrol: the text named the wrong lead (2026-12-23) — MEDIUM (text)
Pad 1 is the cathode of the vactrol's LED on both boards, and that is right (#25). The parts
list and the footprint called it "the marked lead". The VTL5C1 that is still made, by Xvive,
carries one mark, `LED+`, and that is the anode (maker's data sheet, p. 2). Whoever followed the
text would have fitted the part the wrong way round: 16 to 19 V in reverse across a diode made
for 3 V (simulated), and no tremolo at all. Found by comparing the text with the maker's
drawing.

The bevelled corner of the case is no mark either. PerkinElmer's drawing puts it at the cathode,
and the printed outline followed that. A photograph in a data sheet of Xvive shows it beside the
`+`, and on the parts that dealers sell today it is at the cathode.

**Resolution:** the printed outline has no bevel any more. `K` stands at pad 1 and `+` at pad 2,
and the lead marked `+` goes to the `+`. No mark, or only a coloured dot: find the anode with a
diode tester before you solder.

The body of the Xvive part may be 15.0 mm long. The holes of its two ends are now 17.78 mm apart
(it was 15.24 mm). Hold each lead with pliers beside the body while you bend it.
**Severity:** MEDIUM — no tremolo, and perhaps a dead vactrol.

## Issue 57 — Parts that do not fit, do not exist or are something else (2026-12-23) — HIGH (data)
The gate opened JLCPCB's half of the order only. The list the builder buys from was compared
with nothing. Found by looking up every number and holding every size against its footprint:

| Part | The list said | What that is | Now |
|---|---|---|---|
| `F1`, holder | 534-3557 | a clip for car fuses | two Keystone 3517 (#65) |
| `C_main` | EEU-FC1H472, "or 2x2200uF" | does not exist; the board has one place | Rubycon 50PK4700MEFC18X40 |
| `C_filt1`, `C_filt2` | EEU-FC1H102 | 16 mm wide, leads 7.5 mm apart; the holes are 5 mm apart | Nichicon UVY1H102MHD |
| `BR1` | "or 4x 1N4007"; Part 2: KBU4M | no holes for either | KBP410G only |
| JFETs | also LSK170 and J112 | LSK170: gate in the middle. J112: can need more bias than there is | J113 only |
| `R_bleed` | 10 k 5 W | real body 0.2 mm from `R_27V` | 10 k 1 W |
| LEDs | 160-1127-ND | 5 mm type in a 3 mm place | Lite-On LTL-4221N |
| Speed pot | "dual 250 k linear" | the one Digi-Key has is a blend pot; the oscillator would stop over most of its travel | Alpha RV16A01F-41-15R-B250K |

The sockets and the LM317 had dead order numbers, some 23 parts had none. Three kinds of holes
were too tight for the thickest lead allowed: LM1875 (#44), LM317 (1.1 → 1.3 mm) and, on the
THT board, the JFET places for the pins of the adapters (0.75 → 1.0 mm). On JLCPCB's side the
10 MΩ chip `R_jb` had fallen from 56,192 to 55 pieces (now 2.2 MΩ, `R_g1` too), JLCPCB had
dropped the order-number text in May 2026 (it is off the boards), and the README offered 1 oz
inner copper together with JLC04161H-7628, a stack-up that has 0.5 oz inside.

**Resolution:** `hand_parts.py` holds maker's number, order number and real size of every part
bought by hand; lists, order READMEs and drawings are made from it, and `order_checks.py`
compares them with the board. The THT board has an order package now, `production/tht/`.
**Severity:** HIGH — a second order at best, the wrong part in the right holes at worst.

## Issue 58 — The gate passed four of ten planted faults (2026-12-23) — HIGH (script)
"90 of 90 checks passed", said the report, and the README and the order checklist with it. A
test exchanged every pair of terminals, moved every terminal to another net of its sheet,
left out every part and shifted the decimal point of every value, one at a time. On the SMD
board 358 of 897 such slips went through, on the THT board 351 of 865. One of them was an
LM1875 with its two inputs exchanged. Schematic and board come from the same function, so
comparing one with the other finds nothing that is wrong in both. The copper checks let power
tracks of 0.25 mm pass, and any crosstalk. After a crash the report of the board before stayed
in place.

**Resolution:** a table typed from the data sheets and not from the netlist
(`golden/by_hand.txt`), an accepted reference of the whole design (`golden/smd.json`,
`golden/tht.json`), drawings of the packages, ratings, and tracks followed as tracks
(`track_graph.py`). A report says INCOMPLETE until the last check has ended, and it names the
board file by its checksum. `gate_selftest.py` plants well over 100 faults on each board. It fails
if one of them goes unnoticed, and also if a row of the gate never turned red: such a row proves
nothing. With `--random` it tries the slips of the old test on the finished boards: 0 of 939 and
0 of 918 go through. Leaving the simulation decks aside, 104 values on each board that are wrong
by a factor of ten stand out only against the accepted reference. So read every line of the
difference before you accept a new one.

No wiring fault had slipped through on the two boards. In #44 and #46 to #51 the netlist was
as intended, and the intention was wrong. No table finds that.

**What a second review still got past the new gate.** It planted 71 more faults, and 16 that
matter went through. The main ones:

- The order package was compared with a second export by the same script. Two exchanged copper
  layers looked right, because both exports had them.
- A wrong LCSC number beside the right part number. JLCPCB fits what the number stands for.
- An opening in the solder mask changed for the whole board, or the thermal spokes switched off.
- A change in `gen_kicad.py` after which nobody had built the board again.
- A number changed by hand in `full_amp.txt`.
- Two order numbers exchanged in the list of the parts you buy yourself.

Besides, a gate that stopped at its start left the old "all passed" report in place.

**Resolution:** all 16 are caught now, and `gate_selftest.py` plants faults of the same
kinds. The gate draws the copper from the Gerber files themselves, joins it by the holes of the
drill file and compares it with the nets of the schematic, as a board maker's electrical test
does. The LCSC number of every part that JLCPCB fits is compared with the answer of its catalogue
(`kicad/gen/jlc_snapshot.json`). The shops' numbers of the parts you buy yourself belong to the
accepted reference. The gate writes INCOMPLETE into its report before it does
anything else. `spice/run_all.sh` had also accepted a deck that printed no result at all; it says
so now and fails. None of the decks was affected.

**What a third look found** (24 December 2026), with about 50 faults more:

- The order options in the package's README (thickness, stack-up, sequence of the layers) are
  words in `fab_jlcpcb.py`. The README was compared only with a second one from the same script.
  The gate now compares the options with the board. They had been right.
- Net classes, clearances and notes that were changed in `gen_kicad.py` and not built. The gate
  now compares all three with what that script writes today, and also the voltages printed beside
  the test points with the simulation. It does not compare symbols and library tables: a change
  there that is not built alters nothing on the boards.
- Twice the gate failed a good board. On a desktop that is not in English KiCad wrote its
  report in the other language: `gate.py`, `check.sh` and `build.sh` now ask it for English. And
  after somebody had saved a sheet in KiCad: it then adds two of its own default levels to the
  project file, and they stand in it from the start now.

**Still open:** the accepted reference shows when a shop's order number changes, not whether it was
right in the first place; no script can ask the shops. The numbers were read on the shops' own
pages. When you order, compare the maker's part number in the shopping cart with the list.
**Severity:** HIGH as a process fault, none on the boards.

## Issue 59 — Simulations that could not show the faults (2026-12-23) — MEDIUM
The decks answered the question they were built for and no other:
- the tank was a resistor (#47), the oscillator was judged by its zero crossings (#48), the
  vactrol was one curve;
- the LM1875 had a gain-bandwidth of 2.5 MHz and 18 V/µs, the data sheet says 5.5 MHz and
  8 V/µs; its own supply rejection was missing, the largest path for hum with a poor chip;
- the recovered LTspice netlist had `R_gain` and `C_gain` in parallel, which would put the
  output at the supply rail;
- the MRB deck fed the filter from an ideal source, up to 6 dB too good; the noise deck
  started from a build nobody gets by default;
- the supply was a fixed voltage, so nobody saw it sag, start or fail;
- ngspice ends with "success" after errors, and the gate read 9 of the 22 results files;
- the worst heat in the LM1875 was simulated into a resistor. A cold loudspeaker of 8 Ω has only
  6.5 to 6.8 Ω between 400 Hz and 1 kHz: 8.3 W at 120 V mains and 10.0 W at 132 V, not 7.1 and
  8.6 W. Once the voice coil is warm the 10 W fall to about 9. The heatsink on the parts list was
  large enough for either;
- the two LEDs that limit the tremolo oscillator had the model of the vactrol's LED. The ones on
  the parts list need 0.15 V more, and that makes the tremolo 1 dB deeper;
- the noise was summed over a coarse grid of frequencies, which missed a resonance: 0.86 mV with
  VOLUME and REVERB full, not 0.70 mV.

**Resolution:** 14 signal decks are rewritten for the present circuit, and the gate compares
their values, models and wiring with the schematic. Every deck has limits, and
`spice/run_all.sh` fails at any message ngspice prints about an error.
`spice/full_amp.py` simulates the whole amplifier from the exported schematic, supply
included. The figures that moved most: the output is 9.7 W at 120 V mains and not 12, because
the supply sags (11 W at the start of a note). The hiss is 0.52 mV, 84.5 dB below that. A number
in a document that links to a results file is compared with it by the gate.
**Severity:** MEDIUM — wrong answers that looked like proof.

## Issue 60 — The Class-A sheet had fallen behind the circuit (2026-12-23) — LOW
`power_amp_classa.kicad_sch` was a copy of the power amplifier, made in June and corrected by
hand since. The copy had missed the ripple filter of the bias divider (#21), the separate
power ground (#32) and the voltage ratings of #36, and it still had the old feedback values
(#50). In the simulation it hummed with 0.35 to 0.45 V rms at the loudspeaker. It put the
0.5 A of its current sink on signal ground, and nothing said that the tab of its LM317 is
live. The document beside it called the sheet a drop-in replacement, which it cannot be: no
board has a place for the sink and its 16 W of heat. And it quoted the distortion of a bare
transistor stage without feedback as if it were that of the LM1875.

**Resolution:** the sheet is drawn by the same functions as the power amplifier of the boards
(`output_stage()`, `speaker_and_star()` in `gen_kicad.py`), so it cannot fall behind again.
It is marked "exploration only: on neither board", the sink returns to power ground, and the
live tab is written beside the part. Hum in the same model: 0.23 mV rms.
**Severity:** LOW — on no board. For somebody who had built it, HIGH.

## Issue 61 — The build tools reported success when they had failed (2026-12-23) — MEDIUM (script)
Found by breaking things on purpose and looking at what the scripts said:
- With open links or rule errors left on the board `build.sh` went on and made the order
  package, before the gate had run. `check.sh` always ended with exit code 0, and when KiCad
  failed it read the report of the run before. A board too small for its parts was written
  with parts lying on each other.
- "ERC: 0 violations" could not have been anything else: every pin of every symbol was
  declared passive. Two op-amp outputs tied together gave no message.
- The generator drew new random identifiers at every run, and the board carried none. KiCad's
  "Update PCB from Schematic", which the build notes offered, would have put all 191 (182)
  parts beside the routed board a second time.
- One unused file more or less in a footprint library changed the order in which the autorouter
  got the nets. After two unused footprints had been deleted, the THT board missed a layout rule,
  with every part in the same place. `build.sh` gave up after the second complete board, with
  one of its four tries left.
- A closed ring in the power ground of the THT board, 33 mm² at `C_zobel`, went unseen. The
  frame that keeps tracks 2 mm from the edge was missing on the inner layer: on the SMD board
  the guitar's input ran 1.4 mm from the edge, outside the fence of ground vias.
- More than 200 labels per schematic lay on symbols or on each other.

**Resolution:** `build.sh` works in a copy and brings back only a complete board; the name of
the Gerber file ends in `-NOT-VERIFIED` until the gate has passed. Pins have their real types,
and 25 planted faults of 25 are found; the circuit had none. Identifiers are computed, so the
same circuit gives the same bytes, whatever else lies in the library, and board and schematic are
linked. `build.sh` uses all four tries. `selftest.py` tests the tools themselves.
**Severity:** MEDIUM — no fault on a board, but a guide that would have ruined the board file.

## Issue 62 — Bring-up: table and order did not match the circuit (2026-12-23) — MEDIUM (text)
The first power-up was spread over five documents, and they did not agree on the order. Part 2
measured the supply first and checked the wire link `R_spk_rtn` after it. Without that link
every rail reads 0 V against `GND` while `C_main` holds 33 V. No document asked for a load at
the output before power is applied. Part 5 began with an empty board, although the SMD board
arrives with more than a hundred parts on it. Six rows of the test-point table (`LFO`, `VB_T`,
`PRE`, `TREM`, `SPK`, `MRB`) gave values at which a good amplifier would have failed, and no
row said how large a signal should be. Found by holding the table against the simulation of
the whole amplifier.

**Resolution:** one document, [`production/BRING-UP.md`](../production/BRING-UP.md): ohmmeter
first (0 Ω from `GND` to `PGND`), then the supply alone with a lamp in series, +17 V before the
op-amps go in, a load on the output before the LM1875 gets its supply, and never the LM1875
without its heatsink. Its voltages and levels come from `spice/results/full_amp.txt`.
**Severity:** MEDIUM — a good board taken for a bad one, or a charged capacitor for an empty
one.

## Issue 63 — What the documents promised and the boards do not do (2026-12-23) — MEDIUM (text)
> → changed by #67: the MRB is a boost now.

Found by reading every document against the netlist, the board files and the results:

| The documents said | What is true |
|---|---|
| the MRB switch boosts the mids | it is a band-pass at about 610 Hz. Nothing gets louder; a chord gets 12.6 dB quieter |
| IN3 is an internal effects loop | it is a tap behind the volume control, through 10 k. Nothing returns there. Leave it unwired, or use it as a line output into 100 k or more; a shorted plug in it costs 8 to 13 dB |
| the board can be made 155 × 90 mm | the parts do not fit. `gen_pcb.py` refuses such a size and names the nearest ones that work: SMD from about 163 × 105 mm, THT never narrower than 190 mm (routing not tried) |
| F1 opens at about 110 % of the transformer's rating | T1.6A holds 2.4 A for an hour, 163 % of it. F1 clears a short; it does not protect the transformer against an overload |
| the THT board is full, so `R_jb` and `R_midb` go to the lugs of a jack and a switch | both boards carry `R_jb`, `R_midb`, `R_mrb_b` (gone since #67) and `R_tg` |
| every part has its name beside it | on the THT board 74 of 182 names stood nearer to another part, on the SMD board 5 of 191. Now each name belongs to the part nearest to it, and the gate checks it |

Many figures in the documents were those of an older board or an older simulation.

**Resolution:** the documents are corrected. Figures that change with a new layout are no
longer copied into them; they point to `kicad/reports/` and `spice/results/`.
**Severity:** MEDIUM — wrong expectations, and a wrong picture of what the fuse does.

## Issue 64 — The guitar input ran beside the volume control's wiper on the THT board (2026-12-23) — MEDIUM
For 43 mm, 0.30 mm apart, on the inner layer: 1 pF from the output of the preamp back to its
input. The autorouter knows clearances, not signals. As assembled, without `C_s1` and `C_s2`,
the gain round that loop is a quarter and does little. With both capacitors it is 3.5 at
4 kHz: no oscillation in the calculation, but a peak of some 15 dB at 6 to 7 kHz with VOLUME
and TREBLE up, and little margin. Found when the crosstalk audit was changed from 13 chosen
pairs of nets to all pairs, each calculated in the circuit of the board.

**Resolution:** `pull_apart.py` looks for such pairs after routing and lays one of the two
tracks again, 1 to 3 mm away from the other net's tracks, pads and vias. The gate holds every
pair of nets below a loop gain of a third (−10 dB), with and without the two capacitors; the
list is in `kicad/reports/crosstalk-tht.md` and `crosstalk-smd.md`.
**Severity:** MEDIUM for a THT board of November 2026 with `C_s1` and `C_s2` fitted, none for
the SMD board.

## Issue 65 — The fuse did not fit between its clips, and their bare metal lay on ground copper (2026-12-23) — HIGH
Three faults on both boards, the boards of November 2026 included.

**The holes were too close together.** `F1` sits in two clips of tinned metal. KiCad's footprint
for the Eaton clip 1A5601-01 has 20.80 mm from the first hole to the last, after a table in
Eaton's data sheet (p. 9). The drawing in the same sheet (p. 5) contradicts the table: a clip is
6.2 mm long, and its last 1.0 mm is a strip that stops the fuse. That leaves 18.2 mm between the
two strips, for a fuse of 20 mm. Keystone makes the same clip, the 3517, and gives 23.1 mm for
this fuse, which leaves 20.5 mm. The gate could not see it: its own table of holes had been typed
from the wrong table. Found by adding up the lengths on the drawing.

**Bare metal lay on ground copper.** Between its two pins each clip has a base of 6.4 × 6.3 mm that
lies flat on the board, and both clips are live: one is `VRAW`, the side of the rectifier, the
other `+33V5`. Under them, on the component side, ran the ground pour, ground vias and, on the THT
board, the track of `VREG_IN`. Only solder mask lay between, and solder mask is not insulation;
that was the reason for #40 already. A contact at the `VRAW` clip lies in front of `F1`, so only
the fuse in the mains lead can end it. Found by looking at the Gerber files.

**A bare wire crossed other copper.** On the SMD board the link `R_spk_rtn` runs over `SPK_P`,
`VREG_IN` and the ground pour.

**Resolution:** both boards have the holes for Keystone's clip now, 23.11 mm over all, and the
parts list names two Keystone 3517. The Eaton clip fits the same holes. The end with the narrow
strip points outwards. `clip_lands()` in `gen_pcb.py` keeps pour, vias and foreign tracks away from
the component side under both clips; the gate measures it on the finished board (group "ground
loops", row "fuse clips": nothing of another net under a clip or within 0.3 mm of it).
`R_spk_rtn` is 1 mm copper wire in an insulating sleeve.

If you have a board of November 2026: cut the strip off both clips, or solder in a fuse with wire
leads. Put polyimide tape under the clips before you solder them.
**Severity:** HIGH — the fuse cannot be put in. The bare metal: medium. The link: low.

## Issue 66 — The bang after a short power cut, cured on the board (2026-12-24) — HIGH
#50 had left one bang: mains gone for 2 to 12 seconds, mains back, and the loudspeaker got 9 to
25 V for some 30 ms. The advice was to wait half a minute before switching on again, or to buy a
relay module. Neither is needed now.

**The cause.** When the mains goes, the capacitors around the LM1875 empty at different speeds;
when it comes back, they fill at different speeds. The chip is awake at once, takes the difference
between its two inputs for a signal and multiplies it by 23. So its output ran to one end of the
supply, and that step went through `C_out` into the loudspeaker.

**Resolution:** three measures, and it takes all of them.

1. **The feedback stands on the bias voltage, not on ground.** `R_foot` 1 k and `C_foot` 10 µF
   follow `PA_BREF` as fast as `R_bias3` 100 k and `C_in_pa` 100 nF do, 10 ms both. While the bias
   rises or falls, both inputs move alike and there is no difference to multiply.
2. **A mute that works without a supply.** `Q_mute` (J113, MMBFJ113 on the SMD board) conducts as
   long as its gate is not pulled down. It joins the + input to the foot of the feedback, and the
   LM1875 gets no signal. When the bias has risen to 9.5 V, a second transistor, `Q_unmute` (2N3904),
   pulls the gate to ground. Its base hangs on the foot of the bias divider: no control line that could be late. After about
   [1.8 s](../spice/results/full_amp.txt "switch.plays_after.typical =") the amplifier plays, and `Q_mute` is out of the way, however loud it is.
3. **A detector that sees the mains go.** `D_det`, `R_det1`, `C_det` and `R_det2` take 22 V straight
   from the transformer. Without mains this voltage falls within some tenths of a second, `D_ref` pulls
   the bias down with it, and the amplifier is asleep before the reservoir is empty.

The bias now comes from `VREG_IN`, which is filtered already, with `R_bias1` and `R_bias2` 180 k, `R_unmute` 10 k and
`C_bref` 10 µF. `R_lp` is 10 k and `C_lp` 2.2 nF.

| Highest voltage at the loudspeaker (simulated) | before | now |
|---|---|---|
| from cold | 2.9 V | [0.5 V](../spice/results/full_amp.txt "switch.typical.cold =") |
| mains back after a cut of 0.05 to 30 s | 0.4 to 23 V | [0.7 V](../spice/results/full_amp.txt "switch.typical.cut =") at most |
| the same with a loud note until the mains goes | not calculated | [1.9 V](../spice/results/full_amp.txt "switch.typical.note =") at most |
| when the mains goes | not looked at | [1.6 V](../spice/results/full_amp.txt "switch.typical.off =") at most |
| worst of all variants: mains, both ends of the data sheets, 4 Ω | 25 V | [3.9 V](../spice/results/full_amp.txt "switch.worst.off =") |

**Why a transistor.** The first version of this cure, marked REV E on the board (commit f0cc25a), had a zener diode of 6.8 V at the gate, `D_mute`,
and 100 k for `R_bias1` and `R_bias2`. It cured the bang with typical parts. When the simulation was given parts that are at their worst together, two
things came out:

- **The mute could let go too early.** With a J113 that opens at 0.5 V, a zener diode that leaks and an LM1875 that wakes early, it was open while the
  op-amps of the preamplifier still jump by several volts: 28 V at the loudspeaker.
- **The gate stood only a few volts below the signal.** With a J113 that needs 3 V, the mute closed on the negative peaks of an overdriven amplifier:
  8 W instead of 13.5 W into 4 Ω at 108 V mains.

A higher zener voltage cures the first and makes the second worse. With the transistor the gate is at 0 V, and only one thing has to be right: how far
the bias has risen when it conducts. `R_unmute` 10 k puts that at 9.5 V, 7.4 V at 60 °C and 11 V at 0 °C. The window is just as wide:

- Below 7 V the inputs of the LM1875 have not settled. It can fall asleep once more, and a step of 3 V goes out.
- Above 11 V the transistor lets go again when 4 Ω are overdriven at 108 V mains, because the bias sags with the supply. At 0 °C, with a J113 of 3 V,
  that note has [12.3 W](../spice/results/full_amp.txt "power4.108V.loud_note_mute_late =") instead of [14.4 W](../spice/results/full_amp.txt "power4.108V.loud_note_without_mute ="). With typical parts nothing is lost.

The amplifier plays [1.1](../spice/results/full_amp.txt "switch.plays_after.earliest =") to [3.0 s](../spice/results/full_amp.txt "switch.plays_after.latest =") after switching on. With a mute that lets go at once the bang is back: [28 V](../spice/results/full_amp.txt "switch.without_delay.cold.peak =").

A board marked REV E works, with these two limits. Do not fit a higher zener diode there.

If one of the three is missing, 3 s without mains give [23 V](../spice/results/full_amp.txt "switch.without_mute.cut3s.peak =") (no mute),
[7 V](../spice/results/full_amp.txt "switch.without_foot.cut3s.peak =") (foot on ground) or [4 V](../spice/results/full_amp.txt "switch.without_detector.cut3s.peak =") (no detector); without the mute
even switching on from cold gives [26 V](../spice/results/full_amp.txt "switch.without_mute.cold.peak ="). The simulation runs these cases too, and the gate wants to see them fail: it shows that
the simulation can still find the bang.

**Side effects.** Hum at idle falls from 0.05 to
[0.013 mV](../spice/results/full_amp.txt "hum.idle ="). The low corner moves from 14 to 19 Hz; the
lowest string of a guitar is at 82 Hz. The output of the LM1875
rests at [17.2 V](../spice/results/full_amp.txt "dc.120V.PA_OUT ="), 1.5 V above `PA_B`: the current of `R_mute` makes the
difference at `R_fb`. So the upper half of the wave reaches the supply a little earlier: 9.0 W instead of 9.4 W for a held note,
10 W instead of 11 W in its first moment. That is 0.5 dB at most. At JLCPCB the MMBFJ113 is one more type with a loading fee, about 3 dollars
per order.

**If the amplifier stays silent** although its supply is right, the mute is closed. Measure the + leg of
`C_det` first: about 22 V with the mains on. Much less than 15 V means that the detector sees no
mains, and `D_ref` keeps the bias down.

**If a part of the detector fails:** a shorted `C_det` puts 0.3 W into `R_det1`, a shorted `D_det` 0.6 W.
The resistor gets hot, the amplifier stays silent, nothing else happens (simulated).

**Not cured:** a shorted `C_out` (#51). That is a broken part, not a matter of switching on.
**Severity:** HIGH for an old loudspeaker.

## Issue 67 — The MRB took the sound away; now it is the boost of the original (2026-12-24) — MEDIUM
MRB means "mid resonance boost". The recovered notes put the coil in series with the signal, and #27 let the pedal
switch it. The result was a filter: with the button pressed, everything but a band around 610 Hz got quieter, a chord
by 12.6 dB. #63 corrected the documents, not the circuit.

**What the original did.** The [factory's schematic](https://www.voxshowroom.com/ct/schematics/CB.pdf) (page 2, V1031) shows
another circuit. The coil, 1 H, hangs through 68 nF on the line that feeds the tone controls, and the pedal's button, a push
button, joins its other end to ground. From between the two, 6.8 nF lead to the top of the TREBLE control. That is a resonant
step-up: the voltage at the coil is several times that of the line, and the 6.8 nF add it to the signal.
`spice/ac_mrb_original.cir` simulates it with the values of that sheet.

| Button pressed, against not pressed | 100 Hz | 400 Hz | at the peak | 1 kHz | 5 kHz |
|---|---|---|---|---|---|
| our board until now | −30 dB | −12 dB | −1.7 dB at 612 Hz | −13 dB | −30 dB |
| the original, controls half way | [−0.1 dB](../spice/results/ac_mrb_original.txt "controls_half ... 100 Hz=") | [+3.3 dB](../spice/results/ac_mrb_original.txt "controls_half ... 400 Hz=") | [+14.4 dB](../spice/results/ac_mrb_original.txt "controls_half ... best=") at [597 Hz](../spice/results/ac_mrb_original.txt "controls_half ... dB at") | [+4 dB](../spice/results/ac_mrb_original.txt "controls_half ... 1 kHz=") | [+0.2 dB](../spice/results/ac_mrb_original.txt "controls_half ... 5 kHz=") |
| our board now | [+0.2 dB](../spice/results/ac_mrb.txt "smd ... pressed - open: ... 100 Hz=") | [+5.3 dB](../spice/results/ac_mrb.txt "smd ... pressed - open: ... 400 Hz=") | [+13.4 dB](../spice/results/ac_mrb.txt "smd ... pressed - open: ... best=") at [617 Hz](../spice/results/ac_mrb.txt "smd ... pressed - open: ... dB at") | [+4.9 dB](../spice/results/ac_mrb.txt "smd ... pressed - open: ... 1 kHz=") | [+0.4 dB](../spice/results/ac_mrb.txt "smd ... pressed - open: ... 5 kHz=") |

**Resolution:** the coil stands in the feedback of the output buffer IC2-B.

1. **The boost.** The gain is 1 + `R_mrb_f` / (`R_mrb_s` + `L1` + `C_mrb_600`). Coil and capacitor are in series and cancel
   each other near 620 Hz. There 4.7 kΩ stand against 1 kΩ and the losses of the coil, everywhere else the coil or the capacitor
   blocks and the gain stays 1. So the button can make nothing quieter, whatever the coil is like.
2. **The switch.** `Q_mrb` (J113; SMD: MMBFJ113) shorts `R_mrb_f` as long as the button is not pressed: gain 1, up to 0.7 dB more
   from part to part. The button pulls its gate 7 V below the channel, through `D_mrb`, `R_mrb_fs` and `C_mrb_ctl`.
   Without a pedal, with a broken wire or with a dead diode the MRB is off.
3. **Not a copy.** The original's circuit needs its own tone controls (10 kΩ) and a transistor that can drive 1.5 kΩ. Ours are
   others, so its boost would come out differently here. The new one does not depend on any control: the original gives
   [20 dB](../spice/results/ac_mrb_original.txt "treble_full ... best=") with TREBLE full up and nothing at all with TREBLE at zero.

**What it changes besides**

- The pedal's line carries DC only. It needs no screened cable, and a bad contact does not matter: 10 kΩ in series change
  nothing (simulated). The click when the button is pressed is about [2.6 mV](../spice/results/full_amp.txt "mrb.click.typ.press =") at the loudspeaker.
- The signal rises by five times behind the input of IC2-B, not in front of it: that input stays inside its range (#46).
- With the button pressed the power amplifier reaches its limit at about a fifth of the guitar level, in the middle only. With VOLUME
  far up a solo then distorts, as it must with any boost.
- Hiss at the loudspeaker, VOLUME full: [0.55 mV](../spice/results/full_amp.txt "noise.VOLUME_full ="), with the button pressed
  [0.68 mV](../spice/results/full_amp.txt "noise.VOLUME_full_MRB =").
- Without the filter in the way everything behind the tremolo gets 0.7 dB more signal, pedal open.
- Gone: `C_mrb_in`, `R_mrb_ser`, `C_mrb_out`, `R_mrb_b`, `R_fs_mrb`, `C_mrb_750`. New: `Q_mrb`, `D_mrb`, `R_mrb_f`, `R_mrb_s`, `R_mrb_g`,
  `R_mrb_pu`, `R_mrb_fs`, `C_mrb_f`, `C_mrb_ctl`. The test point `MRB` shows the control line: 17 V, pressed 0.8 V. `C_mrb_450` takes
  56 nF now, not 120: it is fitted beside the others.

**Not known:** the resistance of the original coil (75 Ω taken; 40 to 150 Ω make 1.6 dB of difference), and how close the two come to
the ear.
**Severity:** MEDIUM — a button of the original did the opposite of its name.

## Issue 68 — The original's pots and loudspeaker have other values than these documents took for granted (2026-12-24) — MEDIUM
The parts list said "reuse" for five pots; the measurements that [docs/08](08-verified-bom.md) asked for would have refused every one of them, long after the order.
Its test for the loudspeaker, 6 to 7 Ω, would have sent the original away as unfit. The [factory's schematic](https://www.voxshowroom.com/ct/schematics/CB.pdf) of the V1031 and V1032 gives the values.

| Part | Original | This circuit | The old part here (simulated) |
|---|---|---|---|
| VOLUME | 10 kΩ | 250 kΩ audio | works, without the effect of `C_treble` |
| BASS | 10 kΩ | 250 kΩ linear | [−3.1](../spice/results/sweep_tonestack.txt "original_pot=bass at=down | 100 Hz=") to [+2.3 dB](../spice/results/sweep_tonestack.txt "original_pot=bass at=up | 100 Hz=") at 100 Hz, not −7.2 to +5.1 |
| TREBLE | 10 kΩ | 250 kΩ linear | [−1.3](../spice/results/sweep_tonestack.txt "original_pot=treble at=down ... 10 kHz=") to [+2.7 dB](../spice/results/sweep_tonestack.txt "original_pot=treble at=up ... 10 kHz=") at 10 kHz, not −16.2 to +5.9 |
| REVERB | 3 kΩ | 100 kΩ audio | 10 dB less reverb, 13 dB less at 100 Hz |
| SPEED | 50 kΩ | 2 × 250 kΩ on one shaft | does not work: the tremolo needs two |
| DEPTH | 1 MΩ | 100 kΩ linear | [0.4 dB](../spice/results/tran_tremolo_depth.txt "original_pot depth_pot=0.5 | ... DEPTH=") of tremolo half way, not 3 |
| loudspeaker | 4 Ω | 4 or 8 Ω | more power, more heat: see below |

**The pots.** Names, places and functions stay as they are on the panel. Five pots have to be new, about 14 dollars together (the one for SPEED was
on the list already). VOLUME may stay; a new one is on the list, 2.42 dollars. To draw the circuit for the old values would mean another tone control, another
reverb mixer and another oscillator, for the sake of pots that are more than fifty years old. Before you order, compare shaft and hole with your
knobs and the panel ([docs/08](08-verified-bom.md)).

**The loudspeaker.** The circuit did not have to change. At 120 V mains:

| | 4 Ω | 8 Ω |
|---|---|---|
| Held note | [13.3 W](../spice/results/full_amp.txt "power4.120V.sustained =") | [9.0 W](../spice/results/full_amp.txt "power.120V.sustained =") |
| Heat in the LM1875 at worst | [13.4 W](../spice/results/full_amp.txt "power4.120V.LM1875_dissipation_worst_loudspeaker =") | [8.3 W](../spice/results/full_amp.txt "power.120V.LM1875_dissipation_worst_loudspeaker =") |
| `F1`, T1.6A, full power / overdriven | [1.56](../spice/results/full_amp.txt "power4.120V.F1_rms =") / [2.16 A](../spice/results/full_amp.txt "power4.120V.F1_rms_overdriven_loudspeaker =") | [1.04](../spice/results/full_amp.txt "power.120V.F1_rms =") / [1.42 A](../spice/results/full_amp.txt "power.120V.F1_rms_overdriven_loudspeaker =") |
| Drawn from the transformer (50 VA) | 53 VA | 36 VA |
| Low corner | [23 Hz](../spice/results/ac_power_amp_lm1875.txt "load=spk4ohm ... SPK_P=") | [19 Hz](../spice/results/ac_power_amp_lm1875.txt "load=speaker ... SPK_P=") |

- The heatsink should have 2.5 K/W, not 4, and the LM1875 mica and grease instead of the silicone pad. The parts list names the kit with
  mica now, and since then also a larger heatsink, about 1.7 K/W ([docs/05](05-thermal-placement.md#the-heatsink-of-the-lm1875)).
- `F1` holds: a T1.6A carries 2.4 A for an hour. `C_main`, `C_out`, the rectifier and the tracks carry the current as well. The peak, overdriven at 132 V mains, is
  [3.56 A](../spice/results/full_amp.txt "power4.132V.LM1875_peak_current ="). The LM1875 limits at 4 A, the weakest one at 3 A: that one clips a little earlier.
- The transformer AS-0524 is fully loaded. For hours of overdriven playing there is a larger one ([docs/09](09-transformers-magnetics.md)).
- The socket AUXILIARY SPEAKER at the back lies in parallel with the built-in loudspeaker. Two of 4 Ω are 2 Ω, too little for the
  LM1875: leave it unwired, or use it instead of the built-in one ([docs/03](03-wiring-harness.md#loudspeaker)).

**The pedal's plug.** Page 9 of the schematic said "pins 4 to 6 are ground". Those are the pads of `FS1` on the board. On the plug of the original pedal, pin 4 is
the MRB button, 1 is tremolo, 3 reverb and 6 the common. Whoever had soldered the plug by the numbers would have had a tremolo button for the reverb and no MRB. The sheet
and [docs/03](03-wiring-harness.md#footswitch) name both now.

**The third input jack** was a guitar input like the other two. The documents only said that the pad `J_IN3` is none (errata #63) and left the
jack unwired. It stays an input now, wired to the other two jacks ([docs/03](03-wiring-harness.md#input-jacks)); the board does not change.

**MID CUT** is an addition of this project; the original has no such switch. It stands in the hole of the line-reverse switch.
**Severity:** MEDIUM — four of six controls would have done much less than they should, a sound loudspeaker would have been replaced, and on a
heatsink of 4 K/W the original one makes the LM1875 too hot in warm air: 157 °C in air of 55 °C, its limit is 150 °C.
