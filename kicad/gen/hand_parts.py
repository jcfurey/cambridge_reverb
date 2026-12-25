#!/usr/bin/env python3
"""The parts the owner buys and solders by hand: one table, with the dimensions of the
REAL parts, for both boards. (JLCPCB's half is in jlc_parts.py.)

Until this table existed nothing compared these parts with anything: the list named a
clip for car fuses as the fuse holder, a capacitor that does not exist and two that do
not go into their holes, and every check was green (errata #57). gen_bom.py takes its
rows from here; order_checks.py holds every row against the netlist (each part has a
row, no row without a part, value and voltage rating, part number decoded) and against
the board (pins on pads, hole over lead, room to the neighbours).

Where the numbers come from: `dk` (Digi-Key) and `lcsc` (LCSC, JLCPCB's sister shop) were
read on LOOKED_UP on the page of exactly this manufacturer number, `usd` is the price for
one piece there. An empty field means "not found or not read" -- never a guess: search by
the manufacturer number then. Dimensions are the LARGEST the maker's sheet allows, in mm;
lead sizes are nominal.

    python3 kicad/gen/hand_parts.py [smd|tht]     prints the table for one board
"""
LOOKED_UP = "2026-12-23/24"

# order of the groups in the shopping list
G_BOARD, G_CTRL, G_HARD = "board", "controls", "hardware"
G_MAINS = "mains side: see docs/03, choose variant A or B"
G_ORIG  = "only if the original part is missing or unfit"
G_OPT   = "optional"
GROUPS = [G_BOARD, G_CTRL, G_HARD, G_MAINS, G_ORIG, G_OPT]

def line(n, p):  return [(round(i * p, 2), 0.0) for i in range(n)]          # n leads in a row
def dip(n):      return [(0.0, 2.54 * i) for i in range(n // 2)] + [(7.62, 2.54 * i) for i in reversed(range(n // 2))]

def P(sel, what, mfr, mpn, value=None, dk="", lcsc="", usd=None, group=G_BOARD, body=None, height=None,
      pins=None, tol=0.4, lead=None, per=1, board=None, alt="", note="", extra=""):
    """sel     references ("C_filt1 C_filt2"), or a list of (symbol, value) of the netlist
    value   what the part IS (rating included); compared with the netlist and with `mpn`
    body    ("can", D) round | ("box", L, W) L along pin 1 -> pin 2 | ("post", D) axial part standing on
            pin 1 | ("lie", L, W) part lying between its leads | ("fab", g) the footprint's drawn outline plus g
    pins    lead positions seen from above, in pin order; tol = how far a lead may be bent
    lead    diameter, or (width, thickness)
    per     pieces per reference; board: "smd" / "tht" / None = both
    extra   name in the list of something the reference needs besides its main part (socket, fuse clips, adapter)"""
    return dict(sel=sel, what=what, mfr=mfr, mpn=mpn, value=value, dk=dk, lcsc=lcsc, usd=usd, group=group, body=body,
                height=height, pins=pins, tol=tol, lead=lead, per=per, board=board, alt=alt, note=note, extra=extra)

def can(D, H, p, d): return dict(body=("can", D), height=H, pins=line(2, p), lead=d)
def box(L, W, H, d): return dict(body=("box", L, W), height=H, pins=line(2, 5.0), lead=d)

PARTS = [
 # ---- semiconductors -------------------------------------------------------------------------
 P("IC1 IC2", "Dual JFET-input op-amp, DIP-8", "Texas Instruments", "TL072IP", "TL072", dk="296-14997-5-ND", usd=1.00,
   alt="TL072CP (296-1775-5-ND, none in stock on the day) or TL072ACP; OPA2134PA ($9.04) is quieter and does not reverse its phase",
   note="goes into its socket. NOT an NE5532 (its input current, through the 100k to 220k here, shifts the tank driver's output by 0.5 V, 2 V at worst, and adds hiss), NOT a TL082 (phase reversal)"),
 P("IC3", "Quad JFET-input op-amp, DIP-14", "Texas Instruments", "TL074ACN", "TL074", dk="296-12948-5-ND", usd=1.22,
   alt="TL074CN (marked obsolete at Digi-Key, still made by TI)", note="goes into its socket"),
 P("IC1 IC2", "Socket DIP-8, machined pins", "Mill-Max", "110-93-308-41-001000", dk="ED3308-ND", usd=2.07, extra="SOCKET_IC",
   body=("box", 10.4, 10.4), height=4.2, pins=dip(8), lead=0.51, note="notch towards pin 1"),
 P("IC3", "Socket DIP-14, machined pins", "Mill-Max", "110-93-314-41-001000", dk="ED3314-ND", usd=3.16, extra="SOCKET_IC14",
   body=("box", 18.0, 10.4), height=4.2, pins=dip(14), lead=0.51, note="notch towards pin 1"),
 P("IC_PA", "Power amplifier, TO-220-5 with formed leads", "Texas Instruments", "LM1875T/NOPB", "LM1875", dk="LM1875T/NOPB-ND", usd=4.91,
   body=("fab", 0.2), height=22.0, pins=[(0, 0), (1.7, -4.0), (3.4, 0), (5.1, -4.0), (6.8, 0)], lead=(0.89, 0.38),
   note="order exactly this ending: its leads stand in two rows 4.0 mm apart, like the holes (errata #44); /LF02 and /LF05 are formed differently. "
        "Buy one spare. Not in a socket. Tab = power ground: insulated from heatsink and chassis"),
 P("U1", "Adjustable regulator, TO-220", "STMicroelectronics", "LM317T", "LM317", dk="497-1575-5-ND", usd=1.19,
   body=("fab", 0.2), height=20.0, pins=line(3, 2.55), lead=(0.75, 0.59), alt="any LM317 in a plain TO-220 (adjust - output - input)",
   note="stands free on the board, needs no heatsink (0.4 W). Tab = +17 V: it must touch nothing."),
 P("BR1", "Bridge rectifier 4 A 1000 V, KBP", "SMC Diode Solutions", "KBP410G", "KBP410G", dk="1655-KBP410G-ND", usd=0.85,
   body=("box", 14.75, 3.65), height=12.8, pins=line(4, 3.81), lead=(0.81, 0.45), alt="Diodes Inc. KBP410G (31-KBP410G-ND, last time buy)",
   note="lead pitch 3.81 mm. A KBU or KBL bridge does not fit"),
 P("VTL1", "Optocoupler LED + photocell", "Xvive", "VTL5C1", "VTL5C1", usd=9.75, body=("lie", 15.0, 10.2), height=8.2,
   pins=[(0, 0), (0, 2.6), (17.78, -0.33), (17.78, 2.87)], tol=1.0, lead=0.45,
   note="No large distributor has it: order it first, buy two. In stock on 2026-12-23: amplifiedparts.com (R-VTL5C1, $9.75), retroamplis.com (9.90 EUR). "
        "The lead marked + goes to the + on the board (pad 2, anode); K is the cathode. Do NOT go by the bevelled corner of the case: some parts have it at +, others at -. "
        "No mark, or only a coloured dot: find the anode with a diode tester before soldering (errata #56). "
        "Hold each lead with pliers beside the body while you bend it. An NSL-32SR3 is no drop-in"),
 P("LED_lim LED_rate", "LED 3 mm, plain red", "Lite-On", "LTL-4221N", "3mm red", dk="160-1139-ND", lcsc="C125081", usd=0.19,
   body=("can", 3.8), height=6.0, pins=line(2, 2.54), lead=(0.45, 0.40),
   note="the shorter lead = cathode = the pad marked K; it may be only 1 mm shorter, and the case of this type is round, without a flat side: check with a diode tester. Must be an ordinary RED one: its 1.6 to 1.9 V set the size of the tremolo oscillation. No blue, white or high-brightness green"),
 P("D1 D2 D_det D_ref", "Diode 1 A 1000 V, DO-41", "Vishay", "1N4007-E3/54", "1N4007", dk="1N4007-E3/54GICT-ND", usd=0.56, board="tht",
   body=("lie", 5.2, 2.7), height=3.0, lead=0.8),
 P("D_mrb", "Diode 75 V 0.15 A, DO-35", "onsemi", "1N4148", "1N4148", dk="1N4148FS-ND", usd=0.10, board="tht",
   body=("lie", 4.6, 1.95), height=2.5, lead=0.53, alt="a 1N4148 of any maker", note="band (cathode) at pad 1, towards R_mrb_pu"),
 P("Q_mute Q_mrb", "N-channel JFET for switching, TO-92", "onsemi", "J113", "J113", dk="J113FS-ND", usd=0.53, board="tht",
   body=("fab", 0.2), height=16.0, pins=line(3, 2.54), tol=1.4, lead=(0.47, 0.42),
   note="drain - source - gate, as the holes; drain and source may be exchanged, the gate not. Spread the leads to 2.54 mm. Only this type: mute and MRB are calculated for its cut-off voltage of 0.5 to 3 V and its 100 ohm (errata #66, #67)"),
 P("Q1 Q2 Q_rec", "N-channel JFET, SOT-23", "onsemi", "MMBF5457", "MMBF5457", dk="MMBF5457CT-ND", usd=0.64, board="tht",
   alt="J113 (onsemi J113FS-ND, $0.53, TO-92, drain - source - gate): goes straight into the holes without an adapter; works with R_s 2.2k, about 24 dB instead of 21. NOT a J112, NOT an LSK170 (other pin order)",
   note="made in SOT-23 only: solder it to an adapter first. Factory lead time 55 weeks: buy two spares"),
 P("Q1 Q2 Q_rec", "Adapter board SOT-23 to TO-92, pins in the order 1-2-3", "", "SOT-23 to TO-92 adapter", group=G_HARD, board="tht", extra="ADAPTER_Q",
   pins=line(3, 2.54), lead=(0.64, 0.64),
   note="sold by dealers for guitar electronics (amplifiedparts.com: pack of five, header pins separate). Check that it leads SOT-23 pins 1-2-3 = drain - source - gate straight through"),
 P("Q_trem Q_unmute", "NPN transistor, TO-92", "onsemi", "2N3904BU", "2N3904", dk="2N3904FS-ND", usd=0.29, board="tht",
   body=("fab", 0.2), height=16.0, pins=line(3, 2.54), tol=1.4, lead=(0.47, 0.42), note="emitter - base - collector; spread the leads to 2.54 mm"),

 # ---- electrolytic capacitors: diameter + 0.5 mm, length + 1.5 to 2 mm are the makers' upper limits ----
 P("C_main", "Electrolytic capacitor", "Rubycon", "50PK4700MEFC18X40", "4700uF/50V", dk="1189-1397-ND", lcsc="C1579369", usd=4.00,
   **can(18.5, 42.0, 7.5, 0.8), alt="Rubycon 50PX4700MEFC18X40 (LCSC C5115284): same size, 105 C instead of 85 C",
   note="the tallest part: 42 mm above the board. Ripple rating 2.8 A at 120 Hz, needed into 4 ohm 1.6 A at full power and 2.0 A clipped (into 8 ohm 1.1 and 1.4 A)"),
 P("C_filt1 C_filt2", "Electrolytic capacitor", "Nichicon", "UVY1H102MHD", "1000uF/50V", dk="UVY1H102MHD-ND", lcsc="C250891", usd=1.28,
   **can(13.0, 27.0, 5.0, 0.6), alt="Panasonic EEU-HD1H102 (P15163-ND)",
   note="12.5 mm can with 5.0 mm lead pitch. Many 1000 uF / 50 V types are 16 mm with 7.5 mm pitch (EEU-FC1H102, UPS1H102MHD): they do not fit"),
 P("C_out", "Electrolytic capacitor", "Rubycon", "35YXJ2200M16X25", "2200uF/35V", dk="1189-1296-ND", lcsc="C95096", usd=1.87,
   **can(16.5, 27.0, 7.5, 0.8), alt="Panasonic EEU-FR1V222 (P14451-ND; NOT the L version, 12.5 mm)",
   note="carries the loudspeaker current: into 4 ohm 1.8 A at full power, 2.2 A overdriven (into 8 ohm 1.1 and 1.5 A); 2.3 A allowed at 120 Hz, more at higher frequencies"),
 P("C_pre", "Electrolytic capacitor", "Rubycon", "25YXJ220M6.3X11", "220uF/25V", dk="1189-2913-ND", lcsc="C88729", usd=0.36, **can(6.8, 12.5, 2.5, 0.5)),
 P([("CP", "100uF/25V")], "Electrolytic capacitor", "Rubycon", "35YXJ100M6.3X11", "100uF/35V", dk="1189-2260-ND", usd=0.32, **can(6.8, 12.5, 2.5, 0.5)),
 P([("CP", "47uF/25V"), ("CP", "47uF/50V")], "Electrolytic capacitor", "Cornell Dubilier", "476CKR050M", "47uF/50V", dk="1572-1478-ND", usd=0.48,
   **can(6.8, 12.5, 2.5, 0.5), alt="Rubycon 50YXJ47M6.3X11 (LCSC C88791; Digi-Key 1189-2325-ND from January 2027)", note="one type for every 47 uF position; C_byp2 needs the 50 V"),
 P([("CP", "22uF/50V")], "Electrolytic capacitor", "Cornell Dubilier", "226CKR050M", "22uF/50V", dk="1572-1384-ND", usd=0.23, **can(5.5, 13.0, 2.0, 0.5),
   alt="Rubycon 50YXJ22M5X11 (50YXJ22M5X11-ND, LCSC C432364)", note="aluminium, no tantalum bead (errata #51), and no larger value: the LM317 would then need a protection diode"),
 P([("CP", "10uF/50V")], "Electrolytic capacitor", "Rubycon", "50YXJ10M5X11", "10uF/50V", dk="1189-2322-ND", lcsc="C432355", usd=0.34, **can(5.5, 13.0, 2.0, 0.5),
   note="aluminium, no tantalum bead (errata #51)"),
 P([("CP", "2.2uF/50V")], "Electrolytic capacitor", "Cornell Dubilier", "225CKR050M", "2.2uF/50V", dk="225CKR050M-ND", usd=0.35, **can(5.5, 13.0, 2.0, 0.5)),
 P([("CP", "1uF/50V")], "Electrolytic capacitor", "Cornell Dubilier", "105CKR050M", "1uF/50V", dk="1572-1269-ND", usd=0.25, **can(5.5, 13.0, 2.0, 0.5)),

 # ---- film and ceramic capacitors, 5 mm pitch -------------------------------------------------
 P("C_zobel", "Film capacitor (polyester)", "TDK", "B32529C1104K000", "100nF/100V", dk="495-2481-ND", usd=0.31, **box(7.3, 2.5, 6.5, 0.5),
   alt="just as good, take it if the first is out of stock: WIMA MKS2D031001A00KA00 (1928-MKS2D031001A00KA00CT-ND)", note="C_zobel: film, not ceramic, and no wider than 2.5 mm: R_zobel stands beside it"),
 P("C_treble", "Ceramic capacitor C0G", "TDK", "FG28C0G1H471JNT06", "470pF/50V", dk="445-173500-1-ND", usd=0.25, **box(4.0, 2.5, 5.5, 0.5),
   alt="silver mica or any C0G, 5 mm pitch", note="the bright cap, to taste: 100 pF to 1 nF, or leave it out"),
 P([("C", "100nF/100V"), ("C", "100nF")], "Film capacitor (polyester)", "TDK", "B32529C1104K000", "100nF/100V", dk="495-2481-ND", usd=0.31, board="tht",
   **box(7.3, 2.5, 6.5, 0.5), alt="just as good, take it if the first is out of stock: WIMA MKS2D031001A00KA00 (1928-MKS2D031001A00KA00CT-ND); a 100 V X7R disc with 5 mm pitch at the supply and bypass positions"),
 P([("C", "1uF")], "Film capacitor (polyester)", "TDK", "B32529C0105K000", "1uF/63V", dk="495-2470-ND", usd=0.76, board="tht", **box(7.3, 4.5, 9.5, 0.5),
   alt="KEMET R82DC4100AA60J (399-5860-ND)"),
 P([("C", "2.2uF")], "Ceramic capacitor X7R", "TDK", "FG24X7R1H225KRT06", "2.2uF/50V", dk="445-173378-1-ND", lcsc="C1623182", usd=0.58, board="tht",
   **box(4.5, 3.0, 5.5, 0.5), note="at most 4 mm thick. Not an electrolytic (errata #38)"),
 P([("C", "22nF")], "Film capacitor (polyester)", "TDK", "B32529C1223J000", "22nF/100V", dk="495-1140-ND", usd=0.28, board="tht", **box(7.3, 2.5, 6.5, 0.5),
   alt="KEMET R82EC2220AA50J (399-9695-ND)"),
 P([("C", "68nF")], "Film capacitor (polyester)", "TDK", "B32529C1683J000", "68nF/100V", dk="495-1146-ND", usd=0.33, board="tht", **box(7.3, 2.5, 6.5, 0.5)),
 P([("C", "2.2nF")], "Ceramic capacitor C0G", "TDK", "FG28C0G1H222JNT06", "2.2nF/50V", dk="445-173487-1-ND", usd=0.30, board="tht", **box(4.0, 2.5, 5.5, 0.5)),
 P([("C", "100pF")], "Ceramic capacitor C0G", "TDK", "FG28C0G1H101JNT06", "100pF/50V", dk="445-173472-1-ND", usd=0.23, board="tht", **box(4.0, 2.5, 5.5, 0.5)),
 P([("C", "33pF")], "Ceramic capacitor C0G", "TDK", "FG28C0G1H330JNT06", "33pF/50V", dk="445-173492-1-ND", usd=0.23, board="tht", **box(4.0, 2.5, 5.5, 0.5),
   note="any 33 pF C0G with 5 mm pitch does"),

 # ---- resistors ------------------------------------------------------------------------------
 P("R_27V", "Resistor, flameproof wirewound, fusing", "Yageo", "FKN100JR-73-100R", "100R/1W", dk="13-FKN100JR-73-100RCT-ND", usd=0.31, body=("lie", 12.5, 5.1), height=15.0, lead=0.8,
   note="mount it 5 to 10 mm above the board: with a short behind it, it gets very hot for the seconds F2 needs to open"),
 P("R_bleed", "Resistor, metal oxide, flameproof", "Yageo", "RSF100JB-73-10K", "10k/1W", dk="13-RSF100JB-73-10K-ND", lcsc="C1365087", usd=0.20, body=("lie", 12.5, 5.0), height=6.0, lead=0.8,
   alt="Vishay PR01000101002JR500 (56-PR01000101002JR500CT-ND)"),
 # R_zobel is the fuse for a shorted C_zobel. Curves in Vishay's sheets for 10 ohm: the NFR25H is open after 10 s at 12 W, after 5 s at
 # 17 W; for the PR01 (1 W, same body) they begin at 20 W, with up to 40 s: below that it may glow on.
 P("R_zobel", "Resistor, metal film, flameproof and FUSIBLE, 0.5 W", "Vishay", "NFR25H0001009JA500", "10R/0.5W", dk="BC4675CT-ND", usd=0.32,
   body=("post", 2.5), height=10.0, lead=0.58, alt="the same resistor in another packing: NFR25H0001009JA100 (BC4674CT-ND), NFR25H0001009JR500",
   note="fusible on purpose: if C_zobel shorts, 12 to 19 W go into this resistor and no fuse opens; this type burns open without a flame within ten seconds. "
        "No ordinary resistor, and no flameproof 1 W type like the PR01, which is not sure to open below 20 W (errata #51)"),
]
# quarter-watt metal film 1 %, Yageo MFR-25: standing on the board. value: (Digi-Key number, price)
R_QUARTER = {"10R": ("10.0XBK-ND", .10), "100R": ("100XBK-ND", .10), "240R": ("13-MFR-25FBF52-240R-ND", .10), "470R": ("MFR-25FBF52-470R-ND", .10),
             "1k": ("1.00KXBK-ND", .10), "2.2k": ("MFR-25FBF52-2K2-ND", .10), "3k": ("13-MFR-25FBF52-3K-ND", .10), "3.9k": ("MFR-25FBF52-3K9-ND", .10),
             "4.7k": ("MFR-25FBF52-4K7-ND", .10), "10k": ("10.0KXBK-ND", .10), "15k": ("15.0KXBK-ND", .10),
             "30k": ("MFR-25FBF52-30K-ND", .10), "68k": ("MFR-25FBF52-68K-ND", .10), "100k": ("100KXBK-ND", .10), "180k": ("MFR-25FBF52-180K-ND", .10),
             "220k": ("MFR-25FBF52-220K-ND", .10), "1M": ("1.00MXBK-ND", .10), "2.2M": ("MFR-25FBF52-2M2-ND", .11)}
def yageo(v):                       # 4.7k -> 4K7, 100R -> 100R, 10k -> 10K: the way Yageo writes it in the part number
    m = {"R": "R", "k": "K", "M": "M"}[v[-1]]
    return v[:-1].replace(".", m) if "." in v else v[:-1] + m
for _v, (_dk, _usd) in R_QUARTER.items():
    _k = dict(value=_v, dk=_dk, usd=_usd, body=("post", 2.6), height=10.0, lead=0.55)
    _a = ("Resistor 1/4 W 1 %, metal film", "Yageo", "MFR-25FBF52-" + yageo(_v))
    if _v == "2.2k": PARTS.append(P("R_s1 R_s2 R_rec2", *_a, **_k))        # by hand on both boards, may need another value (errata #52)
    else: PARTS.append(P([("R", _v)], *_a, board="tht", **_k))

PARTS += [
 # ---- fuses ----------------------------------------------------------------------------------
 P("F1", "Fuse clip for 5 x 20 mm fuses, solder pins", "Keystone", "3517", dk="36-3517-ND", usd=0.34, per=2, extra="CLIP_F1",
   body=("box", 23.7, 7.2), height=9.0, pins=[(0, 0), (6.76, 0), (16.35, 0), (23.11, 0)], lead=(1.52, 0.51),      # its catalogue (datasheets/3517_Keystone_*): 0.910 inch over all for 5 x 20 mm
   alt="Eaton BK/1A5601-01 (283-BK/1A5601-01-ND, $0.99): the same clip. Its data sheet gives another hole distance, which is wrong (errata #65)",
   note="two clips make one holder. One end of each clip has a narrow strip that stops the fuse: this end points outwards. Solder the two with a fuse inserted, so that they line up"),
 P("F1", "Fuse 5 x 20 mm, 1.6 A slow, 250 V", "Littelfuse", "021801.6MXP", "T1.6A", dk="F1749-ND", usd=1.56,
   note="buy a few. Slow (T) is needed for the charging pulses; a 1 A fuse would run above its rating (errata #33)"),
 P("F2", "Resettable fuse 0.10 A / 0.20 A, 60 V", "Bourns", "MF-R010", "MF-R010", dk="MF-R010-ND", lcsc="C89660", usd=0.40,
   body=("box", 7.4, 3.1), height=13.5, pins=line(2, 5.1), tol=0.7, lead=0.51,
   note="protects R_27V: a short behind it draws 0.3 A, which F1 never sees (errata #51)"),

 # ---- controls and wiring that are new in any case --------------------------------------------
 # The one dual 250k pot Digi-Key's table calls "linear", Bourns PDB182-GTRB2-254MN, is a blend pot: M and N taper in the
 # maker's sheet, one half moves while the other stands still. With the halves the wrong way round the oscillator stops
 # over most of the travel. (Tayda's page refuses automatic reading: number and price are from a search engine's copy.)
 P("POT_SPD_A POT_SPD_B", "Potentiometer 250k linear, two gangs on one shaft", "Taiwan Alpha", "RV16A01F-41-15R-B250K", "250k lin dual", usd=0.80, group=G_CTRL, per=0.5,
   alt="RV16A01F-10-15R1-B250K (solder lugs, 1/4 inch shaft; sold as apo16s-B250k by tubetown.net)",
   note="ONE part for both references. taydaelectronics.com A-2362. It has pins for a board: solder the wires to them. 6 mm round shaft, 7 mm hole: compare with the panel and the original knob. "
        "NOT a blend or balance pot (Bourns PDB182-GTRB..., called linear by some dealers): its halves move one after the other. A dual 100k reverse log also works, slowest 1.3 Hz instead of 0.6, "
        "and is easier to set (Bourns PDB182-K420K-104C, 118-PDB182-K420K-104C-ND, $3.04)"),
 # The original's pots have 10k (VOLUME, BASS, TREBLE), 3k (REVERB), 50k (SPEED) and 1M (DEPTH): made for another circuit (errata #68).
 P("POT_VOL", "Potentiometer 250k audio taper", "TT Electronics/BI", "P160KNP-0EC15A250K", "250k log", dk="987-1720-ND", usd=2.42, group=G_CTRL,
   alt="RV16AF-10-15R1-A250K (Taiwan Alpha, taydaelectronics.com, 1/4 inch shaft)",
   note="the original's 10k may stay if it turns without a jump: only the bright capacitor C_treble does nothing then. "
        "The new pots of this make have solder lugs, a 6 mm shaft with a slot, 15 mm long with its M7 thread, a 7.5 mm hole and, 7.8 mm beside it, a 3 mm hole for the locating tab (or cut the tab off: it stands 2 mm forward). "
        "Compare that with the panel and the old knobs before you order: for knobs with a 1/4 inch hole take the types under 'alternatives'"),
 P("POT_BASS POT_TREB", "Potentiometer 250k linear", "TT Electronics/BI", "P160KNP-0EC15B250K", "250k lin", dk="987-1725-ND", usd=3.86, group=G_CTRL,
   alt="RV16AF-10-15R1-B250K (Taiwan Alpha, taydaelectronics.com, 1/4 inch shaft)", note="one each. The original's 10k would leave a third of the BASS control and next to nothing of TREBLE. Size: see POT_VOL"),
 P("POT_REV", "Potentiometer 100k audio taper", "TT Electronics/BI", "P160KNP-0EC15A100K", "100k log", dk="987-1717-ND", usd=2.80, group=G_CTRL,
   alt="RV16AF-10-15R1-A100K (Taiwan Alpha, taydaelectronics.com A-2401, 1/4 inch shaft)", note="25k to 250k would do as well; the original's 3k costs 10 dB of reverb. Size: see POT_VOL"),
 P("POT_DPT", "Potentiometer 100k linear", "TT Electronics/BI", "P160KNP-0EC15B100K", "100k lin", dk="987-1723-ND", usd=2.85, group=G_CTRL,
   alt="RV16AF-10-15R1-B100K (Taiwan Alpha, taydaelectronics.com A-2979, 1/4 inch shaft)", note="with the original's 1M the tremolo comes only in the last twentieth of the travel. Size: see POT_VOL"),
 P("SW_MID", "Toggle switch on-on, solder lugs", "E-Switch", "100SP1T1B1M1QEH", "MID CUT", dk="EG2350-ND", usd=3.08, group=G_CTRL,
   alt="100SP1T1B1M1REH (EG2351-ND, $4.55): the same with gold contacts, made for small signals",
   note="use the MIDDLE lug and one outer lug (A and B may be exchanged): the two outer lugs are never connected with each other. Needs a 6.4 mm hole; read docs/03 before the line-reverse switch hole is reused (errata #53)"),
]

# ---- parts that are in the netlist but on no order: (refs, board, where it comes from, what to do) ----
NOT_BOUGHT = [
 ("R_spk_rtn", None, "wire", "solder a link of copper wire, 1 mm thick, with an insulating sleeve over it: it carries the whole loudspeaker current and crosses other copper (errata #65)"),
 ("R_gnd", "tht", "wire", "solder a link of bare wire, a cut-off resistor lead will do. Without it the ground planes float and no rail comes up (errata #32)"),
 ("J_CHS", "smd", "wire", "two solder pads for one wire to the chassis"),
 ("JP_BR", None, "not fitted", ""), ("C_s1 C_s2 C_mrb_450", None, "not fitted", ""),
 ("J_IN1 J_IN2 FS1 LS1", None, "reuse", "original part, wired to the pads"),
 ("J_IN3", None, "reuse", "leave its pads empty (docs/03, Input jacks)"),
 ("T1 REV1 L1", None, "reuse", "original part if it passes its test, else see the shopping list"),
]

# ---- items that are not in the netlist, or only wanted under a condition ----
# (name, group, qty, board, what, manufacturer, mpn, dk, lcsc, usd, note); *_NEW replaces the original part of that name
MECH = [
 ("HS_LM1875", G_HARD, 1, None, "Heatsink for the LM1875: flat back, fins on one side only, 2.5 K/W or better (4 K/W with a loudspeaker of 8 ohm)", "HeatsinkUSA", "7.280 in profile, 3 in long (C003)", "", "", 15.72,
  "larger than it must be, so that the chip stays cooler: about 1.7 K/W with its fins painted matt black, 2.0 bare. 185 x 76 mm, 33 mm deep, 0.5 kg, bare aluminium, cut to length: heatsinkusa.com. It stands outside the board edge, fins upright, its flat back against the tab. "
  "Needs 34 mm of depth beyond that edge, and 86 mm of height with 10 mm of air below the fins. One 3.2 mm hole, midway between two fins: put the IC loosely into its holes, hold the heatsink against the tab, mark through the hole of the tab, drill, deburr. The order: fasten the heatsink to the chassis (HS_FIX), screw the IC to it with the screw's head on the heatsink side, solder last. "
  "Less room: order a shorter piece, or take the Wakefield-Vette 641K (345-1053-ND, $13.88), 105 x 76 x 25 mm, the smallest for 4 ohm. NOT an H-shaped heatsink with fins on both sides (Boyd 530002 and the like): half of it would stand in the board. Sizes and other types: docs/05"),
 ("HS_FIX", G_HARD, 1, None, "Two steel angle brackets with two holes in each leg, screws M4 x 10 mm and nuts, to fasten that heatsink to the chassis", "", "", "", "", None,
  "one at each end, through the outermost fin close to the base. The five thin leads of the LM1875 must not carry the heatsink: board and loudspeaker stand in the same box, and shaking breaks leads or solder joints"),
 ("SCR_LM1875", G_HARD, 1, None, "Screw 4-40 x 5/8 or 3/4 in (16 or 19 mm), pan head, steel, not nylon", "", "", "", "", None,
  "for the LM1875, in place of the one in the insulating kit: that is too short for the 7.6 mm base of this heatsink. From a hardware store"),
 ("KIT_LM1875", G_HARD, 1, None, "Insulating kit TO-220 with mica: shoulder washer, screw 4-40 x 12.7 mm, nut, two washers", "Boyd", "4880MG", "4880MG-ND", "", 6.86,
  "for the LM1875's tab (power ground). The mica needs thermal grease on both sides (GREASE). The same kit with a silicone pad, 4880SG (4880SG-ND, $2.39), needs none: "
  "enough for a loudspeaker of 8 ohm, not for the original's 4 ohm in warm air (docs/05)"),
 ("GREASE", G_HARD, 1, None, "Thermal grease for power transistors, a small tube", "", "", "", "", None,
  "a thin film on both sides of the mica. The plain white kind: none with metal in it, for the mica has to insulate"),
 ("STANDOFF", G_HARD, 4, None, "Standoff M3 x 10 mm, nylon, inside thread both ends", "Wurth Elektronik", "970100365", "732-12994-ND", "", 0.86, "for the four 3.2 mm holes of the board"),
 ("SCREW_M3", G_HARD, 8, None, "Screw M3 x 6 mm, nylon", "Wurth Elektronik", "97790603211", "732-13709-ND", "", 0.30, "two per standoff"),
 ("WIRE", G_HARD, 1, None, "Wire: 0.25 mm2 (24 AWG) for the controls, 0.75 mm2 (18 AWG) for transformer and loudspeaker, thin shielded cable for the input jacks, 1 mm copper and an insulating sleeve for R_spk_rtn", "", "", "", "", None,
  "the holes of the wiring pads are 1.2 and 1.5 mm. Where each wire goes: docs/03"),
 ("F_MAINS", G_MAINS, 1, None, "A and B: mains fuse 5 x 20 mm, 0.8 A slow, 250 V", "Littelfuse", "0218.800MXP", "F1744-ND", "", 1.65, "for 120 V mains; 0.4 A slow for 230 V"),
 ("MAINS_A", G_MAINS, 1, None, "Variant A: appliance inlet with fuse drawer", "Schurter", "6200.22", "486-1086-ND", "", 4.51, "panel cut-out 27.5 x 31.5 mm; takes a standard cord with protective earth"),
 ("MAINS_B", G_MAINS, 1, None, "Variant B: the original cord entry, and this panel fuse holder", "Schurter", "0031.1706", "486-1061-ND", "", 6.52, "5 x 20 mm, touch-proof, 12.7 mm thread. Needs a three-core cord with protective earth: an old two-core cord has to go (docs/03)"),
 ("MAINS_SMALL", G_MAINS, 1, None, "A and B: small parts for the mains side and the chassis bond", "", "", "", "", None,
  "mains cord (A: standard cord with IEC plug; B: three-core cord and a strain relief); half a metre of three-core cord or single wires, 0.75 mm2 (18 AWG), marked 300 V or more, for the wiring inside; ring terminals, toothed washers and an M4 screw with three nuts for the one earth stud (the transformer's screen and the wire from J_CHS go on it as well); "
  "insulated push-on receptacles: 4.8 x 0.8 mm for the inlet (A), 4.8 x 0.5 mm for the fuse holder (B); two M3 countersunk screws with nuts (A); heat-shrink sleeve. What goes where: docs/03"),
 ("T1_NEW", G_ORIG, 1, None, "Mains transformer 2 x 24 V, 50 VA", "AnTek", "AS-0524", "", "", 20.00, "the original may stay if it has a centre tap and gives about 24 V AC per half, not more than 26 V without load at 120 V mains; $20 at antekinc.com. For hours of overdriven playing into the 4 ohm loudspeaker take the larger AS-1224, 100 VA, $30 (docs/09)"),
 ("REV1_NEW", G_ORIG, 1, None, "Reverb tank, input coil about 200 ohm DC (type F)", "Accutronics / Belton", "4FB2A1C", "", "", None,
  "in stock on 2026-12-23: tubeampdoctor.com (RA-4FB2A1C, 33 EUR). In the USA amplifiedparts.com has 4FB3A1A and 4FB3A1B: the same coils, a longer decay, another mounting position. First measure the original's input coil: about 200 ohm is right; anything from under 1 ohm to about 60 ohm is another type and gives next to no reverb"),
 ("L1_NEW", G_ORIG, 2, None, "Inductor 0.5 H (red Fasel)", "Dunlop", "FL-02R", "", "", 19.88,
  "two in series replace the 1 H of the original (together 1.13 H and 35 ohm: the MRB peaks at 580 Hz instead of 620, as high as before). Mount them beside the board and run two wires to L1; the board has no holes for them"),
 ("R_s_3K3", G_OPT, 3, None, "Resistor 3.3k, 1/4 W 1 %, metal film", "Yageo", "MFR-25FBF52-3K3", "MFR-25FBF52-3K3-ND", "", 0.10,
  "for R_s1, R_s2 or R_rec2 if its drain reads below 8.5 V (test points Q1D, Q2D, QRD): a strong JFET. The first thing to try (errata #52)"),
 ("R_s_4K7", G_OPT, 3, None, "Resistor 4.7k, 1/4 W 1 %, metal film", "Yageo", "MFR-25FBF52-4K7", "MFR-25FBF52-4K7-ND", "", 0.10, "the same, if 3.3k is not enough"),
 ("R_e_TRIM", G_OPT, 1, "tht", "Resistors 330R and 220R, 1/4 W: more tremolo depth", "Yageo", "MFR-25FBF52-330R, -220R", "", "", None,
  "fit one instead of the 470R at R_e if the tremolo is too shallow: about 16 dB at full depth are normal, 11 to 21 dB from one VTL5C1 to the next"),
 ("R_e_TRIM", G_OPT, 1, "smd", "Resistors 1.1k and 430R, 1/4 W: more tremolo depth", "Yageo", "MFR-25FBF52-1K1, -430R", "", "", None,
  "solder one across the 470R chip R_e (together 330R or 225R) if the tremolo is too shallow: about 16 dB at full depth are normal, 11 to 21 dB from one VTL5C1 to the next"),
 ("LOAD_8R", G_OPT, 1, None, "Load resistor 8 ohm, 50 W, in place of the loudspeaker for the first power-up", "Ohmite", "HS50 8R F", "HS508RF-ND", "", 8.00,
  "a fault can put 12 V DC on the output (18 W): better into this than into the old loudspeaker. Screw it to a piece of metal"),
 ("IC_PA_SPARE", G_OPT, 1, None, "Spare LM1875", "Texas Instruments", "LM1875T/NOPB", "LM1875T/NOPB-ND", "", 4.91, "one maker; an LM1875T of another make (LCSC C383068) is untried here"),
]

def sheets(profile):
    """The table for one board: rows with sel resolved later, filtered by board."""
    return [p for p in PARTS if p["board"] in (None, profile)]

def not_bought(profile):
    return {r: (src, txt) for refs, b, src, txt in NOT_BOUGHT if b in (None, profile) for r in refs.split()}

def mech(profile):
    return [m for m in MECH if m[3] in (None, profile)]

def assign(profile, comps):
    """comps = {ref: (symbol, value)} of the parts JLCPCB does NOT place. A row that names the reference
    wins over one that names the value. Returns ({ref: [rows, main part first]}, refs without a row,
    rows that serve nothing)."""
    rows, used, got = sheets(profile), set(), {}
    for ref, (sym, val) in comps.items():
        own = [i for i, p in enumerate(rows) if isinstance(p["sel"], str) and ref in p["sel"].split()]
        if not any(not rows[i]["extra"] for i in own):
            own += [i for i, p in enumerate(rows) if isinstance(p["sel"], list) and (sym, val) in p["sel"]][:1]
        used.update(own)
        got[ref] = sorted((rows[i] for i in own), key=lambda p: bool(p["extra"]))
    nb = not_bought(profile)
    missing = [r for r in comps if r not in nb and not any(not p["extra"] for p in got[r])]
    idle = [p for i, p in enumerate(rows) if i not in used]
    idle += [dict(mpn="NOT_BOUGHT " + r, sel=r) for r in nb if r not in comps]
    return {r: g for r, g in got.items() if g}, missing, idle

def size(p):
    """Largest size of the real part, as text."""
    b, h = p["body"], p["height"]
    if not b: return ""
    if b[0] == "can":  return f"D {b[1]:g} x {h:g} mm"
    if b[0] == "post": return f"body D {b[1]:g} mm, standing"
    if b[0] == "lie":  return f"body {b[1]:g} x {b[2]:g} mm, lying"
    if b[0] == "box":  return f"{b[1]:g} x {b[2]:g} x {h:g} mm"
    return f"{h:g} mm tall"

if __name__ == "__main__":
    import sys
    for q in sheets(sys.argv[1] if len(sys.argv) > 1 else "smd"):
        print(f"{q['sel'] if isinstance(q['sel'], str) else ' '.join(v for _, v in q['sel']):28s} {q['mfr'][:18]:18s} {q['mpn']:24s} {q['dk']:30s} {q['lcsc']:9s} {size(q)}")
