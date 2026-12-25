# Data sheets: where each one comes from and what it is used for

A footprint or a pin number is only as good as the drawing it was taken from, so the manufacturers' documents are kept here. The first 16 characters of the
SHA-256 identify the edition that was used. The sizes of the parts you solder were typed from these sheets into `kicad/gen/hand_parts.py`, the pin orders into
`kicad/gen/verify.py`. If you buy a part of another maker, or a maker brings out a new edition, compare its package drawing with the footprint.

## In this folder: parts that are on the boards or on the lists

| File | Part | Source | Edition | Used for | SHA-256 (16) |
|---|---|---|---|---|---|
| `LM1875_TI_SNAS524A.pdf` | LM1875T/NOPB, power amplifier (IC_PA) | ti.com/lit/ds/symlink/lm1875.pdf | SNAS524A, May 2004 | p. 16, package NDH0005D: leads formed into **two rows**; leads 1, 3, 5 end 8.24 to 8.70 mm from the back of the tab, 2 and 4 at 4.47 mm; a lead is at most 1.02 × 0.63 mm → footprint `TO-220-5_StaggerOdd_P3.4x4.0mm_Vertical_LM1875` (errata #44). p. 1: pins 1 IN+, 2 IN−, 3 V−, 4 OUT, 5 V+. p. 6: circuit diagram → `spice/models/lm1875.sub`. Stable from a gain of 10 up | `049a5385f4720ade` |
| `LM317_ST_DS0433_Rev22.pdf` | LM317T of ST, the ordered regulator (U1) | st.com/resource/en/datasheet/lm317.pdf | DS0433 Rev. 22, December 2021 | p. 2: pins adjust, output, input; table 7: leads at most 0.88 × 0.70 mm → holes of 1.3 mm. Reference 1.2 to 1.3 V, needs up to 10 mA of load. p. 10: 25 µF of aluminium at the output; protection diodes are "good practice", without a limit | `22e0a613ceff898c` |
| `LM317_TI.pdf` | LM317 of TI, fits too | ti.com/lit/ds/symlink/lm317.pdf | SLVS044Z, April 2025 | Vout = 1.25 (1 + R2/R1); section 6.6 (ripple rejection, noise) and figure 6-18 (drop-out) → `spice/models/lm317.sub` | `323ec64a58515090` |
| `TL072_TI.pdf` | TL072 (IC1, IC2), TL074 (IC3) | ti.com/lit/ds/symlink/tl072.pdf | SLOS080W, July 2025 | pins; sections 5.7 to 5.9: input range, supply current, noise, slew rate for the two dies that are sold under this name; table 9-1: which is which → `spice/models/tl07x.sub`, errata #46 | `40b14981bad45917` |
| `MMBF5457_onsemi_2023-01_Rev1.pdf` | MMBF5457, JFET in SOT-23 (Q1, Q2, Q_rec) | onsemi.com/pdf/datasheet/mmbf5457-d.pdf | Rev. 1, January 2023 | **pins 1 drain, 2 source, 3 gate** (errata #18); spread of the cut-off voltage and of IDSS → drain voltages in BRING-UP.md, errata #52 | `94751083a9322c4c` |
| `MMBFJ113-J113_onsemi_Rev5.pdf` | MMBFJ113 in SOT-23 and J113 in TO-92: the mute (Q_mute) and the switch of the MRB (Q_mrb) on the SMD and on the hand-soldered board. J113 also as a replacement for the MMBF5457 there | onsemi.com/pdf/datasheet/mmbfj113-d.pdf | Rev. 5, March 2023 | leads drain, source, gate, SOT-23: pins 1, 2, 3; drain and source may be exchanged. Cut-off −0.5 to −3.0 V, IDSS 2 mA or more, at most 100 Ω when on → errata #66, #67, `spice/models/amp_parts.lib`. The J112 (to −5 V) does not fit | `75e75d0af58d59f8` |
| `2N3904-MMBT3904_onsemi_Rev1.1.0.pdf` | 2N3904BU, NPN in TO-92, and the MMBT3904 in SOT-23 (Q_trem, Q_unmute) | onsemi.com/pdf/datasheet/pzt3904-d.pdf | Rev. 1.1.0, October 2014 | the leads of both; the 2N3904: emitter, base, collector | `6985f55c6656e850` |
| `KBP404G-KBP410G_Diodes_DS39310.pdf` | KBP410G, bridge (BR1) | diodes.com/datasheet/download/KBP404G-KBP410G.pdf | DS39310 Rev. 3-2, February 2026 | outline: leads 3.81 mm apart, 0.86 × 0.55 mm, body 14.5 × 3.5 mm; order **+ ~ ~ −** → `Bridge_KBP_P3.81mm`. The part on the list is the same one from SMC | `c13e1a92de6bc9d3` |
| `1N4148_Vishay.pdf`, `1N4148W_BAV16W_Diodes_DS30086.pdf` | 1N4148 in DO-35 and 1N4148W in SOD-123 (D_mrb on the hand-soldered and on the SMD board); any maker's will do | vishay.com/docs/81857/1n4148.pdf, diodes.com/assets/Datasheets/ds30086.pdf | Rev. 1.6, November 2024; DS30086 Rev. 31-2, September 2024 | at most 25 nA in reverse at 20 V: next to nothing across R_mrb_g → errata #67; leads at most 0.55 mm | `aefe85400a427ed8`, `39c16a6888bdab22` |
| `1N4001-1N4007_Vishay.pdf` | 1N4007 (D1, D2, D_det, D_ref, hand-soldered board) | vishay.com/docs/88503/1n4001.pdf | 29 April 2020 | DO-41 dimensions, ratings | `56a77c6615c90c11` |
| `H5VND5B_Hongjiacheng_Rev2.1.pdf` | H5VND5B, ESD diode in SOD-523 (D_in, D_fst) | lcsc.com/datasheet/C20615818.pdf | Rev. 2.1 | works in both directions, 5 V, 20 pF at most (errata #55) | `4e665029cb94cd73` |
| `VTL5C1_Xvive.pdf` | VTL5C1 of Xvive, the part you can buy (VTL1) | xvive.com, "Xvive-VTL5C1-data-sheet-RoHS-compliant.pdf" | "Xvive5C1-R", PDF of July 2019 | p. 2: **the LED lead marked LED+ is the anode**: it goes to pad 2, `+`. The bevelled corner of the case is no guide: a photograph in an older sheet of Xvive shows it at +, parts sold today have it at the other lead (errata #56). Body at most 15 mm long, 10.2 mm wide, 8.2 mm thick; leads 0.38 to 0.45 mm, at the cell only 3.0 to 3.4 mm apart (the holes: 5.08 mm). LED 40 mA at most, cell 60 V and 50 mW at most, 25 kΩ at 0.5 mA, 20 MΩ dark | `b15afc62b9e766b8` |
| `VTL5C1_VTL5C2_PerkinElmer_Vactec.pdf` | VTL5C1 of PerkinElmer, no longer made | logosfoundation.org/instrum_gwr/playerpiano/Optor_VTL5C1_87223.pdf (copy of the catalogue page) | catalogue p. 43, 44 (undated) | pin 1 = cathode of the LED, the numbering of symbol and footprint `VTL5C1`. The drawing calls the bevelled corner the mark of the cathode: do not rely on it. Resistance against LED current (20 kΩ at 1 mA, 600 Ω at 10 mA, 200 Ω at 40 mA) and response time → `spice/models/tremolo.lib` | `e6cdace0ba7d05bb` |
| `MF-R_Bourns_RevAR.pdf` | MF-R010, resettable fuse (F2) | bourns.com/docs/Product-Datasheets/mfr.pdf | Rev. AR, September 2026 | 60 V; holds 0.10 A, trips at 0.20 A (23 °C), holds 0.06 A at 60 °C; 2.5 to 4.5 Ω; p. 5: opens after about 10 s at 0.3 A → errata #51, footprint `PTC_Radial_Bourns_MF-R010_P5.10mm` | `d22f0f06c8909784` |
| `NFR25H_Vishay_28737.pdf` | NFR25H, fusible resistor (R_zobel) | vishay.com/docs/28737/nfr25.pdf | 6 September 2016 | p. 5, curve for 1 Ω to 15 kΩ: open after 10 s at most at 12 W, after 5 s at 17 W → errata #51 | `fdd3968264f5d452` |
| `3517_Keystone_K75p52.pdf`, `3517_Keystone_K75p54.pdf` | 3517, fuse clip (F1) | keyelco.com/userAssets/file/K75p52.pdf and K75p54.pdf | catalogue K75, p. 52 and 54, May 2025 | pins 6.8 mm apart, holes 1.70 mm, two clips 23.1 mm over all for a 5 × 20 mm fuse: KiCad's footprint `Fuseholder_Clip-5x20mm_Keystone_3517_...`. The bare base, 6.4 × 6.3 mm, lies flat on the board → no foreign copper under it (errata #65) | `441b810381ac5344`, `5ce5e32dd193709f` |
| `1A5601_Eaton_TD2131.pdf` | 1A5601-01, fuse clip of Eaton, fits the same holes (F1) | datasheet.lcsc.com/datasheet/pdf/625f596b84a53b24741576f540ff6265.pdf | Technical Data 2131, February 2023 | p. 5: a clip is 6.2 mm long, and its last 1.0 mm is a strip that stops the fuse. **The 20.8 mm over all in the table on p. 9 are wrong for this clip:** a fuse of 20 mm does not fit in (errata #65) | `214185f69c86428d` |
| `PK_Rubycon.pdf` | 50PK4700MEFC18X40 (C_main) | rubycon.co.jp/wp-content/uploads/catalog-aluminum/PK.pdf | PDF of 7 December 2026 | 4700 µF / 50 V: 18 × 40 mm (42 mm at most), 2.8 A at 120 Hz and 85 °C | `0d48ab787403785b` |
| `YXJ_Rubycon.pdf` | YXJ series (C_out, C_pre, C_dpt, C_drv, the 10 µF ones) | rubycon.co.jp/wp-content/uploads/catalog-aluminum/YXJ.pdf | PDF of 7 December 2026 | sizes and lead distances: 2200 µF / 35 V 16 × 25 mm, 7.5 mm; 220 µF / 25 V and 100 µF / 35 V 6.3 × 11 mm, 2.5 mm; 10 µF / 50 V 5 × 11 mm, 2.0 mm | `5df7473b311f7a0f` |
| `UVY_Nichicon.pdf` | UVY1H102MHD (C_filt1, C_filt2) | nichicon.co.jp/english/series_items/catalog_pdf/e-uvy.pdf | August 2023 | 1000 µF / 50 V: 12.5 × 25 mm, 5 mm between the leads | `bd1ec261b9f4690c` |
| `CKR_Illinois-Capacitor.pdf` | CKR series of Illinois Capacitor, now Cornell Dubilier (47 µF, 22 µF, 2.2 µF, 1 µF) | farnell.com/datasheets/2900833.pdf | February 2020 | 47 µF / 50 V 6.3 × 11 mm; 22 µF, 2.2 µF and 1 µF / 50 V 5 × 11 mm. (The file CKR.pdf on cde.com is about ceramic capacitors of the same name) | `a41e952506acfe4f` |
| `AS-0524_AnTek.pdf` | AS-0524, transformer, if the original is unfit (T1) | antekinc.com/content/AS-0524.pdf | undated | 2 × 24 V, 50 VA; open-circuit, short-circuit and load test → transformer in `spice/full_amp.py` | `76013dad454a445f` |

## In this folder, but on neither board

| File | Part | Source | Edition | Why it is kept | SHA-256 (16) |
|---|---|---|---|---|---|
| `2N5457_onsemi_2010-02_Rev6.pdf` | 2N5457 (TO-92, no longer made) | onsemi.com/pdf/datasheet/2n5457-d.pdf | Rev. 6, February 2010 | the leaded form of the MMBF5457: leads drain, source, gate | `d547280c34509502` |
| `J111-J113_onsemi_2006-03_Rev2.pdf` | J111 to J113 | onsemi.com/pdf/datasheet/j111-d.pdf | Rev. 2, March 2006 | older sheet; its table has only the J111 and the J112. For the J113 use the one above | `8ceafd60592e75de` |
| `KBP005G-KBP10G_Diodes_DS21203.pdf` | KBP005G to KBP10G, 1.5 A | diodes.com/assets/Datasheets/ds21203.pdf | DS21203 Rev. 13-2, August 2025 | shows that the KBP outline is the same in the whole family | `a714169960729a36` |

## Read on 23 and 24 December 2026, not in this folder

| Part | Document | Used for |
|---|---|---|
| T1.6A, Littelfuse 218 (F1) | 218 series, lcsc.com/datasheet/C142744.pdf | 150 % of the rating for at least an hour, 210 % for at most two minutes |
| M7, MDD (D1, D2, D_det, D_ref on the SMD board) | lcsc.com/datasheet/C95872.pdf | a 1N4007 in the SMA case |
| KBP410G, SMC (BR1, the ordered one) | N1918 Rev. A, smc-diodes.com | same outline as the sheet of Diodes Inc. |
| LM317-N, TI (another LM317) | SNVS774Q, June 2020, ti.com/lit/ds/symlink/lm317-n.pdf | section 8.4: 25 µF of aluminium at the output; **no protection diode needed up to 25 µF there** → C_reg_out1 is 22 µF (errata #51), nor for 10 µF at the adjust pin below 25 V; 80 dB of ripple rejection with C_adj |
| LTL-4221N, Lite-On (LED_rate, LED_lim) | DS-20-92-0237, March 2000, lcsc.com/datasheet/C125081.pdf | 2.0 V at 20 mA (2.6 V at most), about 1.7 V at 1 mA (figure 2) → `spice/models/tremolo.lib`. The cathode is the shorter lead, by 1 mm or more; the drawing shows no flat side |
| 7.280 inch profile, HeatsinkUSA (HS_LM1875) | drawing on heatsinkusa.com/7-280-wide-extruded-aluminum-heatsink/, all profiles in heatsinkusa.com/content/AvailableProfiles.pdf | 184.9 × 33.0 mm, base 7.6 mm, 19 fins 10.16 mm apart, 0.37 lb per inch; "approximately 1.30" K/W for 3 inches. For the heat it has here: Part 6c, section 5 |
| SK 85, Fischer Elektronik (another heatsink) | catalogue, fischerelektronik.de/fileadmin/fischertemplates/download/Katalog/heatsinks.pdf | 160 × 40 mm, base 10 mm; its curve was used to check the calculation in Part 6c |
| 641K, Wakefield-Vette (a smaller heatsink) | catalogue page "641 series", datasheet.sic-components.com/641.pdf | 104.8 × 76.2 × 25.4 mm, no holes, 36 K above the air at 15 W |
| Accutronics / Belton 4FB2A1C (REV1) | no sheet of the maker; amplifiedparts.com/tech-articles/accutronics-products-and-specifications | input 200 Ω DC, 1475 Ω at 1 kHz; output 200 Ω DC, 2250 Ω at 1 kHz; decay 1.75 to 3.0 s; both sockets on the tank's metal |
| Other hand parts | film capacitors TDK B32529 and WIMA MKS2; resistors Yageo MFR, FKN, RSF; sockets Mill-Max 110; pots Taiwan Alpha RV16; switch E-Switch 100 | sizes and lead distances in `kicad/gen/hand_parts.py` |

What JLCPCB places has its LCSC number in `production/smd/bom-jlcpcb.csv`; the data sheet is on the page of that number at lcsc.com.

## The code of the reverb tank

Look for **4FB2A1C**. The second place says what drives it: F = 1475 Ω at 1 kHz, a coil of about 200 Ω DC. A tank such as 4AB3C1B has an input of 8 Ω: this circuit
cannot drive it. If the label is gone, measure the input: about 200 Ω is right (errata #47, Part 9).
