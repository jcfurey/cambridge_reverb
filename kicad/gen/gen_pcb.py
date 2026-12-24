#!/usr/bin/env python3
"""Build the Vox Cambridge Reverb boards from the schematic component/net data.

KiCad 8 pcbnew API. Produces two boards:

  the board of the profile     every footprint placed into the floor-plan ZONES
  (--profile tht: 190 x 115 mm, (Input/Preamp + Tone | Tremolo/MRB + Reverb | Power Amp |
   kicad/cambridge_reverb;      PSU, left -> right, signal order inside each zone), the
   --profile smd: 170 x 105 mm, off-board wiring pads on the bottom WIRING EDGE under their
   kicad/smd/cambridge_reverb   zone, the LM1875 with its tab at the TOP EDGE and the parts
   _smd)                        that belong at its pins in a fixed block round it, mounting
                               holes, ground planes. Placed, not routed -- see
                               route_board.py for the autorouter pass. Every footprint is
                               linked to its symbol, and the same circuit gives the same
                               file, byte for byte.

  power_section_demo.kicad_pcb small isolated demo (tht profile only): the +33V5 and +17V
                               rails placed and routed over a GND pour. An illustration
                               of track widths; nothing is made from it.

If a part does not fit, the board file that was there stays as it was, the program ends with
an error and names the nearest sizes on which the parts do fit. To try another size: BW and
BH in PROFILES.

Run from anywhere:  python3 kicad/gen/gen_pcb.py --profile smd   (kicad/gen/build.sh runs the whole chain)
                    ... --names   only find new places for the part names on the board as it is: after routing (the
                                  vias are known only then) or after parts have been moved by hand
                    ... --check   only tell whether all footprint files are there
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import math
import pcbnew
import gen_kicad as g

REPO_KI = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SYS_FP  = os.environ.get("KICAD8_FOOTPRINT_DIR") or "/usr/share/kicad/footprints"      # KiCad's own library (package kicad-footprints)
OUT_DEMO = os.path.join(REPO_KI, "power_section_demo.kicad_pcb")

# ---- copper rules (errata #31) -------------------------------------------------
# Stack: F.Cu signal + GND pour / In1 solid GND plane / In2 signal / B.Cu solid GND plane.
# Every trace has a solid plane 0.21 mm away (F.Cu over In1, In2 over B.Cu), the inner
# signal layer is buried between the two planes, and nothing is routed on the bottom.
# (Two-layer boards are no longer possible: the separate charging run, the fan-out, the router's settings and
# the gate all count on the planes. Only the little demo board is drawn with two.)
LAYERS = 4
PLANE_CLEAR = 0.2     # plane copper to foreign copper on In1 / B.Cu. With the unused inner pads removed the
                      # opening around a foreign pin is hole + 2 x 0.35 mm, so a 0.8 mm DIP hole leaves a
                      # 1.0 mm web between 2.54 mm pins. (At KiCad's default 0.5 mm the openings of every pin
                      # row merged into one slot -- 15 mm long under the TL074.)
POUR_CLEAR = 0.5      # top pour to any trace or pad (the .kicad_dru asks 1.0 mm from HiZ nets): > 2 x the
                      # 0.21 mm to the plane, so the plane sets a trace's capacitance, not the pour beside it
POUR_MIN_W = 0.4      # no pour sliver narrower than this
FENCE_PITCH = 5.0     # perimeter ground vias (lambda/10 at 2.9 GHz in FR4)
FENCE_INSET = 2.5     # just inside the 2 mm no-route frame along the board edge

# silkscreen label geometry (see the silkscreen section below)
LBL_H, LBL_W, LBL_T = 1.0, 0.65, 0.15
LBL_OFF = 0.95             # label centre above the part's top edge: the baseline clears it by 0.45 mm,
                           # the underscores in "R_rec_bias" (0.25 mm below the baseline) by 0.2 mm
STRIP = LBL_OFF + 0.6      # label strip height: up to the top of the capitals
LBL_CLEAR = 0.4            # clear silk between a label and the next part's courtyard
STRIP_CELL = STRIP         # height the strip ADDS to the placement cell (set in configure(): the
                           # label shares the part gap, so only STRIP - (GAP - LBL_CLEAR) is extra)

# Board parameters per build profile (see gen_kicad.set_profile), mm:
#   BW, BH     board size. Which sizes the parts fit on is not a matter of area (a column is as high as its rows make
#              it): try it, a size that does not work ends with the nearest ones that do. Fitting is not routing: only
#              the two sizes below have been routed.
#   GAP        between two parts. Traces go AROUND parts (footprint_keepouts(), errata #24), so the gaps are the
#              routing channels; at 0.5 mm no via fits beside a ground pad, and 30 of 52 open links were exactly those.
#   MARGIN     free board all round. Part 4/5 ask for 10 mm on the 190 x 115 board (chassis bracket); the smaller one
#              keeps 6 mm, enough for the M3 holes 5 mm in from the edges.
#   ZONE_GAP   channel between two columns, BOT_GAP between the parts and the wiring edge
#   LBL_CLEAR  on the THT board the part gap is exactly one label strip, so the names cost no board area there
#   HOLES      optional: [(x, y), ...] from the top left corner, for a board that has to sit on existing posts.
#              Without it: four holes 5 mm in from the corners, i.e. a pattern of 160 x 95 mm (smd) / 180 x 105 mm
#              (tht), which is NOT the original board's (nobody has measured that yet). A part on a hole is an error.
# Both boards have a GND pour on the component side: SMD ground pads have no hole to reach a plane through.
PROFILES = {
  "tht": dict(BW=190.0, BH=115.0, GAP=1.5, MARGIN=10.0, ZONE_GAP=2.25, BOT_GAP=4.0, LBL_CLEAR=0.05, SUBDIR="", OUT="cambridge_reverb.kicad_pcb"),
  "smd": dict(BW=170.0, BH=105.0, GAP=1.2, MARGIN=6.0, ZONE_GAP=3.0, BOT_GAP=3.0, SUBDIR="smd", OUT="cambridge_reverb_smd.kicad_pcb"),
}
PROFILE = "tht"
MARGIN = 10.0              # (set per profile in configure())
ZONE_GAP = 4.0             # empty channel between columns (routing room)
ZONE_VGAP = 2.0            # gap between zones stacked in one column
# ---- the LM1875 and the parts that belong at its pins: a fixed block at the top edge ----------
# The IC stands with the back of its tab half a millimetre proud of the board edge, so that a
# heatsink or the chassis wall can be bolted flat against it (errata #44). Around it nothing is
# left to the shelf packer: data sheet, "Stability": "keep the output compensation components
# and the 0.1 uF supply decoupling capacitors as close as possible to the LM1875". Packed, those
# parts were 25 mm away in a straight line and 114 mm along the copper (errata #49).
#
# Coordinates in mm RELATIVE TO PIN 1 OF THE IC, x to the right, y down (the board edge is at
# y = -EDGE_IC_Y). Every entry: part, position of its PAD 1, rotation, and optionally the middle
# of the room that is kept for its name (default: above the part). The pins: 1 (0, 0) PA_BIAS / 2 (1.7, -4) PA_INV /
# 3 (3.4, 0) PGND / 4 (5.1, -4) PA_OUT / 5 (6.8, 0) +33V5.
#   straight below pins 3 and 5   C_byp1 across them, C_byp2 behind it: the supply comes in
#                                 through the capacitors' own pads
#   left                          pin 2's parts (R_fb, R_gain, C_gain), then pin 1's low-pass
#   right                         the output bus from pin 4 down to C_out, the Zobel beside it
# "tracks" are drawn at once and LOCKED; the autorouter works round them. A point is a pad
# ("C_byp1.2") or a coordinate. "pocket" is free space inside the block for the packer.
EDGE_IC   = {"IC_PA": 4}        # part at the board edge -> its zone
EDGE_IC_Y = 8.0                 # pin 1 below the board edge: the footprint's tab face is at y = -8.47
CLUSTER = {
  "smd": dict(
    parts=[("C_byp1",  6.05,  2.40, 180, (9.30, 2.40)),
           ("C_byp2",  6.35,  8.25, 180, (5.10, 3.95)),
           ("R_fb",   -3.04, -1.00, 180),
           ("R_gain", -3.04,  2.45, 180),
           ("C_gain", -8.30,  1.90, 180),
           ("C_lp",   -0.10,  3.70, 270),
           ("R_lp",   -4.86,  5.90,   0),
           ("R_bias3",-4.86,  9.35,   0),
           ("R_zobel",12.90,  0.00, 270),
           ("C_zobel",16.10,  5.08,  90, (15.30, 7.50)),
           ("C_out",   9.35, 17.70, 270)],
    tracks=[("PGND",   "F.Cu",   1.5, ["IC_PA.3", "C_byp1.2", "C_byp2.2"]),
            ("+33V5",  "F.Cu",   1.5, ["IC_PA.5", "C_byp1.1", "C_byp2.1"]),
            ("PA_INV", "F.Cu",   0.3, ["IC_PA.2", (-1.60, -4.00), (-3.04, -2.56), "R_fb.1", "R_gain.1"]),
            ("PA_OUT", "F.Cu",   1.5, ["IC_PA.4", (9.00, -4.00), (10.20, -2.80), (10.20, 0.00), (10.20, 16.85), "C_out.1"]),
            ("PA_OUT", "F.Cu",   1.5, [(10.20, 0.00), "R_zobel.1"]),
            ("ZOB",    "F.Cu",   1.5, ["R_zobel.2", "C_zobel.1"]),
            ("PA_OUT", "F.Cu",   0.5, ["R_fb.2", (-5.90, -2.04)]),            # the feedback tap: taken AT pin 4,
            ("PA_OUT", "via",    0.0, [(-5.90, -2.04)]),                       # under the ground plane, not past pin 2
            ("PA_OUT", "In2.Cu", 0.5, [(-5.90, -2.04), (3.14, -2.04), "IC_PA.4"])],
    pocket=(-12.05, 11.50, -0.10, 29.70)),
  "tht": dict(
    parts=[("C_byp1",  7.60,  2.90, 180, (5.10, 5.05)),
           ("C_byp2",  6.35,  9.40, 180, (10.35, 11.30)),
           ("R_fb",   -3.70,  3.55, 180),
           ("R_gain", -3.70,  8.15, 180),
           ("C_gain", -7.00, 12.95, 270),
           ("C_lp",   -0.50,  4.20, 270),
           ("R_zobel",13.20,  3.55, 270),
           ("C_zobel",16.40,  8.60,  90, (15.55, 10.70)),
           ("C_out",   9.65, 18.50, 270)],
    tracks=[("PGND",   "F.Cu",   1.5, ["IC_PA.3", "C_byp1.2", "C_byp2.2"]),
            ("+33V5",  "F.Cu",   1.5, ["IC_PA.5", "C_byp1.1", "C_byp2.1"]),
            ("PA_INV", "F.Cu",   0.3, ["IC_PA.2", (-1.60, -4.00), (-3.70, -1.90), "R_fb.1", "R_gain.1"]),
            ("PA_OUT", "F.Cu",   1.5, ["IC_PA.4", (9.00, -4.00), (10.40, -2.60), (10.40, 3.55), (10.40, 17.75), "C_out.1"]),
            ("PA_OUT", "F.Cu",   1.5, [(10.40, 3.55), "R_zobel.1"]),
            ("ZOB",    "F.Cu",   1.5, ["R_zobel.2", "C_zobel.1"]),
            ("PA_OUT", "In2.Cu", 0.5, ["R_fb.2", (-3.23, -2.00), (3.10, -2.00), "IC_PA.4"])],
    pocket=(-9.87, 18.20, -0.10, 30.50)),
}
# the silk beside the IC: its reference and what its tab is connected to. The tab is LIVE (pin 3 =
# power ground): bolted bare to a chassis that is also bonded to signal ground it bridges the star
# (errata #40). Right-aligned at x, one line per entry.
TAB_TEXT = {"IC_PA": (-2.2, [(-7.2, None), (-5.9, "TAB = PGND:"), (-4.6, "MICA + BUSHING")])}   # (None = the reference)
# SMD board only (it has the room): the JFET rail's RC filter (drawn on the PSU sheet)
# decouples at the PREAMP, to the preamp's ground -- a resistor-loaded JFET stage has no
# supply rejection, so wherever C_pre's negative pin sits IS the reference of Q1's and
# Q2's output. (With the star ground of errata #32 the planes are quiet either way.)
SHEET_OVERRIDE_BY_PROFILE = {"smd": {"R_pre": "Preamp", "C_pre": "Preamp"},
# THT board: the regulator's two test points stand in the strips of the zones beside it, which have room for them. In a strip of
# their own they took the height that the mute of the power amplifier needs.
                             "tht": {"TP_VREG_IN": "Power Supply", "TP_17V": "Tone Stack"}}
# Parts packed directly AFTER an IC, ahead of the zone's other tall parts. Height-class sorting
# put the reverb op-amp first and its feedback network at the far end of the same row, behind
# four electrolytics: a 40 mm inverting-input node, and tank-drive nets (0.6 / 0.8 mm rules)
# that the routers could not always get across the column. Each op-amp's own 100 nF comes
# first (errata #49), the LM317's set resistor and capacitors stay at its pins (data sheet: R1
# straight on the output pin). A leading "-" puts the part BEFORE the IC: IC2 stands in a stack
# beside the tall MRB inductor, and what comes before it stands right above its supply pin.
NEAR_BY_PROFILE = {
  "smd": {"IC3": ["-C_byp3", "R_ina", "R_inb"],                              # (before the IC: pin 4 is in its left row)
          "U1":  ["C_reg_in", "R_reg1", "C_reg_out2", "R_reg2", "R_reg2b", "C_adj", "C_reg_out1"]},
  "tht": {"IC3": ["-R_inb", "-R_ina", "-C_byp3", "-R_vb31"]},                # (C_byp3 before IC3: pin 4 is in its left row. IC1, IC2 and U1: see ZONE_ORDER_BY_PROFILE)
}
# Ways that must not be left to the autorouter, drawn here and LOCKED: (net, layer, width, pad, shape, pad). It joins the pads of a
# net in any order it likes: with C_byp3 14 mm from pin 4 it fed the pin from the other side, 50 mm of track from the capacitor;
# and it led the charging pulses (peaks of several amperes) from the transformer to the rectifier in an arc of 100 mm.
# Shapes, from the first pad to the second: "/|" slanted, then straight up; "|/" straight up, then slanted; a number: straight up to
# the level that far below the second pad, across, and up. On the SMD board D_det has to be turned for it: AC1 then runs through its
# anode, and its cathode faces R_det1.
FIXED_WAYS = {"tht": [("+17V", "F.Cu", 0.8, "C_byp3.1", "/|", "IC3.4")],
              "smd": [("AC1", "F.Cu", 1.5, "T1.1", "/|", "D_det.2"), ("AC1", "F.Cu", 1.5, "D_det.2", 3.0, "BR1.2"), ("AC2", "In2.Cu", 1.5, "T1.3", "|/", "BR1.3")]}
TURNED = {"smd": {"D_det": 180}}               # degrees, for parts in the rows
def configure(profile):
    """Select the build profile: board size, margins, part gap, output path (+ gen_kicad's footprint map)."""
    global PROFILE, GAP, MARGIN, ZONE_GAP, MAIN_TOP, OUT, STRIP_CELL
    PROFILE = profile; P = PROFILES[profile]
    GAP, MARGIN, ZONE_GAP = P["GAP"], P["MARGIN"], P["ZONE_GAP"]
    STRIP_CELL = max(0.0, STRIP - (GAP - P.get("LBL_CLEAR", LBL_CLEAR)))
    MAIN_TOP = MARGIN + 1.5
    set_size(P["BW"], P["BH"])
    OUT = os.path.join(REPO_KI, P["SUBDIR"], P["OUT"])
    g.set_profile(profile)
def set_size(bw, bh):
    global BW, BH, EDGE_Y, MAIN_BOT
    BW, BH = bw, bh
    EDGE_Y   = BH - MARGIN - 2.5                         # wiring-edge connector row (Part 5: "all pads on one edge")
    MAIN_BOT = EDGE_Y - PROFILES[PROFILE]["BOT_GAP"]     # bodies stay above the connector row
configure("tht")
HOLE_INSET, HOLE_R = 5.0, 3.45      # default corner holes; radius nothing may enter (the M3 footprint's courtyard)
def hole_points():
    """Centres of the mounting holes: the profile's HOLES list, or the four corners."""
    i = HOLE_INSET
    return PROFILES[PROFILE].get("HOLES") or [(i, i), (BW - i, i), (i, BH - i), (BW - i, BH - i)]
TP_W, TP_H = 6.0, 4.5      # test-point cell: 2 mm pad + its silk label, in a strip at the top of each zone

# Part 5 floor plan: zones left -> right. Each zone takes the on-board parts of the
# listed schematic sheets, in sheet (= signal-chain) order.
ZONES = [
  ("INPUT / PREAMP", ["Preamp"]),
  ("TONE",           ["Tone Stack"]),
  # effects column, stacked: MRB + tremolo on top (no tank wiring), REVERB at the
  # BOTTOM next to its tank / level-pot pads on the wiring edge (shortest
  # TANK_IN/OUT runs); each zone gets its own test-point strip above its parts
  ("TREMOLO / MRB",  ["MRB", "Tremolo"]),
  ("REVERB",         ["Reverb"]),
  ("POWER AMP",      ["Power Amp"]),
  ("POWER SUPPLY",   ["Power Supply"]),
  # the +17 V regulator (drawn on the Power Supply sheet) stands under the power amplifier:
  # between the reservoir it is fed from and the op-amps it feeds, in the room that the
  # LM1875's old 10 mm keep-out took (2026-12)
  ("REGULATOR",      ["Regulator"]),
]
# Off-board wiring connectors -> the zone whose stretch of the wiring edge they sit on
EDGE_ZONE = {"J_IN1": 0, "J_IN2": 0, "J_IN3": 0,
             "POT_VOL": 1, "POT_BASS": 1, "POT_TREB": 1, "SW_MID": 1,   # tone zone: 3 panel pots + the mid-cut toggle
             "POT_SPD_A": 2, "POT_SPD_B": 2, "POT_DPT": 2,   # dual-gang speed pot = two 3-pad groups
             "REV1": 3, "POT_REV": 3, "FS1": 3,
             "LS1": 4,
             "JP_BR": 5,                   # the no-centre-tap link: two power pads right beside the transformer pads
             "T1": 5}                      # transformer pads: far right, away from signal
BODY_ZONE = {"R_spk_rtn": 4, "R_gnd": 4}    # switching-sheet parts that live on the board body: the speaker return
                                            # link and the star link from the speaker's - terminal to the planes
# The SMD board's wiring edge has no room for all the connector groups, so there the input
# jacks' pads run down the LEFT edge, rotated 90 deg, in the 6 mm margin next to the preamp
# (the shortest input wiring; the margin between the two M3 holes is free). The THT board
# keeps Part 5's "all pads on one edge".
LEFT_EDGE = {"smd": ["J_IN1", "J_IN2", "J_IN3"]}
# pack these with another sheet's parts: what filters the MRB button's line stands at the
# DIN pads on the wiring edge (reverb block = bottom of the effects column)
SHEET_OVERRIDE = {"R_mrb_fs": "Reverb", "C_mrb_ctl": "Reverb",
                  # the VBIAS_R / VBIAS_T mid-rail dividers (drawn on the PSU sheet) feed
                  # only the effects ICs: place them next to their loads
                  "R_vbr1": "Reverb", "R_vbr2": "Reverb", "C_vbr": "Reverb",
                  "R_vbt1": "Tremolo", "R_vbt2": "Tremolo", "C_vbt": "Tremolo",
                  # the mains detector (drawn on the Power Amp sheet) stands at the transformer's pads, so that AC1, 35 V peak,
                  # stays in its corner; only the steady 22 V of AC_OK goes to D_ref in the power amplifier
                  **{r: "Power Supply" for r in ("D_det", "R_det1", "C_det", "R_det2")},
                  **{r: "Regulator" for r in ("U1", "C_reg_in", "R_reg1", "C_reg_out2", "R_reg2", "R_reg2b", "C_adj",
                                              "C_reg_out1", "R_pre", "C_pre", "TP_VREG_IN", "TP_17V")}}
# A zone whose parts are wanted in one particular order, top -> bottom. Power supply: the way the
# charging current goes, from the transformer pads on the wiring edge UP -- snubbers, bridge,
# fuse, reservoir -- so that the 5 A pulses run 35 mm and not the length of the board.
ZONE_ORDER = {5: ["C_filt1", "C_filt2", "R_27V", "F2", "J_CHS", "R_bleed", "C_main", "F1", "BR1", "C101", "C102", "C103", "C104",
                  "D_det", "R_det1", "R_det2", "C_det"]}
# Zones 2 and 3, the column of the effects, and 4 and 6, the one of the power amplifier and the regulator: these orders were
# looked for by trying some millions: short connections (sensitive nets count double), each op-amp's own capacitor at its supply
# pin, and rows that fit (2026-12). What comes first in zone 4 goes into the free corner beside the LM1875's inputs. Of four such
# orders for the effects on the SMD board this is the one whose routed copper kept the most distance from the limits of the gate.
# On the THT board both columns are full to the last millimetres; in these orders their rows leave the least room unused.
ZONE_ORDER_BY_PROFILE = {"smd": {2: ["R_vbt2", "C_vbt", "R_vbt1", "L1", "C_mrb_600b", "C_mrb_600c", "C_mrb_600", "C_mrb_450", "D_mrb", "R_mrb_g", "VTL1",
                                         "R_c", "Q_mrb", "C_mrb_f", "R_mrb_f", "C_rf3", "R_mrb_s", "C_byp5", "IC2", "LED_rate", "LED_lim", "R_lfo_fb1",
                                         "R_lfo_fb2", "C_obuf_in", "R_rf3", "R_obuf_b", "R_b1", "Q_trem", "C_dc_blk", "R_tb", "R_b2", "R_mrb_pu", "D_fst",
                                         "R_e", "R_qb", "R_trem1", "C_drv", "C_dpt", "R_lfo_sh", "C_lfo2", "C_lfo1", "R_lfo_ser"],
                                 3: ["R_vbr1", "C_drymix", "R_drymix", "R_drvser", "R_drvbias", "IC1", "C_byp4", "R_vbr2", "R_mixp", "R_mixfb", "C_mixfb",
                                     "R_rec2", "Q_rec", "C_rec_byp", "C_mrb_ctl", "R_mrb_fs", "C_wetmix", "C_rev4", "C_rf2", "R_rec_bias", "R_tg",
                                     "R_rf2", "R_wetmix", "C_rev2", "C_vbr", "R_drv2", "R_drv3", "R_drv1", "C_rev1", "R_rec1"],
                                 4: ["R_foot", "R_mute", "Q_mute", "C_foot", "C_in_pa", "C_bref", "D_ref", "D2", "D1", "R_spk_rtn", "R_bias2", "R_bias1", "R_unmute", "Q_unmute", "R_spk_bl", "R_gnd"]},
                         "tht": {4: ["Q_mute", "R_mute", "C_in_pa", "R_lp", "R_bias3", "D1", "D2", "C_foot", "C_bref", "D_ref", "R_bias1", "R_bias2", "R_foot", "Q_unmute", "R_spk_rtn", "R_gnd", "R_spk_bl", "R_unmute"],
                                 6: ["C_pre", "U1", "C_reg_in", "C_adj", "R_reg1", "C_reg_out1", "R_pre", "C_reg_out2", "R_reg2"],
                                 2: ["R_vbt2", "C_vbt", "R_mrb_pu", "R_e", "C_dc_blk", "Q_trem", "VTL1", "R_tb", "L1", "R_mrb_g", "Q_mrb", "R_mrb_s", "R_qb", "R_c", "C_dpt",
                                     "R_mrb_f", "C_mrb_f", "C_drv", "C_lfo2", "IC2", "C_byp5", "R_lfo_fb2", "R_lfo_ser", "R_vbt1", "LED_rate", "LED_lim", "R_lfo_fb1",
                                     "C_obuf_in", "R_rf3", "C_rf3", "D_mrb", "R_b2", "C_mrb_450", "C_mrb_600", "R_b1", "R_trem1", "R_obuf_b", "C_lfo1", "R_lfo_sh"],
                                 3: ["R_drv3", "R_drv2", "C_byp4", "R_vbr2", "C_rev2", "R_rf2", "C_rf2", "C_mrb_ctl", "R_rec_bias", "R_rec2", "Q_rec", "C_rec_byp", "C_vbr",
                                     "IC1", "R_mixp", "R_drv1", "C_rev1", "R_vbr1", "R_drvser", "R_drvbias", "R_mixfb", "R_rec1", "C_rev4", "R_mrb_fs", "C_wetmix", "R_tg",
                                     "R_wetmix", "C_mixfb", "R_drymix", "C_drymix"]}}
# Board columns, left -> right; a column may stack several zones top -> bottom.
# TONE stays stacked under INPUT/PREAMP: Part 5 drew it as its own column, but a
# fifth column (one more channel, a 10 mm DIP-14 alone on 16 mm-wide shelves)
# does not fit either board's area with the errata #20 parts. Instead the
# tone/preamp column gets extra WIDTH (ZONE_WEIGHT): the 26-part tone zone is the
# dense one, and a wider zone means shorter rows, the four panel-control pad
# groups sitting right under it, and room for the router (8-9 links were left
# open there when the column was 28 mm wide).
COLUMNS = [[0, 1], [2, 3], [4, 6], [5]]
# extra width weight: tone/preamp column (routing room, see above) and the PA
# zone that carries the fat HighCurrent/Power traces
ZONE_WEIGHT = {1: 1.35, 4: 1.05}     # (a bigger PA weight starves the effects column once the TP strips are in)

# ---- silkscreen -----------------------------------------------------------------
# Every part carries its reference on F.SilkS (JLCPCB legend minimum: 1.0 mm high,
# 0.15 mm stroke; the glyphs are set 0.65 mm wide so "R_rec_bias" is 6 mm, not 9).
# Small parts RESERVE a label strip above themselves in the placer (bbox_mm); the strip is
# also free copper: an extra routing channel between every two rows. Big parts have none, their
# name would go inside their outline, where it is gone once the part is fitted. Where the
# names finally stand, in the strip or elsewhere, is searched by place_names().
LBL = {}                   # ref -> (mode, label width mm): "above" | "inside" | "edge" | "tab" | None
BOARD_ID = {p: f"VOX CAMBRIDGE REVERB  25-5274-2 REBUILD  {t}  REV {g.REV}  {g.DATE}" for p, t in (("tht", "THT"), ("smd", "SMD/THT"))}
# off-board wiring pads: what each pad is FOR (printed next to it), pad number -> label.
# Pots: lug 1 = CCW end, 2 = wiper, 3 = CW end (clockwise = more on every control).
POT_PADS = {"1": "CCW", "2": "W", "3": "CW"}
PAD_LABELS = {
  "J_IN1": {"1": "T", "2": "S"}, "J_IN2": {"1": "T", "2": "S"}, "J_IN3": {"1": "T", "2": "S"},
  "POT_VOL": POT_PADS, "POT_BASS": POT_PADS, "POT_TREB": POT_PADS, "POT_REV": POT_PADS,
  "POT_DPT": POT_PADS, "POT_SPD_A": POT_PADS, "POT_SPD_B": POT_PADS,
  "SW_MID": {"1": "A", "2": "B"},
  "REV1": {"1": "IN", "2": "G", "3": "OUT", "4": "G"},
  "FS1": {"1": "REV", "2": "TRM", "3": "MRB", "4": "G", "5": "G", "6": "G"},
  "LS1": {"1": "+", "2": "-"},
  "T1": {"1": "AC", "2": "CT", "3": "AC"},
}
# wiring-edge parts whose pads need a sentence, not a pad name: the link is for a transformer
# WITHOUT a centre tap; with the tapped one it shorts half the secondary through the bridge
EDGE_NOTE = {"JP_BR": ["ONLY WITHOUT", "CENTRE TAP"]}
# a second silk line under a part where the reference alone is not enough. The LM317 stands free
# inside the board (0.3-0.5 W, no heatsink needed), but its tab is its output pin.
NOTE = {"F1": "T1.6A 250V", "U1": "TAB = +17V", "J_CHS": "CHASSIS"}
LEFT_LABEL = 2.4           # extra room right of the left-edge jack pads for their labels (SMD board)

def label_mode(fp, c):
    ref = c["ref"]; name = c["fp"].split(":")[-1]
    if c["libsym"] == "TP":
        return None                                   # the VALUE (net alias) is the silk label
    if ref in EDGE_ZONE:
        return "edge"
    if ref in EDGE_IC:
        return "tab"
    if name.startswith(("DIP-", "Fuseholder", "R_Axial_Power", "Inductor_MRB")) or "_Horizontal" in name and name.startswith("R_Axial_DIN0414"):
        return "inside"
    return "above"

def style_ref(fp, c):
    """Reference text: front silk, JLC-legal size, visible. Returns (mode, label width)."""
    t = fp.Reference()
    t.SetLayer(pcbnew.F_SilkS); t.SetVisible(True); t.SetKeepUpright(True)
    t.SetTextSize(pcbnew.VECTOR2I(mm(LBL_W), mm(LBL_H))); t.SetTextThickness(mm(LBL_T))
    t.SetItalic(False); t.SetBold(False)
    t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
    t.SetTextAngleDegrees(0)
    mode = label_mode(fp, c)
    if mode is None:
        t.SetVisible(False)
    bb = t.GetBoundingBox()
    return mode, pcbnew.ToMM(bb.GetWidth())

def silk_text(board_or_fp, board, text, x, y, angle=0, h=LBL_H, w=LBL_W, layer=None, mirror=False):
    t = pcbnew.PCB_TEXT(board_or_fp)
    t.SetText(text); t.SetLayer(pcbnew.F_SilkS if layer is None else layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(w), mm(h))); t.SetTextThickness(mm(LBL_T))
    t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
    t.SetPosition(V(x, y)); t.SetTextAngleDegrees(angle); t.SetMirrored(mirror)
    board_or_fp.Add(t)
    return t

def fp_libpath(fpid):
    lib, name = fpid.split(":")
    if lib == "cambridge_reverb":
        return os.path.join(REPO_KI, "footprints", "cambridge_reverb.pretty"), name
    return os.path.join(SYS_FP, lib + ".pretty"), name

def mm(v): return pcbnew.FromMM(v)
def V(x, y): return pcbnew.VECTOR2I(mm(x), mm(y))

def make_nets(board, comps):
    netmap = {}
    for n in sorted({n for c in comps for n in c["nets"].values()}):
        ni = pcbnew.NETINFO_ITEM(board, n)
        board.Add(ni); netmap[n] = ni
    return netmap

LOADED = [100]
def load_fp(fpid):
    """A footprint from its library file, with its library link ("Lib:Name", as in the schematic's Footprint field).

    To load one, KiCad reads the whole library folder and draws an identifier for every item in it. It sorts the board file
    by these, and the router takes the nets in the order of the file: one unused file more in a library, and the same board
    was routed another way (errata #61). So the numbers start anew after each file, and the footprint is a copy with those."""
    fp = pcbnew.FootprintLoad(*fp_libpath(fpid))
    if fp is None: return None
    LOADED[0] += 1; pcbnew.KIID.SeedGenerator(LOADED[0])
    fp = fp.Duplicate().Cast(); fp.SetFPID(pcbnew.LIB_ID(*fpid.split(":"))); return fp

# footprints that no symbol stands for: "board only", so that KiCad does not take them for left-overs of a deleted part
HOLE_FP, FID_FP = "MountingHole:MountingHole_3.2mm_M3", "Fiducial:Fiducial_1mm_Mask2mm"
def missing_footprints():
    """Footprint names of this profile for which there is no file."""
    want = {c["fp"] for c in g.COMPONENTS if c["fp"]} | {HOLE_FP} | ({FID_FP} if PROFILE == "smd" else set())
    return sorted(w for w in want if not os.path.exists(os.path.join(*fp_libpath(w)) + ".kicad_mod"))

def add_footprint(board, c, x, y, netmap, rot=0):
    fp = load_fp(c["fp"])
    board.Add(fp)
    fp.SetReference(c["ref"]); fp.SetValue(c["value"])
    if c.get("path"):                        # the link to the symbol: without it "Update PCB from schematic" puts a second
        fp.SetPath(pcbnew.KIID_PATH(c["path"])); fp.SetSheetname(c["sheet"]); fp.SetSheetfile(c["sheetfile"])     # copy of every part on the board (errata #61)
    if "(opt)" in c["value"]:                # optional MRB caps: on the board, not fitted
        fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_DNP)   # -> excluded from the JLC position file
    fp.Value().SetVisible(c["libsym"] == "TP")   # a test point's value IS its silk label (net alias)
    LBL[c["ref"]] = style_ref(fp, c)
    fp.SetPosition(V(x, y))
    if rot:
        fp.SetOrientationDegrees(rot)
    for pad in fp.Pads():
        net = c["nets"].get(pad.GetNumber())
        if net and net in netmap:
            pad.SetNet(netmap[net])
        if pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and LAYERS == 4:
            # no pad copper on an inner layer unless something connects there: the plane's
            # opening around this pin is then set by the hole (errata #31)
            pad.SetRemoveUnconnected(True); pad.SetKeepTopBottom(True)
        if pad.GetAttribute() == pcbnew.PAD_ATTRIB_SMD and net == "GND":
            # SMD ground pads connect SOLID into the top pour (no thermal spokes to
            # starve; reflow/hot-air does not care) -- THT pads keep thermal reliefs
            pad.SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    return fp

def outline(board, w, h):
    pts = [(0, 0), (w, 0), (w, h), (0, h), (0, 0)]
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetStart(V(ax, ay)); seg.SetEnd(V(bx, by))
        seg.SetLayer(pcbnew.Edge_Cuts); seg.SetWidth(mm(0.15))
        board.Add(seg)

def gnd_pour(board, netmap, w, h, layer=None):
    """layer=None: the bottom layer. On a 4-layer board that is a solid GND PLANE (named
    plane_GND_B: no tracks are routed on it) -- the reference for the In2 traces 0.21 mm
    above it and the board's shield towards the chassis. layer=F.Cu: the top GND pour
    around the component-side traces."""
    if "GND" not in netmap:
        return
    zone = pcbnew.ZONE(board)
    zone.SetLayer(pcbnew.B_Cu if layer is None else layer)
    zone.SetNetCode(netmap["GND"].GetNetCode())
    zone.SetAssignedPriority(0)
    if layer == pcbnew.F_Cu:
        # top pour: copper for the SMD ground pads (they carry a SOLID per-pad
        # override) and shielding; it does NOT put thermal spokes on the through-
        # hole pads -- those ground through the In1 plane
        zone.SetPadConnection(pcbnew.ZONE_CONNECTION_NONE)
        zone.SetZoneName("pour_GND_F")
        zone.SetLocalClearance(mm(POUR_CLEAR)); zone.SetMinThickness(mm(POUR_MIN_W))
    elif LAYERS == 4:
        # bottom PLANE: the In1 plane grounds every through-hole pad (thermal reliefs there);
        # this one makes no pad connections, so the solder side of a ground pin is an
        # ordinary pad to solder -- the two planes are tied by the stitching vias
        zone.SetPadConnection(pcbnew.ZONE_CONNECTION_NONE)
        zone.SetZoneName("plane_GND_B")
        zone.SetLocalClearance(mm(PLANE_CLEAR))
    sps = zone.Outline(); sps.NewOutline()
    for (px, py) in [(0.5, 0.5), (w - 0.5, 0.5), (w - 0.5, h - 0.5), (0.5, h - 0.5)]:
        sps.Append(mm(px), mm(py))
    zone.SetIsFilled(True)
    board.Add(zone)

def inner_plane(board, netmap, w, h):
    """In1 = solid GND plane, the reference for every F.Cu trace. (In2 is the inner signal
    layer; its reference is the B.Cu plane, see gnd_pour.) Through-hole ground pads connect
    with thermal reliefs; SMD ground pads get a via (stitch.fanout)."""
    zone = pcbnew.ZONE(board)
    zone.SetLayer(pcbnew.In1_Cu)
    zone.SetNetCode(netmap["GND"].GetNetCode())
    zone.SetAssignedPriority(0)
    zone.SetZoneName("plane_GND")
    zone.SetLocalClearance(mm(PLANE_CLEAR))
    sps = zone.Outline(); sps.NewOutline()
    for (px, py) in [(0.5, 0.5), (w - 0.5, 0.5), (w - 0.5, h - 0.5), (0.5, h - 0.5)]:
        sps.Append(mm(px), mm(py))
    zone.SetIsFilled(True)
    board.Add(zone)

def _seg_dist(x, y, t):
    """Distance (mm) from a point to a track's centre line."""
    ax, ay, bx, by = (pcbnew.ToMM(v) for v in (t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y))
    dx, dy = bx - ax, by - ay; L2 = dx * dx + dy * dy
    k = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / L2)) if L2 > 1e-12 else 0.0
    return math.dist((x, y), (ax + k * dx, ay + k * dy))

def stitching_vias(board, netmap, w, h, pitch=FENCE_PITCH, inset=FENCE_INSET):
    """The ground FENCE: GND vias around the perimeter every 5 mm (Part 4 asked 15), tying
    the top pour and the two planes together along the board edge so the edge of the
    plane pair is closed. Skips the corner holes, the wiring-edge pads and the SMD
    board's left-edge jack pads."""
    if "GND" not in netmap:
        return 0
    pads = [(pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y), pcbnew.ToMM(max(p.GetSize().x, p.GetSize().y)) / 2)
            for fp in board.GetFootprints() for p in fp.Pads()]
    holes = hole_points()
    segs = [(t, pcbnew.ToMM(t.GetWidth()) / 2) for t in board.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() != "GND"]
    pts = []
    n_x = max(1, int((w - 2 * inset) // pitch)); n_y = max(1, int((h - 2 * inset) // pitch))
    for i in range(n_x + 1):
        x = inset + (w - 2 * inset) * i / n_x
        pts += [(x, inset), (x, h - inset)]
    for j in range(1, n_y):
        y = inset + (h - 2 * inset) * j / n_y
        pts += [(inset, y), (w - inset, y)]
    n = 0
    for x, y in pts:
        if any(math.dist((x, y), hc) < 5.0 for hc in holes):
            continue
        if any(math.dist((x, y), (px, py)) < pr + 1.6 for px, py, pr in pads):
            continue
        if any(_seg_dist(x, y, t) < hw + 0.4 + 0.45 for t, hw in segs):       # the LM1875 block's own tracks
            continue
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(V(x, y)); v.SetDrill(mm(0.4)); v.SetWidth(mm(0.8))
        v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetNetCode(netmap["GND"].GetNetCode()); v.SetLocked(True)
        v.SetRemoveUnconnected(True); v.SetKeepStartEnd(True)
        board.Add(v); n += 1
    return n

def _merged_intervals(iv, min_gap=0.0):
    iv = sorted(iv); out = []
    for a, b in iv:
        if out and a <= out[-1][1] + min_gap:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out

def footprint_keepouts(board, min_gap=0.5):
    """'No routes through footprints': for every real part, rule areas (tracks disallowed,
    vias too under SMD parts; component side F.Cu) covering the space BETWEEN its pads -- the strips between
    the pins of a row and the body between two rows -- across the full courtyard. A
    trace can still reach any pad from the outside; it can no longer sneak between the
    legs of a resistor, under a DIP, or through the toroid. The router sees them as
    Specctra keepouts, KiCad DRC checks them afterwards."""
    # power-only parts (every pad on a HighCurrent / Power / GND net: the bridge, filter
    # cans, output cap, clamp diodes, transformer and speaker pads ...) are exempt: the
    # 1.5 mm rail traces have to pass somewhere, and a rail under a rail part is not the
    # noise path this rule exists for
    import json
    pro = json.load(open(os.path.join(REPO_KI, "cambridge_reverb.kicad_pro")))
    power_nets = {p["pattern"] for p in pro["net_settings"]["netclass_patterns"]
                  if p["netclass"] in ("HighCurrent", "Power")} | {"GND"}
    n = 0
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        if ref.startswith(("TP", "FID", "H")) or fp.GetFPIDAsString().startswith("MountingHole"):
            continue
        pads = list(fp.Pads())
        if len(pads) < 2:
            continue
        if all(p.GetNetname() in power_nets for p in pads):
            continue
        cy = fp.GetCourtyard(pcbnew.F_CrtYd)
        bb = cy.BBox() if cy.OutlineCount() else fp.GetBoundingBox(False, False)
        X0, Y0, X1, Y1 = (pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom()))
        pbs = [p.GetBoundingBox() for p in pads]
        pinfo = [(pcbnew.ToMM(b.GetLeft()), pcbnew.ToMM(b.GetRight()), pcbnew.ToMM(b.GetTop()), pcbnew.ToMM(b.GetBottom()), p.GetNetname())
                 for p, b in zip(pads, pbs)]
        xs = _merged_intervals([(l, r) for l, r, _, _, _ in pinfo])
        ys = _merged_intervals([(t, b) for _, _, t, b, _ in pinfo])
        multirow = len(ys) > 1                       # DIP / two-row parts: the body rect below covers the middle
        rects = []
        for (a0, a1), (b0, b1) in zip(xs, xs[1:]):
            if b0 - a1 < min_gap:
                continue
            left = [q for q in pinfo if q[1] <= a1 + 1e-6 and q[1] > a0 - 1e-6]
            right = [q for q in pinfo if q[0] >= b0 - 1e-6 and q[0] < b1 + 1e-6]
            # adjacent pins that share a net (a unity buffer's out/-in, a pot's wiper tied to
            # its end) need the tiny link between them: no strip there, per row
            rows = {}
            for q in left + right:
                rows.setdefault(round((q[2] + q[3]) / 2, 1), set()).add(q[4])
            if multirow:
                for yc, nets in rows.items():
                    if len(nets) > 1:
                        band = [q for q in left + right if round((q[2] + q[3]) / 2, 1) == yc]
                        y0 = min(q[2] for q in band) - 0.3; y1 = max(q[3] for q in band) + 0.3
                        rects.append((a1, max(Y0, y0), b0, min(Y1, y1)))   # pin-row band only
            else:
                if any(len(n) > 1 for n in rows.values()) or len(set(q[4] for q in left + right)) > 1:
                    rects.append((a1, Y0, b0, Y1))                          # full courtyard height
        for (a0, a1), (b0, b1) in zip(ys, ys[1:]):
            if b0 - a1 >= min_gap: rects.append((X0, a1, X1, b0))
        # vias: forbidden under SMD parts (assembly), allowed under through-hole parts -- a via
        # beneath a resistor body is not a route through it, and the inner-layer runs need a
        # way up to the pads (without this a third of the links stayed open)
        smd_part = any(p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD for p in pads)
        for x0, y0, x1, y1 in rects:
            z = pcbnew.ZONE(board)
            z.SetIsRuleArea(True); z.SetZoneName(f"kp_{ref}")
            z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(smd_part)
            z.SetDoNotAllowCopperPour(False); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
            # component side only: a B.Cu trace under a part has the whole board and the In1
            # GND plane between itself and the part (and In2 is under the plane too). With
            # the keepouts on both outer layers the router left a third of the links open.
            ls = pcbnew.LSET(); ls.addLayer(pcbnew.F_Cu)
            z.SetLayerSet(ls)
            sps = z.Outline(); sps.NewOutline()
            for px, py in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]:
                sps.Append(mm(px), mm(py))
            board.Add(z); n += 1
    return n

def set_pad1(fp, x, y, rot):
    """Rotate the footprint and put its pad 1 at (x, y)."""
    fp.SetOrientationDegrees(rot); fp.SetPosition(V(0, 0))
    p = next(p for p in fp.Pads() if p.GetNumber() == "1").GetPosition()
    fp.SetPosition(pcbnew.VECTOR2I(mm(x) - p.x, mm(y) - p.y))

def put_cluster(fps, ic, px, py):
    """Place an edge IC with its pin 1 at (px, py) and its fixed block round it (CLUSTER)."""
    set_pad1(fps[ic][1], px, py, 0)
    for ref, x, y, rot, *_ in CLUSTER[PROFILE]["parts"]:
        set_pad1(fps[ref][1], px + x, py + y, rot)

def cluster_label(fps, ref):
    """Label centre RELATIVE TO THE IC'S PIN 1, if the block's table gives one, else None."""
    for r, x, y, rot, *lbl in CLUSTER[PROFILE]["parts"]:
        if r == ref and lbl: return lbl[0]
    return None

def cluster_box(fps, ic):
    """Extent of the block relative to pin 1, outlines and labels: (x0, x1, y1)."""
    put_cluster(fps, ic, 0.0, 0.0); xs, ys = [], []
    for ref in [ic] + [r for r, *_ in CLUSTER[PROFILE]["parts"]]:
        fp = fps[ref][1]; w, h, ox, oy = raw_bbox_mm(fp)
        cx = pcbnew.ToMM(fp.GetPosition().x) + ox; cy = pcbnew.ToMM(fp.GetPosition().y) + oy
        xs += [cx - w / 2, cx + w / 2]; ys.append(cy + h / 2)
        if ref != ic:
            lx, ly = cluster_label(fps, ref) or (cx, cy - h / 2 - LBL_OFF); lw = LBL[ref][1]
            xs += [lx - lw / 2, lx + lw / 2]; ys.append(ly + LBL_H / 2)
    return min(xs), max(xs), max(ys)

def cluster_tracks(board, fps):
    """The block's own copper, drawn here and LOCKED (Freerouting gets it as `(type fix)` and
    connects to it): the decoupling across the supply pins, the summing node, the output bus,
    the Zobel and the feedback tap. Every point that names a pad is checked against the net."""
    n = 0
    for ic in EDGE_IC:
        if ic not in fps: continue
        o = next(p for p in fps[ic][1].Pads() if p.GetNumber() == "1").GetPosition()
        for net, layer, width, points in CLUSTER[PROFILE]["tracks"]:
            code = board.FindNet(net).GetNetCode(); P = []
            for q in points:
                if isinstance(q, str):
                    ref, num = q.split(".")
                    pad = next(p for p in fps[ref][1].Pads() if p.GetNumber() == num)
                    if pad.GetNetname() != net:
                        raise SystemExit(f"gen_pcb: CLUSTER track of {net} ends on {q}, which is {pad.GetNetname()}")
                    P.append(pad.GetPosition())
                else:
                    P.append(pcbnew.VECTOR2I(o.x + mm(q[0]), o.y + mm(q[1])))
            if layer == "via":
                import stitch
                for q in P: stitch._via(board, pcbnew.ToMM(q.x), pcbnew.ToMM(q.y), code); n += 1
                continue
            for a, b in zip(P, P[1:]):
                t = pcbnew.PCB_TRACK(board); t.SetStart(a); t.SetEnd(b)
                t.SetWidth(mm(width)); t.SetLayer(board.GetLayerID(layer)); t.SetNetCode(code)
                t.SetLocked(True); board.Add(t); n += 1
    return n

def fixed_ways(board, fps):
    """FIXED_WAYS: tracks from pad to pad, in slants of 45 degrees and straight pieces."""
    n = 0
    for net, layer, width, one, shape, two in FIXED_WAYS.get(PROFILE, []):
        a, b = (next(p for p in fps[q.split(".")[0]][1].Pads() if p.GetNumber() == q.split(".")[1]) for q in (one, two))
        if {a.GetNetname(), b.GetNetname()} != {net}: raise SystemExit(f"gen_pcb: FIXED_WAYS: {one} and {two} are not both on {net}")
        p, q = a.GetPosition(), b.GetPosition(); dx, dy = q.x - p.x, q.y - p.y; m = min(abs(dx), abs(dy)); at = pcbnew.VECTOR2I
        sx, sy = (m if dx > 0 else -m), (m if dy > 0 else -m)
        bends = {"/|": [at(p.x + sx, p.y + sy)], "|/": [at(q.x - sx, q.y - sy)]}.get(shape) or [at(p.x, q.y + mm(shape)), at(q.x, q.y + mm(shape))]
        P = [p, *bends, q]
        for s, e in zip(P, P[1:]):
            if s == e: continue
            t = pcbnew.PCB_TRACK(board); t.SetStart(s); t.SetEnd(e); t.SetWidth(mm(width)); t.SetLayer(board.GetLayerID(layer)); t.SetNet(a.GetNet()); t.SetLocked(True); board.Add(t); n += 1
    return n

def keepouts(board, w, h, edge=2.0, hole_r=3.6):
    """Rule areas (no tracks / vias, pours allowed) that the Specctra export hands
    to Freerouting as keepouts: a 2 mm frame inside the board edge (KiCad's
    copper-to-edge rule is 0.5 mm; the router only knows the outline) and a square
    around each M3 hole (its 0.5 mm local clearance does not survive the export).
    Without them the SMD board's left-edge jack pads invited 45 mm of trace along
    the edge and under a mounting hole. On every layer that carries tracks, the inner one
    included (until 2026-12 only on the outer two: GUITAR_IN ran 1.4 mm from the edge on In2,
    outside its own via fence -- errata #61)."""
    rects = [(0.3, 0.3, w - 0.3, edge), (0.3, h - edge, w - 0.3, h - 0.3),
             (0.3, 0.3, edge, h - 0.3), (w - edge, 0.3, w - 0.3, h - 0.3)]
    for cx, cy in hole_points():
        rects.append((cx - hole_r, cy - hole_r, cx + hole_r, cy + hole_r))
    for x0, y0, x1, y1 in rects:
        z = pcbnew.ZONE(board)
        z.SetIsRuleArea(True)
        z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True)
        z.SetDoNotAllowCopperPour(False); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
        ls = pcbnew.LSET(); ls.addLayer(pcbnew.F_Cu); ls.addLayer(pcbnew.B_Cu); ls.addLayer(pcbnew.In2_Cu)
        z.SetLayerSet(ls)
        sps = z.Outline(); sps.NewOutline()
        for px, py in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]:
            sps.Append(mm(px), mm(py))
        board.Add(z)

def hole_lands(board, land_r=3.8):
    """A copper-free land on both outer layers round each M3 hole. The ground pour and the
    bottom plane used to run to 0.55 mm from the hole: a screw head (5.5-6 mm), a metal
    standoff or a washer (7 mm) then sits on solder mask over GROUND copper, and mask is
    not insulation -- up to four accidental chassis bonds beside the one that is meant
    (errata #40). 3.8 mm radius clears a 7 mm washer; the inner plane is not touched."""
    n = 0
    for k, (cx, cy) in enumerate(hole_points()):
        z = pcbnew.ZONE(board)
        z.SetIsRuleArea(True); z.SetZoneName(f"land_H{k + 1}")
        z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowCopperPour(True)
        z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
        ls = pcbnew.LSET(); ls.addLayer(pcbnew.F_Cu); ls.addLayer(pcbnew.B_Cu)
        z.SetLayerSet(ls)
        sps = z.Outline(); sps.NewOutline()
        for i in range(48):
            a = 2 * math.pi * i / 48
            sps.Append(mm(cx + land_r * math.cos(a)), mm(cy + land_r * math.sin(a)))
        board.Add(z); n += 1
    return n

# Live bare metal that lies flat on the board: the two clips of the fuse holder (Keystone 3517: a base of
# 6.4 x 6.3 mm between its two pins, tinned brass; Eaton 1A5601-01: the same). part -> half width, half depth of one base, with 0.4 mm to spare
BARE_METAL = {"F1": (3.6, 3.55)}
def clip_lands(board):
    """Nothing of another net under the clips of F1 on the component side. One clip is VRAW, i.e. BEFORE the fuse,
    the other +33V5, and what kept them from the ground pour, two ground vias and (THT) the VREG_IN track was the
    solder mask, which is not insulation: the reason for hole_lands(), errata #40. No pour and no via under the whole
    base; no track either, except along the row of the two pins and to them from outside: the clip's own (errata #65)."""
    n = 0
    for ref, (hw, hd) in BARE_METAL.items():
        clips = {}
        for p in board.FindFootprintByReference(ref).Pads():
            clips.setdefault(p.GetNumber(), []).append((pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y), pcbnew.ToMM(p.GetSize().y) / 2))
        for num, pins in sorted(clips.items()):
            (xa, y, r), (xb, yb, _) = pins
            assert abs(y - yb) < 1e-6, f"{ref} is turned: clip_lands() expects its pins in one row"
            x, pin = (xa + xb) / 2, abs(xb - xa) / 2; a, b = r + 0.05, r + 0.95; w = pin - 0.7      # a..b: beside the pins; w: free way to a pin from outside
            shapes = [("land", [(-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd)])] + [
                      ("side", [(-hw, s * hd), (hw, s * hd), (hw, s * b), (w, s * b), (w, s * a), (-w, s * a), (-w, s * b), (-hw, s * b)]) for s in (-1, 1)]
            for k, (what, pts) in enumerate(shapes):
                z = pcbnew.ZONE(board); z.SetIsRuleArea(True); z.SetZoneName(f"{what}_{ref}_{num}{k or ''}")
                z.SetDoNotAllowTracks(what == "side"); z.SetDoNotAllowVias(True); z.SetDoNotAllowCopperPour(True)
                z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False); z.SetLayer(pcbnew.F_Cu)
                sps = z.Outline(); sps.NewOutline()
                for dx, dy in pts: sps.Append(mm(x + dx), mm(y + dy))
                board.Add(z); n += 1
    return n

def fiducials(board, w, h):
    """Three 1 mm copper / 2 mm mask fiducials for the pick-and-place camera (JLCPCB asks
    for >= 3 on the assembled side; a non-symmetric set so orientation is unambiguous).
    Two sit in the top margin between the corner holes' courtyards and the first row of
    parts, the third in the right-hand margin above the corner hole (the wiring edge
    carries the pad labels now) -- all >= 4 mm from the board edge (JLC: >= 3.85 mm)."""
    for i, (x, y) in enumerate([(12.0, 4.0), (w - 12.0, 4.0), (w - 4.0, h - 16.0)]):
        fp = load_fp(FID_FP); fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_BOARD_ONLY)
        board.Add(fp); fp.SetReference(f"FID{i+1}"); fp.Reference().SetVisible(False); fp.Value().SetVisible(False)
        fp.SetPosition(V(x, y))

def mounting_holes(board):
    for i, (x, y) in enumerate(hole_points()):
        fp = load_fp(HOLE_FP); fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_BOARD_ONLY)
        # unique references: the Specctra DSN exporter (route_board.py) refuses duplicates
        board.Add(fp); fp.SetReference(f"H{i+1}"); fp.Reference().SetVisible(False)
        fp.SetPosition(V(x, y))
        for pad in fp.Pads():            # keep the GND pour 0.5 mm off the NPTH hole edge
            pad.SetLocalClearance(mm(0.5))

# ---------------------------------------------------------------------------
# Placement helpers: work in bounding-box space (no text), then move the anchor.
def raw_bbox_mm(fp):
    """Text-less bounding box: (w, h, centre offset x, centre offset y) from the anchor."""
    bb = fp.GetBoundingBox(False, False)
    return (pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight()),
            pcbnew.ToMM(bb.GetCenter().x) - pcbnew.ToMM(fp.GetPosition().x),
            pcbnew.ToMM(bb.GetCenter().y) - pcbnew.ToMM(fp.GetPosition().y))

def bbox_mm(fp):
    """Placement cell = the part plus its silkscreen label strip (above or below it)."""
    w, h, ox, oy = raw_bbox_mm(fp)
    ref = fp.GetReference()
    mode, lw = LBL.get(ref, (None, 0.0))
    # a label ABOVE a part shares the gap to the part above it; a note BELOW a part takes its
    # full strip, because the part underneath may push its own label up into that same gap
    top = STRIP_CELL if mode == "above" else 0.0
    bot = 0.0
    if mode != "above":
        lw = 0.0
    if ref in NOTE:
        bot += STRIP; lw = max(lw, len(NOTE[ref]) * LBL_W)
    return max(w, lw), h + top + bot, ox, oy + (bot - top) / 2

def place_labels(board, fps):
    """The texts that have a fixed place: at the LM1875's tab, the notes, the cathode marks."""
    for ref, (c, fp) in fps.items():
        w, h, ox, oy = raw_bbox_mm(fp)
        cx = pcbnew.ToMM(fp.GetPosition().x) + ox; cy = pcbnew.ToMM(fp.GetPosition().y) + oy
        if ref in TAB_TEXT:                     # beside the IC's tab, right-aligned: name + what the tab is connected to
            xr, lines = TAB_TEXT[ref]
            o = next(p for p in fp.Pads() if p.GetNumber() == "1").GetPosition(); px, py = pcbnew.ToMM(o.x), pcbnew.ToMM(o.y)
            for dy, text in lines:
                if text is None: fp.Reference().SetPosition(V(px + xr - LBL[ref][1] / 2, py + dy))
                else: silk_text(fp, board, text, px + xr - len(text) * LBL_W * 0.98 / 2, py + dy)
        if ref in NOTE:
            silk_text(fp, board, NOTE[ref], cx, cy + h / 2 + STRIP - LBL_OFF + 0.1)
        if c["fp"].endswith(("D_SMA", "D_SOD-123", "LED_D3.0mm")):    # bar and flat side alone are easy to miss on a hand-checked board
            k = next(p for p in fp.Pads() if p.GetNumber() == "1").GetPosition(); kx, ky = pcbnew.ToMM(k.x), pcbnew.ToMM(k.y)
            silk_text(fp, board, "K", cx + (w / 2 + 0.55) * (1 if kx > cx else -1), ky)

def first_place(fp, mode):
    """Where a name stands before the search (x, y, angle): above the part, or in the middle of a big one."""
    if mode == "above":
        w, h, ox, oy = raw_bbox_mm(fp)
        return pcbnew.ToMM(fp.GetPosition().x) + ox, pcbnew.ToMM(fp.GetPosition().y) + oy - h / 2 - LBL_OFF, 0
    name = fp.GetFPIDAsString().split(":")[-1]
    xs, ys = zip(*(_xy(p.GetPosition()) for p in fp.Pads())); x, y = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    return x, y - (5.0 if name.startswith("Inductor_MRB") else 0.0), 90 if name.startswith("DIP-") else 0

# ---- where the names stand -------------------------------------------------------
# A name has to stand clearly nearer to its own part than to any other. In a fixed place above
# the part, in the gap to the next row, 74 of the 182 names of the THT board were nearer to a
# WRONG part (errata #63) -- on a board where some 70 equal resistors are fitted by hand.
# So: every place within NAME_REACH of the part, level or upright, is tried on a raster. It has to be
# clear of everything in NAME_CLEAR; among those the cheapest is taken: close to its own part and
# at least 0.8 mm further from the next one, above the part rather than below or beside it, level,
# in the middle of the part, not on a via (a hole in a letter), not under the part.
NAME_CLEAR = {"own": 0.02, "part": 0.10, "silk": 0.10, "pad": 0.20, "name": 0.20, "edge": 0.60}     # mm, from the ink of a name to its own part / another part / other print / ...
NAME_REACH = 1.6           # mm between a name and its part, at most
RASTER = 0.05              # mm

def _walk(points, step=0.1):
    """Points every `step` mm along a line through these points."""
    out = [points[0]]
    for a, b in zip(points, points[1:]):
        n = max(1, math.ceil(math.dist(a, b) / step)); out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n + 1)]
    return out
def _xy(p): return pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)
def ink(q):
    """What a text or a drawing prints: points along the middle of its lines, and half their width (mm)."""
    out = []
    if q.GetClass() != "PCB_SHAPE":
        whole = q.GetEffectiveTextShape()             # (has a name of its own because its strokes die with it)
        for s in whole.GetSubshapes(): k = s.Cast().GetSeg(); out += _walk([_xy(k.A), _xy(k.B)])
        return out, pcbnew.ToMM(q.GetTextThickness()) / 2
    k, (ax, ay), (bx, by) = q.GetShape(), _xy(q.GetStart()), _xy(q.GetEnd())
    if k == pcbnew.SHAPE_T_SEGMENT: out = _walk([(ax, ay), (bx, by)])
    elif k == pcbnew.SHAPE_T_RECT: out = _walk([(ax, ay), (bx, ay), (bx, by), (ax, by), (ax, ay)])
    elif k in (pcbnew.SHAPE_T_CIRCLE, pcbnew.SHAPE_T_ARC):
        (cx, cy), r = _xy(q.GetCenter()), pcbnew.ToMM(q.GetRadius()); a0, turn = 0.0, 2 * math.pi
        if k == pcbnew.SHAPE_T_ARC: a0, turn = (math.radians(v.AsDegrees()) for v in (q.GetArcAngleStart(), q.GetArcAngle()))
        n = max(8, math.ceil(abs(turn) * r / 0.1)); out = [(cx + r * math.cos(a0 + turn * i / n), cy + r * math.sin(a0 + turn * i / n)) for i in range(n + 1)]
    elif k == pcbnew.SHAPE_T_POLY:
        ps = q.GetPolyShape()
        for i in range(ps.OutlineCount()): o = ps.Outline(i); out += _walk([_xy(o.CPoint(j % o.PointCount())) for j in range(o.PointCount() + 1)])
    return out, pcbnew.ToMM(q.GetWidth()) / 2
def _pad_outline(p):
    ps = p.GetEffectivePolygon(); o = ps.Outline(0)
    return [_xy(o.CPoint(i)) for i in range(o.PointCount())]

def bodies(board):
    """{part: its outline as the eye takes it, the convex hull of its drawing and its pads (corners in order, mm)}"""
    import numpy as np
    out = {}
    for fp in board.GetFootprints():
        if fp.GetReference().startswith("FID") or "MountingHole" in fp.GetFPIDAsString(): continue
        P = [p for q in fp.GraphicalItems() if q.GetClass() == "PCB_SHAPE" and q.GetLayer() in (pcbnew.F_Fab, pcbnew.F_SilkS) for p in ink(q)[0]]
        P = sorted({(round(x, 3), round(y, 3)) for x, y in P + [c for p in fp.Pads() for c in _pad_outline(p)]}); H = []
        for run in (P, P[::-1]):
            h = []
            for p in run:
                while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) <= (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]): h.pop()
                h.append(p)
            H += h[:-1]
        out[fp.GetReference()] = np.array(H)
    return out
def _gap(P, H):
    """Smallest distance from the points P to the area inside the outline H."""
    import numpy as np
    d = np.roll(H, -1, 0) - H; v = np.asarray(P)[:, None] - H[None]
    if ((d[:, 0] * v[..., 1] - d[:, 1] * v[..., 0]) >= 0).all(1).any(): return 0.0
    u = np.clip((v * d).sum(2) / (d ** 2).sum(1), 0, 1)
    return float(np.sqrt(((v - u[..., None] * d) ** 2).sum(2)).min())

def name_distances(board, B=None):
    """{part: (mm from its printed name to the part, mm to the nearest other part, which one)}"""
    B = B or bodies(board); box = {r: (*H.min(0), *H.max(0)) for r, H in B.items()}; out = {}
    for fp in board.GetFootprints():
        r = fp.GetReference()
        for t in (fp.Reference(), fp.Value()) if r in B else ():        # (a test point shows its value: the name of its net)
            if not t.IsVisible() or t.GetLayer() != pcbnew.F_SilkS: continue
            P, half = ink(t); xs, ys = zip(*P); near, reach = [], 5.0
            while not near and reach < 1000:
                near = [k for k, b in box.items() if k != r and b[0] < max(xs) + reach and b[2] > min(xs) - reach and b[1] < max(ys) + reach and b[3] > min(ys) - reach]; reach *= 2
            other, k = min(((_gap(P, B[k]), k) for k in near), default=(99.0, "nothing"))
            out[r] = (max(0.0, _gap(P, B[r]) - half), max(0.0, other - half), k)
    return out
def label_problems(board, margin=0.1, distances=None):
    """Parts whose name does not stand clearly (by `margin` mm) nearer to them than to any other part."""
    return [f"{r}: its name is {own:.2f} mm from it and {other:.2f} mm from {k}" for r, (own, other, k) in sorted((distances or name_distances(board)).items()) if other < own + margin]

def place_names(board):
    """Move every name to the best place there is (see above). Returns a line that says how it went."""
    import numpy as np
    from PIL import Image, ImageDraw
    from scipy.ndimage import distance_transform_edt
    from scipy.signal import fftconvolve
    fps = {fp.GetReference(): fp for fp in board.GetFootprints()}; B = bodies(board); box = {r: (*H.min(0), *H.max(0)) for r, H in B.items()}
    mode = {c["ref"]: label_mode(fps[c["ref"]], c) for c in g.COMPONENTS if c["ref"] in fps}
    names = {r: fps[r].Reference() for r, m in mode.items() if m in ("above", "inside")}
    W, H = int(BW / RASTER) + 1, int(BH / RASTER) + 1; cells = lambda P: [(x / RASTER, y / RASTER) for x, y in P]; HALF = LBL_T / 2
    def picture(w, h): im = Image.new("1", (w, h)); return im, ImageDraw.Draw(im)
    def away(im):                             # mm from the edge of a stroke whose middle is here to the nearest thing in the picture
        return distance_transform_edt(~np.asarray(im)).astype(np.float32) * RASTER - HALF if im.getbbox() else np.full(im.size[::-1], 99.0, np.float32)
    # what does not move: the other print (the middle of its lines), pads and holes, vias
    (silk, ds), (pads, dp), (vias, dv) = picture(W, H), picture(W, H), picture(W, H)
    mine = {t.m_Uuid.AsString() for t in names.values()}
    for q in [q for fp in fps.values() for q in [*fp.GraphicalItems(), fp.Reference(), fp.Value()]] + list(board.GetDrawings()):
        if q.GetLayer() == pcbnew.F_SilkS and q.m_Uuid.AsString() not in mine and (q.GetClass() == "PCB_SHAPE" or q.IsVisible()): ds.point([(round(x), round(y)) for x, y in cells(ink(q)[0])], 1)
    for p in (p for fp in fps.values() for p in fp.Pads()): dp.polygon(cells(_pad_outline(p)), fill=1, outline=1)
    for v in (t for t in board.GetTracks() if t.GetClass() == "PCB_VIA"):
        (x, y), = cells([_xy(v.GetPosition())]); r = pcbnew.ToMM(v.GetDrillValue()) / 2 / RASTER; dv.ellipse([x - r, y - r, x + r, y + r], fill=1)
    e = int((NAME_CLEAR["edge"] + HALF) / RASTER) + 1; taken = np.ones((H, W), bool); taken[e:-e, e:-e] = False
    taken |= (away(silk) - HALF < NAME_CLEAR["silk"]) | (away(pads) < NAME_CLEAR["pad"]); Dv = away(vias)
    # every name: the cells its strokes cover, seen from its own middle, level and upright; and where it stands: (x, y, upright?)
    form, at = {}, {}
    for r, t in names.items():
        x, y, a = first_place(fps[r], mode[r]); at[r] = (round(x / RASTER), round(y / RASTER), a // 90); form[r] = []      # (not where it stands now: the same board gives the same places)
        t.SetPosition(V(0, 0))
        for a in (0, 90): t.SetTextAngleDegrees(a); form[r].append(np.unique(np.round(np.array(ink(t)[0]) / RASTER).astype(int), axis=0))
    under = {r: at[r] for r in names if mode[r] == "inside"}
    def best(r):
        """(cost, x, y, upright?) of the best place for the name of r, or None. All in cells of the raster."""
        b = box[r]; m = NAME_REACH + 0.5 + RASTER * max(np.ptp(q, 0).max() for q in form[r])
        x0, y0 = (max(0, int((v - m) / RASTER)) for v in b[:2]); x1, y1 = min(W, int((b[2] + m) / RASTER)), min(H, int((b[3] + m) / RASTER)); w, h = x1 - x0, y1 - y0; win = np.s_[y0:y1, x0:x1]
        def drawn(polygons=(), strokes=()):
            im, d = picture(w, h)
            for P in polygons: d.polygon([(x - x0, y - y0) for x, y in cells(P)], fill=1, outline=1)
            for q in strokes: d.point([(int(x) - x0, int(y) - y0) for x, y in q], 1)
            return away(im)
        near = [k for k in B if k != r and box[k][0] < b[2] + m and box[k][2] > b[0] - m and box[k][1] < b[3] + m and box[k][3] > b[1] - m]
        to_own, to_part = drawn([B[r]]), drawn([B[k] for k in near]); to_name = drawn(strokes=[form[k][a] + (x, y) for k, (x, y, a) in at.items() if k != r and abs(x - (x0 + x1) / 2) < w and abs(y - (y0 + y1) / 2) < h]) - HALF
        no = taken[win] | (to_own < NAME_CLEAR["own"]) | (to_part < NAME_CLEAR["part"]) | (to_name < NAME_CLEAR["name"])
        cx, cy, hx, hy = (b[0] + b[2]) / 2 / RASTER - x0, (b[1] + b[3]) / 2 / RASTER - y0, (b[2] - b[0]) / 2 / RASTER, (b[3] - b[1]) / 2 / RASTER; top = None
        for a, q in enumerate(form[r]):
            lo, size = q.min(0), np.ptp(q, 0); q = q - lo; stamp = np.zeros((size + 1)[::-1], np.float32); stamp[q[:, 1], q[:, 0]] = 1
            if stamp.shape[0] > h or stamp.shape[1] > w: continue
            y, x = np.nonzero(fftconvolve(no.astype(np.float32), stamp[::-1, ::-1], mode="valid") < 0.5)       # (how many cells of the name are not free, for every place at once)
            def look(x, y, q):
                mx, my = x + size[0] / 2 - cx, y + size[1] / 2 - cy                    # its middle, seen from the middle of the part
                clear = lambda D: D[y[:, None] + q[:, 1], x[:, None] + q[:, 0]].min(1)
                own, other = clear(to_own), clear(to_part); level = np.abs(my) > hy; off = np.where(level, np.abs(mx) / hx, np.abs(my) / hy)
                return np.round(np.abs(own - 0.25) + 3.0 * np.maximum(0, 0.8 - (other - own)) + 0.5 * np.minimum(off, 1.5) + np.where(my < -hy, 0.0, np.where(level, 0.4, 0.5)) + 0.6 * a + 0.4 * (clear(Dv[win]) < 0), 4)
            reach = NAME_REACH / RASTER; k = (np.abs(x + size[0] / 2 - cx) < hx + size[0] / 2 + reach) & (np.abs(y + size[1] / 2 - cy) < hy + size[1] / 2 + reach); x, y = x[k], y[k]
            if len(x) > 4000: k = (x % 2 == 0) & (y % 2 == 0); x, y = x[k], y[k]
            if not len(x): continue
            k = np.argsort(look(x, y, q[::5]), kind="stable")[:80]; x, y = x[k], y[k]    # a rough look with every fifth cell of the name, a close one at the best
            cost = look(x, y, q); k = int(np.lexsort((x, y, cost))[0]); c = (float(cost[k]), int(x[k] - lo[0]) + x0, int(y[k] - lo[1]) + y0, a); top = min(top or c, c)
        return top
    todo, none = sorted(names), []
    for turn in range(5):                     # again for the neighbours of those that moved, until nothing changes
        moved = []
        for r in todo:
            c = best(r); new = c[1:] if c else at[r]; none = [k for k in none if k != r]
            if r in under and (c is None or c[0] > 1.75): new = under[r]         # a good place outside is better than the one under the part, a poor one is not
            elif c is None: none.append(r)
            if new != at[r]: at[r] = new; moved.append(r)
        todo = sorted(r for r in names if any(math.dist(at[r][:2], at[k][:2]) * RASTER < 14 for k in moved))
        if not todo: break
    for r, (x, y, a) in at.items():
        names[r].SetTextAngleDegrees(90 * a); names[r].SetPosition(V(round(x * RASTER, 3), round(y * RASTER, 3)))
    D = name_distances(board, B); bad = label_problems(board, distances=D); r = min(D, key=lambda r: D[r][1] - D[r][0]); hidden = sorted(r for r in under if at[r] == under[r])
    return (f"names: {len(names)} placed, {len(bad)} of them not clearly nearest to their own part{': ' + '; '.join(bad) if bad else ''}; the closest call is {r}, by {D[r][1] - D[r][0]:.2f} mm"
            + (f"; under the part itself: {', '.join(hidden)}" if hidden else "") + (f"; NO free place for {', '.join(none)}" if none else ""))

def edge_labels(board, fps, left_refs):
    """Wiring pads: the connector's reference plus what every pad is for. Bottom-edge
    groups: pad labels (vertical) under the pads, the reference under those. Left-edge
    jack groups (SMD board): pad labels to the right of the pads, the reference
    vertical beside them."""
    for ref, labels in PAD_LABELS.items():
        if ref not in fps:
            continue
        c, fp = fps[ref]; t = fp.Reference()
        pads = sorted(fp.Pads(), key=lambda p: p.GetNumber())
        xs = [pcbnew.ToMM(p.GetPosition().x) for p in pads]; ys = [pcbnew.ToMM(p.GetPosition().y) for p in pads]
        half = max(pcbnew.ToMM(max(p.GetSize().x, p.GetSize().y)) for p in pads) / 2 + 0.75   # pad + its silk frame
        if ref in left_refs:
            x0 = max(xs) + half
            for p in pads:
                silk_text(fp, board, labels[p.GetNumber()], x0 + 0.45, pcbnew.ToMM(p.GetPosition().y))
            t.SetPosition(V(x0 + 1.55, (min(ys) + max(ys)) / 2)); t.SetTextAngleDegrees(90)
        else:
            y0 = max(ys) + half
            longest = max((len(v) for v in labels.values()), default=0)
            run = longest * LBL_W * 0.98
            for p in pads:
                silk_text(fp, board, labels[p.GetNumber()], pcbnew.ToMM(p.GetPosition().x), y0 + 0.2 + run / 2, angle=90)
            t.SetPosition(V((min(xs) + max(xs)) / 2, y0 + 0.2 + run + 0.25 + LBL_H / 2))
    for ref, lines in EDGE_NOTE.items():
        if ref not in fps: continue
        c, fp = fps[ref]; pads = list(fp.Pads())
        xs = [pcbnew.ToMM(p.GetPosition().x) for p in pads]; mx = (min(xs) + max(xs)) / 2
        y = max(pcbnew.ToMM(p.GetPosition().y) + pcbnew.ToMM(max(p.GetSize().x, p.GetSize().y)) / 2 for p in pads) + 0.75 + 0.2 + LBL_H / 2
        fp.Reference().SetPosition(V(mx, y))
        for i, text in enumerate(lines): silk_text(fp, board, text, mx, y + (i + 1) * 1.25)

def board_marks(board, w, h, right):
    """Board identity on the top silk, in the margin above the stitching-via row, left of the
    LM1875's own text (`right`), and how to read the names. (Until 2026-12 the bottom silk also
    carried JLCJLCJLCJLC for the order number; JLCPCB leaves the number off on request now,
    see production/smd/README.md.)"""
    for text, y in ((BOARD_ID[PROFILE], 1.55), ("EACH NAME BELONGS TO THE PART NEAREST TO IT", 4.6)):
        half = len(text) * LBL_W * 0.98 / 2
        silk_text(board, board, text, min(w / 2, right - half), y)

def _abs_box(fp):
    """(x, y, w, h) of a placed footprint's outline, mm."""
    w, h, ox, oy = raw_bbox_mm(fp)
    return pcbnew.ToMM(fp.GetPosition().x) + ox - w / 2, pcbnew.ToMM(fp.GetPosition().y) + oy - h / 2, w, h

def put(fp, cx, cy, rot=0):
    """Place the footprint so that its (text-less) bounding box is centred on (cx, cy)."""
    rot += TURNED.get(PROFILE, {}).get(fp.GetReference(), 0); fp.SetOrientationDegrees(rot)
    w, h, ox, oy = bbox_mm(fp)
    fp.SetPosition(V(cx - ox, cy - oy))
    return w, h

def layout_row(row, x0, y, row_h):
    """Lay one shelf out left -> right. Parts no taller than half the row are STACKED
    vertically beside their neighbours (as many as fit in row_h), so a row that holds
    one tall can or DIP does not waste 20 mm of height under every resistor next to it.
    Returns [(c, fp, cx, cy)] and the width used."""
    x, i, out = x0, 0, []
    while i < len(row):
        c, fp, w, h = row[i]
        if h <= row_h / 2 + 1e-6:
            stack, hsum = [], 0.0
            while (i < len(row) and row[i][3] <= row_h / 2 + 1e-6
                   and hsum + row[i][3] + (GAP if stack else 0.0) <= row_h + 1e-6):
                hsum += row[i][3] + (GAP if stack else 0.0); stack.append(row[i]); i += 1
            sw, yy = max(p[2] for p in stack), y
            for c2, fp2, w2, h2 in stack:
                out.append((c2, fp2, x + sw / 2, yy + h2 / 2)); yy += h2 + GAP
            x += sw + GAP
        else:
            out.append((c, fp, x + w / 2, y + h / 2)); x += w + GAP; i += 1
    return out, x - GAP - x0

def shelf_pack(parts, x0, x1, y0, ybot, rot=0):
    """Row ('shelf') packing, keeping the given part order, top->bottom; rows run
    serpentine (left->right, then right->left) so consecutive parts stay
    neighbours across a row wrap; short parts stack beside tall ones (layout_row).
    Returns the y below the last row + (ref, w, h)."""
    sized = []
    for c, fp in parts:
        fp.SetOrientationDegrees(rot)
        w, h, _, _ = bbox_mm(fp)
        sized.append((c, fp, w, h))
    rows, row = [], []
    for item in sized:
        trial = row + [item]
        if row and layout_row(trial, x0, 0.0, max(p[3] for p in trial))[1] > (x1 - x0) + 1e-6:
            rows.append(row); row = [item]
        else:
            row = trial
    if row:
        rows.append(row)
    y, out = y0, []
    for i, row in enumerate(rows):
        row_h = max(h for _, _, _, h in row)
        placed, _ = layout_row(row if i % 2 == 0 else row[::-1], x0, y, row_h)
        for c, fp, cx, cy in placed:
            put(fp, cx, cy, rot)
            w, h, _, _ = bbox_mm(fp)
            out.append((c["ref"], w, h))
        y += row_h + GAP
    return y - GAP, out

# ---------------------------------------------------------------------------
def main():
    """Generate the placed board. If anything goes wrong -- a part that does not fit, a missing
    footprint, a crash -- the board file that was there before is put back (errata #61)."""
    keep = open(OUT, "rb").read() if os.path.exists(OUT) else None
    try:
        return _main()
    except BaseException:
        if keep is not None: open(OUT, "wb").write(keep)
        elif os.path.exists(OUT): os.remove(OUT)
        raise

def _main():
    g.COMPONENTS.clear(); g.build()
    miss = missing_footprints()
    if miss:
        raise SystemExit(f"gen_pcb: no file for these footprints under {SYS_FP} or kicad/footprints: {', '.join(miss)}")
    pcbnew.KIID.SeedGenerator(1)             # KiCad numbers every item at random: the same numbers in every run
    comps = [c for c in g.COMPONENTS if c["fp"]]
    board = pcbnew.NewBoard(OUT)
    board.GetDesignSettings().SetCopperLayerCount(LAYERS)
    netmap = make_nets(board, comps)

    # load everything first (at the origin) so we can measure real bounding boxes
    fps = {c["ref"]: (c, add_footprint(board, c, 0, 0, netmap)) for c in comps}

    sheet_zone = {sh: i for i, (_, shs) in enumerate(ZONES) for sh in shs}
    sheet_order = [sh for _, shs in ZONES for sh in shs] + ["Switching / I-O"]
    zone_parts = [[] for _ in ZONES]; edge_parts = [[] for _ in ZONES]
    in_cluster = set(EDGE_IC) | {r for r, *_ in CLUSTER[PROFILE]["parts"]}
    tp_parts = [[] for _ in ZONES]
    at = lambda ref, c: SHEET_OVERRIDE_BY_PROFILE.get(PROFILE, {}).get(ref, SHEET_OVERRIDE.get(ref, c["sheet"]))      # the sheet it is packed with
    for ref, (c, fp) in fps.items():
        if c["libsym"] == "TP":  tp_parts[sheet_zone[at(ref, c)]].append((c, fp))
        elif ref in in_cluster:  pass                     # placed as one block at the board edge
        elif ref in EDGE_ZONE:   edge_parts[EDGE_ZONE[ref]].append((c, fp))
        elif ref in BODY_ZONE:   zone_parts[BODY_ZONE[ref]].append((c, fp))
        else:
            c = dict(c, sheet=at(ref, c))
            zone_parts[sheet_zone[c["sheet"]]].append((c, fp))

    # inside a zone keep the sheet (signal-chain) grouping; within a sheet sort by
    # height CLASS only -- ICs/big cans (> 8 mm), small cans (> 4.4 mm), then the
    # axials and discs -- so the shelves still pack tightly, but inside a class the
    # parts keep their schematic (signal) order: netlist neighbours stay board
    # neighbours, which is what the router needs in a dense zone
    def hkey(fp):
        h = raw_bbox_mm(fp)[1]
        if h > 4.4:                      # ICs and cans: tallest first (few, no locality to lose)
            return (0, -h)
        return (1, 0.0)                  # axials, discs, chips: schematic order
    for zi, zp in enumerate(zone_parts):
        zp.sort(key=lambda cf: (sheet_order.index(cf[0]["sheet"]), hkey(cf[1])))
        order = ZONE_ORDER_BY_PROFILE.get(PROFILE, {}).get(zi) or ZONE_ORDER.get(zi)
        if order: zp.sort(key=lambda cf: order.index(cf[0]["ref"]) if cf[0]["ref"] in order else len(order))
        for ic, lst in NEAR_BY_PROFILE.get(PROFILE, {}).items():
            by = {cf[0]["ref"]: cf for cf in zp}
            if ic not in by: continue
            before = [by[r[1:]] for r in lst if r[0] == "-" and r[1:] in by]
            after = [by[r] for r in lst if r in by]
            rest = [cf for cf in zp if cf not in before and cf not in after]
            i = rest.index(by[ic])
            zp[:] = rest[:i] + before + [by[ic]] + after + rest[i + 1:]

    def pack_zone(zi, x0, x1, y):
        """Place zone zi between x0..x1 starting at y; returns the y its parts reach."""
        rest = list(zone_parts[zi])
        for ic, z in EDGE_IC.items():          # the edge IC with its block, centred in the column
            if z != zi: continue
            bx0, bx1, by1 = cbox[ic]; px = (x0 + x1) / 2 - (bx0 + bx1) / 2
            put_cluster(fps, ic, px, EDGE_IC_Y)
            kx0, ky0, kx1, ky1 = CLUSTER[PROFILE]["pocket"]; kx0 = min(px + kx0, x0); kx1 += px
            inside = []                        # the free corner of the block takes what fits, in order
            for cf in rest:
                if bbox_mm(cf[1])[0] <= kx1 - kx0 and shelf_pack(inside + [cf], kx0, kx1, EDGE_IC_Y + ky0, 0)[0] <= EDGE_IC_Y + ky1 + 1e-6:
                    inside.append(cf)
            if inside: shelf_pack(inside, kx0, kx1, EDGE_IC_Y + ky0, 0)
            rest = [cf for cf in rest if cf not in inside]
            y = max(y, EDGE_IC_Y + by1 + GAP)
        # test-point strip: a row of labelled 2 mm pads across the top of the zone,
        # where a probe reaches them without leaning over parts
        tps = tp_parts[zi]
        if tps:
            per_row = max(1, int((x1 - x0 + GAP) // TP_W))
            for i, (c, fp) in enumerate(tps):
                r, k = divmod(i, per_row)
                put(fp, x0 + k * TP_W + TP_W / 2, y + r * TP_H + TP_H - 1.6, 0)   # label above, courtyard flush with the cell
            y += ((len(tps) - 1) // per_row + 1) * TP_H + GAP
        ybot, _ = shelf_pack(rest, x0, x1, y, MAIN_BOT) if rest else (y - GAP, [])
        return ybot

    def pack_column(ci, x0, x1):
        y = MAIN_TOP
        for zi in COLUMNS[ci]:
            y = pack_zone(zi, x0, x1, y) + ZONE_VGAP
        return y - ZONE_VGAP

    # floor of every column's width: its widest part, or the narrowest useful column
    ncol = len(COLUMNS)
    X0 = MARGIN + (LEFT_LABEL if LEFT_EDGE.get(PROFILE) else 0.0)     # first column starts right of the jack labels
    cbox = {ic: cluster_box(fps, ic) for ic in EDGE_IC if ic in fps}
    wt = [max(ZONE_WEIGHT.get(z, 1.0) for z in col) for col in COLUMNS]
    left_refs = LEFT_EDGE.get(PROFILE, [])
    left_parts = [(c, fp) for ep in edge_parts for (c, fp) in ep if c["ref"] in left_refs]
    edge_parts = [[(c, fp) for (c, fp) in ep if c["ref"] not in left_refs] for ep in edge_parts]
    edge_w = [[put(fp, 0, 0, 0)[0] for _, fp in ep] for ep in edge_parts]   # wire pads run along the edge
    min_col = 12.0 if PROFILE == "tht" else 10.5     # narrowest useful column (axial R vs 0805 rows)
    minw = [max([bbox_mm(fp)[0] for z in col for _, fp in zone_parts[z]] + [min_col]) + GAP for col in COLUMNS]
    for ic, (bx0, bx1, _) in cbox.items():
        ci = next(i for i, col in enumerate(COLUMNS) if EDGE_IC[ic] in col); minw[ci] = max(minw[ci], bx1 - bx0)
    height = {}                              # (column, width) -> height; it does not depend on the board's size
    def col_h(ci, w):
        if (ci, w) not in height: height[ci, w] = pack_column(ci, X0, X0 + w) - MAIN_TOP
        return height[ci, w]

    def arrange():
        """Place everything on a board of BW x BH. Returns (what does not fit, columns, wiring edge, line about the widths)."""
        # Column widths: shelf packing makes a column's height a STEP function of its width
        # (and not even a monotonic one), so instead of iterating towards a balance the
        # height of every column is tabulated over every width it could have (0.25 mm steps)
        # and the widths are read off: the smallest common height H at which the narrowest
        # fitting widths still add up to the board. A weighted column (ZONE_WEIGHT) is asked
        # to be that much SHORTER, i.e. it gets the extra width. Whatever width is left over
        # goes into the channels between the columns.
        total_w = BW - MARGIN - X0 - ZONE_GAP * (ncol - 1); avail = MAIN_BOT - MAIN_TOP
        if total_w < sum(minw): return [f"the widest parts of the columns need {sum(minw):.1f} mm of width, there are {total_w:.1f}"], None, None, None
        tab = [[(w, col_h(ci, w)) for w in (minw[ci] + 0.25 * k for k in range(int((total_w - sum(minw)) / 0.25) + 1))] for ci in range(ncol)]
        def need(ci, H):
            return next((w for w, hh in tab[ci] if hh * wt[ci] <= H + 1e-6 and hh <= avail + 1e-6), None)
        widths = None
        for H in sorted({round(hh * wt[ci], 3) for ci in range(ncol) for _, hh in tab[ci]}):
            ws = [need(ci, H) for ci in range(ncol)]
            if None not in ws and sum(ws) <= total_w + 1e-6:
                widths = ws
                break
        narrow = [need(ci, 1e9) for ci in range(ncol)]
        names = [" + ".join(ZONES[z][0] for z in col) for col in COLUMNS]
        if widths is None:
            return ([f"the column {n} is too high at any width" for n, w in zip(names, narrow) if w is None]
                    or [f"the columns need {sum(narrow):.1f} mm of width, there are {total_w:.1f}"]), None, None, None
        ZG = ZONE_GAP + max(0.0, total_w - sum(widths)) / max(ncol - 1, 1)

        # final placement, plus the wiring-edge connector row: every group wants to be centred
        # under its column (the transformer pads at the far right); a pass to the right and one
        # back to the left keep the groups apart and inside the corner holes
        x = X0; util = []; row = []               # row: [part, width, wanted left end]
        edge_lo, edge_hi = 9.0, BW - 9.0          # clear of the corner M3 holes (the THT board's 16 groups need all of it)
        for ci, col in enumerate(COLUMNS):
            x0, x1 = x, x + widths[ci]
            ybot = pack_column(ci, x0, x1)
            eps = [(c, fp, w) for z in col for (c, fp), w in zip(edge_parts[z], edge_w[z])]
            span = sum(w for _, _, w in eps) + GAP * max(len(eps) - 1, 0)
            ex = edge_hi - span if ci == ncol - 1 else (x0 + x1) / 2 - span / 2
            for c, fp, w in eps:
                row.append([fp, w, ex]); ex += w + GAP
            util.append((names[ci], x0, x1, ybot))
            x = x1 + ZG

        lo = edge_lo
        for r in row: r[2] = max(r[2], lo); lo = r[2] + r[1] + GAP
        hi = edge_hi
        for r in reversed(row): r[2] = min(r[2], hi - r[1]); hi = r[2] - GAP
        for fp, w, ex in row: put(fp, ex + w / 2, EDGE_Y, 0)

        # left-edge column (SMD board): pad groups stacked top -> bottom below the
        # corner hole's courtyard, centred in the margin, GAP clear of the first column
        ly = HOLE_INSET + 3.5 + GAP          # below the corner hole (3.45 mm courtyard radius)
        for c, fp in left_parts:
            w, h = put(fp, 0, 0, 90)
            put(fp, MARGIN - GAP - w / 2, ly + h / 2, 90); ly += h + GAP
        wrong = [f"the column {n} ends at {ybot:.1f} mm, the wiring edge begins at {MAIN_BOT:.1f}" for n, _, _, ybot in util if ybot > MAIN_BOT + 1e-6]
        used = sum(r[1] for r in row) + GAP * (len(row) - 1)
        if row[0][2] < edge_lo - 1e-6: wrong.append(f"the pads along the wiring edge need {used:.1f} mm, there are {edge_hi - edge_lo:.1f}")
        for ref, (c, fp) in fps.items():
            bx, by, bw, bh = _abs_box(fp)
            wrong += [f"{ref} lies on mounting hole H{k + 1}" for k, (hx, hy) in enumerate(hole_points())
                      if math.dist((hx, hy), (min(max(hx, bx), bx + bw), min(max(hy, by), by + bh))) < HOLE_R]
        return wrong, util, (used, edge_hi - edge_lo), f"the columns need {' + '.join(f'{n:.1f}' for n in narrow)} = {sum(narrow):.1f} mm of the {total_w:.1f} mm there are"

    wrong, util, edge, about = arrange()
    if wrong:                                # which board would do? One side as it is, the other longer by whole millimetres
        bw, bh = BW, BH; fits = []
        for dw, dh in ((1, 0), (0, 1)):
            for k in range(1, 81):
                set_size(bw + dw * k, bh + dh * k)
                if not arrange()[0]: fits.append(f"{BW:g} x {BH:g} mm"); break
        raise SystemExit(f"gen_pcb: the {PROFILE} parts do not fit on {bw:g} x {bh:g} mm, nothing written: " + "; ".join(wrong)
                         + (f".\nThe nearest sizes on which they do find a place (routing not tried): {' or '.join(fits)}" if fits else ""))
    place_labels(board, fps)
    edge_labels(board, fps, left_refs)
    ic = next(iter(cbox)); pin1 = pcbnew.ToMM(next(p for p in fps[ic][1].Pads() if p.GetNumber() == "1").GetPosition().x)
    board_marks(board, BW, BH, pin1 + TAB_TEXT[ic][0] - max(len(t or ref_) for (_, t), ref_ in zip(TAB_TEXT[ic][1], [ic] * 9)) * LBL_W - 1.5)

    outline(board, BW, BH)
    mounting_holes(board)
    keepouts(board, BW, BH)
    hole_lands(board); clip_lands(board)
    nkp = footprint_keepouts(board)
    if PROFILE == "smd":                      # the assembled board: JLCPCB fiducials
        fiducials(board, BW, BH)
    stubs = cluster_tracks(board, fps); nlink = fixed_ways(board, fps)
    gnd_pour(board, netmap, BW, BH)           # B.Cu: solid GND plane -- nothing is routed on it
    gnd_pour(board, netmap, BW, BH, layer=pcbnew.F_Cu)
    inner_plane(board, netmap, BW, BH)
    nst = stitching_vias(board, netmap, BW, BH)
    import stitch
    ct = stitch.split_ct(board, OUT)          # the charging pulses' own run to the reservoir, on a net of its own until routed
    nfo = stitch.fanout(board, OUT)           # every SMD ground pad: a locked via to the planes, before the router runs
    ntap = stitch.fanout_taps(board, OUT)     # ... and a via escape for the small parts that tap a high-current net
    names = place_names(board)
    pcbnew.SaveBoard(OUT, board)
    # fill with the project's rules, in a FRESH process: the saved file is reloaded there (so
    # every net has its class) and route_board.refill() initialises the rule engine before
    # the filler runs -- see refill_file() for why not in this one
    from route_board import refill_file
    refill_file(OUT)
    print(f"[{PROFILE}] placed {len(fps)} footprints, {len(netmap)} nets, {stubs} locked tracks / vias round the LM1875 {f'and {nlink} on the ways that are not left to the router ' if nlink else ''}"
          f"-> {os.path.relpath(OUT, REPO_KI)} ({BW:g} x {BH:g} mm)")
    print("  " + about)
    print(f"  {LAYERS} copper layers (F.Cu signal + pour / In1 GND / In2 signal / B.Cu GND); {nkp} footprint keepout areas; "
          f"{nst} perimeter fence vias; {nfo} SMD ground pads fanned out to the planes"
          + (f"; {ntap} high-current tap pads given a via escape" if ntap else "")
          + (f"; centre-tap return pre-routed: {ct[1]} mm x {ct[2]} mm on its own net ({ct[0]} pads) until stitch.join_ct()" if ct else ""))
    print(f"  wiring edge: {edge[0]:.1f} mm of pads on {edge[1]:.1f} mm")
    for zname, x0, x1, ybot in util:
        print(f"  column {zname:28s} x={x0:6.1f}..{x1:6.1f} ({x1-x0:5.1f} mm)  parts reach y={ybot:5.1f} "
              f"of {MAIN_BOT:.0f}")
    area = sum(raw_bbox_mm(fp)[0] * raw_bbox_mm(fp)[1] for _, fp in fps.values())
    print(f"  part outlines cover {area:.0f} mm^2 = {100 * area / (BW * BH):.0f} % of the board")
    print("  " + names)

# ---------------------------------------------------------------------------
def power_demo():
    """Routed demo of the +33V5 and +17V rails over a GND pour.
    Each rail's parts sit isolated in their own row so the chain routes without
    crossings -- a DRC-clean illustration of net-class track widths + ground."""
    global LAYERS
    saved, LAYERS = LAYERS, 2                 # the demo is a plain two-layer board: its bottom pour IS the ground connection
    pcbnew.KIID.SeedGenerator(2)
    g.COMPONENTS.clear(); g.build()
    by = {c["ref"]: c for c in g.COMPONENTS if c["fp"]}
    DW, DH = 160.0, 70.0
    rows = {
      ("+33V5", 2.5, 20.0): ["F1", "C_main", "R_bleed", "F2"],        # HighCurrent
      ("+17V",  1.5, 48.0): ["U1", "R_reg1", "C_reg_out1", "R_vbr1"],  # Power
    }
    board = pcbnew.NewBoard(OUT_DEMO)
    refs = [r for grp in rows.values() for r in grp]
    netmap = make_nets(board, [by[r] for r in refs])
    placed_fp = {}
    for (net, width, ry), grp in rows.items():
        for i, ref in enumerate(grp):
            fp = add_footprint(board, by[ref], 22 + i * 36.0, ry, netmap)
            placed_fp[ref] = fp

    # route each rail as a trunk in the clear space ABOVE its row, with a short
    # vertical stub from each rail pad up to the trunk (rail pads are the top/left
    # pin of each part, so the stubs never cross a foreign pad).
    routed = 0
    def track(net, width, s, e):
        nonlocal routed
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(s); t.SetEnd(e)
        t.SetWidth(mm(width)); t.SetLayer(pcbnew.F_Cu)
        t.SetNetCode(netmap[net].GetNetCode())
        board.Add(t); routed += 1

    def route_trunk(net, width, trunk_y_mm):
        """Connect every demo pad on `net` to a trunk in clear space (stub+trunk)."""
        trunk = mm(trunk_y_mm)
        pads = sorted((pad.GetCenter() for fp in placed_fp.values()
                       for pad in fp.Pads() if pad.GetNetname() == net),
                      key=lambda p: p.x)
        if len(pads) < 2:
            return
        for p in pads:
            track(net, width, p, pcbnew.VECTOR2I(p.x, trunk))
        track(net, width, pcbnew.VECTOR2I(pads[0].x, trunk),
                          pcbnew.VECTOR2I(pads[-1].x, trunk))

    route_trunk("VRAW",  2.5, 14.0)    # the two pins of the fuse clip on the bridge side
    route_trunk("+33V5", 2.5, 9.0)     # HighCurrent rail, trunk above its row
    route_trunk("PGND",  2.5, 31.0)    # the reservoir's return and its bleeder, trunk below the row
    route_trunk("+17V",  1.5, 37.0)    # Power rail, trunk above its row
    route_trunk("ADJ17", 0.5, 61.0)    # LM317 set node, trunk below the row
    outline(board, DW, DH)
    gnd_pour(board, netmap, DW, DH)
    LAYERS = saved
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(OUT_DEMO, board)
    print(f"[demo] routed {routed} track segments across 2 rails -> {os.path.relpath(OUT_DEMO, REPO_KI)}")

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Generate the placed board(s) from the schematic data")
    ap.add_argument("--profile", choices=tuple(PROFILES), default="tht",
                    help="; ".join(f"{k}: kicad/{os.path.join(p['SUBDIR'], p['OUT'])} ({p['BW']:g} x {p['BH']:g} mm)" for k, p in PROFILES.items()))
    ap.add_argument("--names", action="store_true", help="only find new places for the part names, on the board as it is")
    ap.add_argument("--check", action="store_true", help="only tell whether all footprint files are there (exit code 1 if not)")
    a = ap.parse_args()
    configure(a.profile)
    if a.check or a.names: g.build()
    if a.check:
        miss = missing_footprints()
        for m in miss: print(f"no file for the footprint {m}: {'kicad/footprints' if m.startswith('cambridge_reverb:') else SYS_FP + ' (package kicad-footprints; KICAD8_FOOTPRINT_DIR if it is elsewhere)'}")
        sys.exit(1 if miss else 0)
    if a.names:
        b = pcbnew.LoadBoard(OUT); print(place_names(b)); pcbnew.SaveBoard(OUT, b); sys.exit(0)
    if a.profile == "smd":
        g.write_smd_project_files()      # .kicad_pro + lib tables next to the board (DRC needs the net classes)
    main()
    if a.profile == "tht":
        power_demo()
