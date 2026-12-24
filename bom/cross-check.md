# BOM cross-check (2026-06-14)

> **History.** This note describes the lists and the circuit of June 2026. Since then R_fb is 220k, R_gain 10k and C_gain 2.2 µF (errata #50); the
> bias network and the roll-off of the power amplifier have changed (#21, #35, #66); R_s1, R_s2 and R_rec2 stay at 2.2k (#52); input 3 is a tap, not an
> effects loop (#63). The values that count are in the schematic and in `bom-smd.csv` / `bom.csv`, which `verify.py` compares with it.

Cross-checked `bom.csv` against the recovered component values in
`../docs/02-bom-schematics.md` (Part 2), `../kicad/netlist-notes.txt`, and
`../spice/power_amp_lm1875.cir`. Summary of what was found and what changed.

## 1. Power-amp chain agrees across all four sources — confirmed
The LM1875 values are identical in Part 2, the SPICE netlist, the netlist notes,
and the BOM:

| Value | Part 2 | SPICE `.cir` | netlist-notes | bom.csv |
|-------|:------:|:------------:|:-------------:|:-------:|
| R_bias1/2 22K | ✓ | ✓ | ✓ | ✓ |
| R_fb 22K | ✓ | ✓ | ✓ | ✓ |
| R_gain 1K | ✓ | ✓ | ✓ | ✓ |
| C_in 1µF | ✓ | ✓ | ✓ | ✓ |
| C_gain 22µF | ✓ | ✓ | ✓ | ✓ |
| C_out 2200µF | ✓ | ✓ | ✓ | ✓ |
| R_zobel 10R / C_zobel 100nF | ✓ | ✓ | ✓ | ✓ |
| Gain = 23× (27 dB) | ✓ | ✓ | ✓ | ✓ |

No action needed on the power amp.

## 2. BOM was missing most preamp / reverb / tremolo / MRB / panel parts — fixed
The previous `bom.csv` was effectively a **power-supply + power-amp + partial-
effects** list. Components that appear in Part 2 and/or `netlist-notes.txt` but
were absent from the BOM have now been **added** (each tagged with its source in
the `notes` column):

- **Preamp (×2 JFET stages):** `R_g1/2` 1M, `R_d1/2` 10K, `R_s1/2` 2K2,
  `C_s1/2` 10µF, `C_in_pre` 47nF.
- **Reverb:** `R_drv1` 100K, `R_drv2` 10K, `R_drv3` 10R, `C_rev1` 1µF,
  `C_rev2` 10nF, `C_rev4` 100nF, `R_rec_bias` 1M, `R_rec1` 10K, `R_rec2` 2K2,
  `C_rec_byp` 10µF, `POT_REV`.
- **Tremolo** *(recovered values — superseded 2026-09-07 by errata #19: the single-arm Wien LFO could not oscillate at tremolo rates; built design = dual-gang 250k speed pot, 15k floors in both arms, 1 µF timing caps; and by errata #22: LED limiter + `Q_trem` vactrol driver, 15 dB depth instead of a fixed −20 dB pad)*: `R_lfo1` 33K, `R_lfo_ser` 100K, `R_lfo_fb1` 10K, `R_lfo_fb2` 4K7,
  `R_led_diag` 2K2, `C_dc_blk` 10µF *(superseded 2026-11-12, errata #38: 2.2 µF ceramic or film plus `R_tb` 220 k — the electrolytic's leakage charged the vactrol node and thumped)*, `C_trem_out` 100nF, `POT_SPD` 500K,
  `POT_DPT` 100K.
- **Effects loop / panel:** `R_fx_pad` 10K, `POT_VOL`, `POT_TONE` *(superseded
  2026-09-07 by errata #20: the panel's Bass + Treble pots, `POT_BASS`/`POT_TREB`,
  plus the `SW_MID` toggle)*, `J_IN` (×3), `FS_DIN`.
- **Mechanical / safety:** `R_bleed` 10K/5W (filter-cap discharge, from the
  Part 1 safety note), `HS_LM1875`, `INS_MICA`, `SOCKET_IC` (×2), `STANDOFF`.

## 3. SPICE `.cir` was simplified vs the documented model — now addressed
The original (LTspice) power-amp netlist omitted things the docs describe. Rather
than only flag them, an **ngspice-runnable** companion set now exists and was
**executed to verify** the design (`../spice/`, run `./run_all.sh`). The recovered
LTspice `power_amp_lm1875.cir` is left verbatim for provenance; the new
`ac_power_amp_lm1875.cir` adds the missing pieces:

- *(Superseded 2026-11-12, errata #35: `C_fb_hf` is gone — a capacitor across the
  feedback resistor of an LM1875 takes its noise gain below the minimum of 10; the
  roll-off is now `R_lp` / `C_lp` at the input, 7.7 kHz.)*
- **`C_fb_hf` (1 nF across R_fb)** — added; the sim now shows the HF −3 dB at
  **6.83 kHz** (≈ the documented 7.2 kHz), confirming the bandwidth limit. The
  original `.cir` had no HF element.
- **10″ speaker model** (Re + Le + 105 Hz mechanical resonance) replaces the plain
  8 Ω resistor.
- **Guitar pickup/cable model** (3 H / 6 kΩ / 100 pF + 300 pF) — still a documented
  rebuild item for a full source-to-speaker chain (noted in `../spice/README.md`).

The sims also surfaced two real findings (both folded into errata):
- **Power-amp LF −3 dB is ~17 Hz, not 7.2 Hz** — the input coupling/bias network
  adds a second LF pole the docs didn't count. Beneficial for guitar.
- **Preamp bias is cold with Rs = 2.2 kΩ** (Vd ≈ 12 V vs the 8–9 V target);
  **Rs ≈ 1–1.2 kΩ** lands it. See errata Issue 15. (BOM note added on R_s1/R_s2.)
  *(Withdrawn 2026-12-23, errata #52: R_s1 and R_s2 stay 2.2 kΩ.)*

## 4. Tone stack — designed (Bass / Treble + MID CUT; errata #20)
The original 25-5274-2 tone-network values were **not recovered**, but the panel
is known: **Bass and Treble** pots. The tone sheet now implements a **passive
James (Thomas-Vox) network** — the topology of the originals, asymmetric, more
cut than boost — driven by a TL074 buffer and followed by a ×2 make-up stage, with
both pots **250 k lin** in the original holes, plus a **switchable MID CUT**
(gyrator-resonated shunt, −9.6 dB @ ~800 Hz, Q ≈ 0.6) on an SPST toggle in the
line-reverse switch hole. Swept in `spice/sweep_tonestack.cir` (results in
`spice/results/`): bass −7.5 … +4.9 dB @ 100 Hz, treble −16.5 … +5.6 dB @
10 kHz, noon flat. The "chime" lives in the preamp (`C_pres` 100 pF) and in
`C_treble` 470 pF, now a bright cap across the volume pot; the earlier 470 pF-only
coupling (a 1.3 kHz high-pass — no bass at all) is replaced by `C_cpl_out` 1 µF.
**If you recover the original 25-5274-2 values**, drop them into the same James
ladder — the buffer / make-up / mid-cut stages do not care.

## 5. Value change applied from the consistency pass
`R_reg2` changed **3.0 kΩ → 3.09 kΩ (E96)** so the LM317 lands inside the stated
17.0–17.5 V window (16.88 V → 17.34 V). See errata Issue 10.
**Superseded 2026-11-12 (errata #34):** back to 3.0 kΩ — with the LM317's adjust-pin current that is 17.0 V typical; the reference tolerance (±4 %) is far wider than the window.
