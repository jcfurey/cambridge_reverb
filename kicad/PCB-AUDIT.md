# PCB layout audit of 15 June and 6 September 2026

> **History.** This audit looked at earlier boards: two layers, other footprints, another placement. Both boards were
> laid out anew in December 2026. What they are now is in `PCB-NOTES.md`; what was measured on their copper is in
> `reports/verify-smd.txt` and `reports/verify-tht.txt`. Still useful here: section 1, which footprint each kind of
> part has, and why.

## 1. Footprints

Some parts have footprints of our own, drawn from the maker's sheet: IC_PA, U1, BR1, F2, VTL1, L1, the transistors of
the THT board, Q_trem and Q_unmute on the SMD board, the wiring pads and the test points. They are listed in `README.md`. All other
parts have a footprint from KiCad's library:

| Part | Footprint | Why this one |
|---|---|---|
| resistors 1/4 W (THT board; R_s1, R_s2, R_rec2 and R_zobel on both) | `R_Axial_DIN0207_L6.3mm_D2.5mm_P5.08mm_Vertical` | they stand upright |
| R_27V, R_bleed (1 W) | `R_Axial_DIN0414_L11.9mm_D4.5mm_P15.24mm_Horizontal` | real bodies up to 12.5 x 5.1 mm |
| R_spk_rtn | the same | a link of 1 mm wire in an insulating sleeve: it carries the loudspeaker current and crosses other copper |
| film and ceramic capacitors (THT board; C_treble and C_zobel on both) | `C_Disc_D7.5mm_W2.5mm_P5.00mm` | leads 5 mm apart |
| electrolytics up to 22 uF | `CP_Radial_D5.0mm_P2.00mm` | real can sizes, from `gen/hand_parts.py` |
| 47 to 220 uF | `CP_Radial_D6.3mm_P2.50mm` | the same |
| C_filt1, C_filt2, 1000 uF | `CP_Radial_D12.5mm_P5.00mm` | many 1000 uF / 50 V types are 16 mm wide and do not fit |
| C_out, 2200 uF | `CP_Radial_D16.0mm_P7.50mm` | the same as above |
| C_main, 4700 uF | `CP_Radial_D18.0mm_P7.50mm` | 42 mm tall, the tallest part |
| D1, D2, D_det, D_ref | THT: `D_DO-41_SOD81_P10.16mm_Horizontal`; SMD: `D_SMA` | |
| D_mrb | THT: `D_DO-35_SOD27_P7.62mm_Horizontal`; SMD: `D_SOD-123` | |
| LED_lim, LED_rate | `LED_D3.0mm` | |
| F1 | `Fuseholder_Clip-5x20mm_Keystone_3517_Inline_P23.11x6.76mm_D1.70mm_Horizontal` | two clips for a 5 x 20 mm fuse. KiCad's footprint for the same clip from Eaton puts them 2.3 mm too close together |
| IC1, IC2; IC3 | `DIP-8_W7.62mm`; `DIP-14_W7.62mm` | in sockets |
| SMD resistors | `R_0805_2012Metric`; R_spk_bl `R_1206_3216Metric` | |
| SMD capacitors | `C_0805_2012Metric` for 33 pF, 100 pF, 2.2 nF and 100 nF / 100 V, else `C_1206_3216Metric` | the sizes that JLCPCB keeps for these values |
| Q1, Q2, Q_rec, Q_mute, Q_mrb on the SMD board | `SOT-23` | |
| D_in, D_fst (SMD board only) | `D_SOD-523` | |

At every build the check program `gen/verify.py` compares these footprints with the makers' drawings (group "packages" in
`reports/verify-smd.txt`): the right lead in every hole, none mirrored, every hole wide enough for the thickest lead,
every polarity mark at the right end. The room between the largest bodies that the makers allow is checked too (group
"real parts"). The sizes for this were typed from the data sheets, so a mistake in a data sheet passes: that happened with
`F1` (errata #65).

## 2. What the audit found, and how it is today

| In the audit | Today |
|---|---|
| LM1875: five pads in one row, with narrow rings | two rows 4.0 mm apart, as TI delivers the part (errata #44) |
| bridge on a 2.54 mm pin header | footprint of the KBP package |
| every electrolytic drawn as a can of 8 mm | real sizes |
| parts placed in the order of the pages | blocks along the signal: `PCB-NOTES.md`, "Where the parts are" |
| LM1875 and LM317 both on the top edge, for one bracket, with 10 mm kept free below them | the LM1875 stands at the edge, its capacitors directly at its pins. The LM317 stands inside the board and needs no heatsink |
| "no signal traces within 15 mm of the transformer pads", "no traces under the tremolo oscillator" | no such rule exists. A ground plane lies 0.21 mm from every trace, and what still gets across is calculated: `reports/crosstalk-smd.md`, "By purpose" |
| "a board of 155 x 90 mm can be built" | it cannot; the parts do not fit: `PCB-NOTES.md`, "Size and mounting holes" |
| three net classes, 1.5 and 2.5 mm wide | five: `PCB-NOTES.md`, "Net classes" |
| two layers; star ground to be made by hand | four layers; power ground, loudspeaker return and signal ground are separate nets and meet only at named parts, checked at every build (errata #24, #32, #43) |
| names of the parts hidden | printed, each nearest to its own part |
| copper of the autorouter to be looked over by eye | measured at every build: `reports/` |

## 3. Still open

Nobody has measured the chassis. Do that before you order: `../docs/07-chassis-measurement.md` (errata #9).
