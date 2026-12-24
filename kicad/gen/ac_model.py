"""The amplifier as a small-signal circuit, built from the board file: every part's own value on
its own nets, as the finished board has them. The copper audits need three things from the
circuit -- the impedance of a node (what a stray capacitance works against), the gain from a node
to another one (whether two traces side by side close a loop) and how much of a voltage between
two ground pads reaches the loudspeaker. Typed tables of these went stale each time a resistor
changed: a 220 k that doubled a node's impedance was found by hand, not by the gate (errata #46).

    amp = Amp(board)                                  # parts(board) -> elements
    s = amp.at(1000.0, POT_VOL=0.5, fx=False)         # everything linear, at one frequency
    s.z("DRVP")               impedance of a node to ground, ohm (complex)
    s.gain("SPK_P", "RF1")    volts at SPK_P per volt forced on RF1
    s.port("DRVP", "PA_OUT")  impedance between two nodes: 2 pi f C |port| is the gain round the loop that a
                              capacitance C between them closes (its return ratio; 1 / (1 + that) is what it does to a level)
    s.ground()                {"REF.pad": volts at the loudspeaker per volt on that ground pad}; adds up to 0

Every ground pad is a node of its own with a known voltage: that is what ground_audit.py puts in.
Known and typed here, because no netlist says it: the active parts (data sheets), what is plugged
in from outside (guitar, tank, loudspeaker, transformer), the reused reverb pot. Not in the model:
clipping, the tremolo's modulation, the springs between the tank's two coils.
"""
import math, os, re
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
GROUNDS = ("GND", "PGND", "SPK_N", "TANK_G")

# ---- active parts, typical values
TL07X = dict(a0=2e5, gbw=3e6, ro=100.0)         # TI SLOS080: 200 V/mV, 3 MHz (the newer die 125 dB, 5.25 MHz)
LM1875 = dict(a0=10 ** (90 / 20), gbw=5.5e6, ro=1.0)   # TI SNAS524A p.3; output resistance assumed (inside the loop)
LM317_OHM = 0.05                                # output resistance at audio frequencies (assumed; load regulation 0.1 %)
LM317_RIPPLE = 10 ** (-64 / 20)                 # ripple rejection with 10 uF at ADJ, 120 Hz (TI SLVS044: 64 dB typical for the older die, 80 for the newer)
JFET_PF = dict(gs=3.0e-12, gd=1.5e-12)          # onsemi MMBF5457: Ciss 4.5 pF, Crss 1.5 pF typical
NPN = dict(gm=0.1, beta=100.0)                  # 2N3904 at 2.6 mA, the middle of the tremolo's LED current
LED_OHM = 20.0                                  # vactrol LED at the same current
LDR_OHM = 50e6                                  # VTL5C1 in the dark (data sheet): the tremolo's loudest moment
ESD_F = 20e-12                                  # H5VND5B, junction capacitance at 0 V, maximum of its sheet
SWITCH_PF = 5e-12                               # J113 as a switch, open: gate to drain and gate to source (onsemi's sheet: 5 pF at most)
SWITCH_OHM = 60.0                               # ... closed (at most 100)
OPENS = {"Q_mrb": "FS_MRB"}                     # a JFET switch that a pedal contact opens; Q_mute is always open: the amplifier plays
ON = dict(ce=500.0, be=1e3)                     # Q_unmute, saturated while the amplifier plays: 7 uA in the collector, 20 uA in the base (assumed)
FUSE_OHM = {"F1": 0.07, "F2": 3.5}              # T1.6A cold; MF-R010 2.5 to 4.5 ohm as delivered
# ---- what is connected from outside
PICKUP = dict(r=6e3, l=2.5, c=470e-12)          # single coil, controls open, 5 m of cable (assumed)
TANK = {"1": (200.0, 0.2326), "3": (200.0, 0.3567)}    # 4FB2A1C: 1475 ohm and 2250 ohm at 1 kHz, 200 ohm DC
SPEAKER_OHM = 8.0
SECONDARY_OHM = 1.72                            # AnTek AS-0524: one half winding with the primary's share (its load test)
COIL_OHM = 100.0                                # L1, the 1 H toroid (assumed)
POT_OHM = {"POT_REV": 100e3}                    # value "reuse": the old amplifier's pot, assumed 100 k
KNOBS = dict(POT_VOL=1.0, POT_REV=1.0, POT_BASS=1.0, POT_TREB=1.0, POT_DPT=1.0, POT_SPD_A=0.5, POT_SPD_B=0.5)   # share of the track below the wiper

UNIT = {"": 1.0, "R": 1.0, "k": 1e3, "M": 1e6, "p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3}
def number(text):
    """'4.7k' '100nF/100V' '1H toroid' '10R/0.5W' -> SI value; None when it does not start with a number."""
    m = re.match(r"(\d+(?:\.\d+)?)\s*([RkMpnum]?)(?:F|H)?(?=$|[\s/])", text)
    return float(m.group(1)) * UNIT[m.group(2)] if m else None

def parts(board):
    """{ref: (value, {pin: net})} of every part on the board that has a net."""
    out = {}
    for fp in board.GetFootprints():
        pins = {p.GetNumber(): p.GetNetname() for p in fp.Pads() if p.GetNetname()}
        if pins: out[fp.GetReference()] = (fp.GetValue(), pins)
    return out

def kind(ref, value=""):
    """What a part is, from its reference: the board file has no symbol names."""
    if ref in ("R_gnd", "R_spk_rtn", "R_tg"): return "ground link"       # ground_audit.py has these in the copper
    if ref == "J_CHS" or ref.startswith(("TP_", "H", "FID")): return "pad"
    for start, k in (("Q_mute", "JFET switch"), ("Q_mrb", "JFET switch"), ("Q_unmute", "NPN on"), ("D_det", "diode"), ("D_ref", "diode"), ("D_mrb", "diode"), ("IC_PA", "LM1875"), ("IC", "opamp"), ("U", "LM317"), ("POT_", "pot"), ("Q_trem", "NPN"), ("Q", "JFET"), ("LED_", "LED"),
                     ("LS", "speaker"), ("REV", "tank"), ("VTL", "vactrol"), ("BR", "bridge"), ("SW_", "switch"), ("FS", "pedal"), ("J_IN", "jack"),
                     ("JP_", "option"), ("T", "transformer"), ("F", "fuse"), ("L", "coil"), ("D_", "ESD"), ("D", "diode"), ("R", "R"), ("C", "C")):
        if ref.startswith(start): return k
    return "?"

def jfet_card(path=os.path.join(HERE, "..", "..", "spice", "models", "jfet_2n5457.lib")):
    """Vto, Beta and Lambda of the model card the simulations use, so that both work with the same transistor."""
    t = open(path).read()
    return {k: float(v) * (1e-3 if m else 1.0) for k, v, m in re.findall(r"\b(Vto|Beta|Lambda)=(-?[\d.]+)(m?)", t)}

class Amp:
    def __init__(self, board, hot=False):
        """hot: with the optional source bypass capacitors C_s1 / C_s2 fitted."""
        self.parts = parts(board); self.hot = hot
        self.nets = sorted({n for _, pins in self.parts.values() for n in pins.values()} - set(GROUNDS))
        self.n = {net: i for i, net in enumerate(self.nets)}
        self.el, self.vc, self.gpads, self.unknown = [], [], {}, []      # two-terminal elements, controlled sources, ground pads in use
        card = jfet_card()
        for ref in sorted(self.parts):
            value, pins = self.parts[ref]; k = kind(ref, value); v = number(value)
            def end(p):
                """A terminal: ("n", node) or ("g", ground pad)."""
                if pins[p] in self.n: return ("n", self.n[pins[p]])
                return ("g", self.gpads.setdefault(f"{ref}.{p}", len(self.gpads)))
            if "(opt)" in value and not (hot and ref in ("C_s1", "C_s2")): continue
            if k in ("ground link", "pad", "option", "bridge", "diode", "LED"): continue    # open for small signals: the bridge conducts for 2 ms per half-cycle, D_det too
            if k in ("R", "C", "coil") and v is None or k == "?": self.unknown.append(f"{ref} ({value})"); continue
            if k == "R": self.el.append((end("1"), end("2"), "R", max(v, 1e-3), 0.0))
            elif k == "C": self.el.append((end("1"), end("2"), "C", v, 0.0 if v < 10e-6 else 0.1))   # electrolytics: 0.1 ohm in series (assumed)
            elif k == "ESD": self.el.append((end("1"), end("2"), "C", ESD_F, 0.0))
            elif k == "NPN on": self.el += [(end("3"), end("1"), "R", ON["ce"], 0.0), (end("2"), end("1"), "R", ON["be"], 0.0)]
            elif k == "JFET switch":
                self.el += [(end("3"), end(p), "C", SWITCH_PF, 0.0) for p in ("1", "2")]
                if ref in OPENS: self.el.append((end("1"), end("2"), "closed", OPENS[ref], SWITCH_OHM))
            elif k == "coil": self.el.append((end("1"), end("2"), "L", v, COIL_OHM))
            elif k == "fuse": self.el.append((end("1"), end("2"), "R", FUSE_OHM.get(ref, 0.1), 0.0))
            elif k == "pot":
                r = POT_OHM.get(ref) or v
                for a, b, half in (("1", "2", 0), ("2", "3", 1)):
                    if pins[a] != pins[b]: self.el.append((end(a), end(b), "pot", r, (ref, half)))
            elif k == "speaker": self.el.append((end("1"), end("2"), "R", SPEAKER_OHM, 0.0)); self.spk_ret = f"{ref}.2"
            elif k == "tank":
                for hot_pin, ret in (("1", "2"), ("3", "4")): self.el.append((end(hot_pin), end(ret), "L", TANK[hot_pin][1], TANK[hot_pin][0]))
            elif k == "transformer":
                for p in ("1", "3"): self.el.append((end(p), end("2"), "R", SECONDARY_OHM, 0.0))
            elif k == "vactrol": self.el += [(end("1"), end("2"), "R", LED_OHM, 0.0), (end("3"), end("4"), "R", LDR_OHM, 0.0)]
            elif k == "switch": self.el.append((end("1"), end("2"), "sw", ref, 0.0))
            elif k == "pedal":
                for p in ("1", "2", "3"): self.el.append((end(p), end("4"), "sw", pins[p], 0.0))
            elif k == "jack":                                              # one guitar, in input 1; the effect return by setting fx
                if ref == "J_IN1": self.el += [(end("1"), end("2"), "L", PICKUP["l"], PICKUP["r"]), (end("1"), end("2"), "C", PICKUP["c"], 0.0)]
                elif pins["1"] == "FX_RET": self.el.append((end("1"), end("2"), "sw", "fx", 100.0))
            elif k == "JFET":
                d, s, g = end("1"), end("2"), end("3")
                rs = next((number(val) for r2, (val, q) in self.parts.items() if r2.startswith("R_") and pins["2"] in q.values() and set(q.values()) & set(GROUNDS)), 2.2e3)
                i = 1e-4                                                   # drain current: i = beta (Vgs - Vto)^2 with Vgs = -i Rs
                for _ in range(60): i = 0.7 * i + 0.3 * card["Beta"] * max(-card["Vto"] - i * rs, 0.0) ** 2
                gm = 2 * math.sqrt(card["Beta"] * i)
                self.vc.append((d, s, g, s, lambda f, gm=gm: gm)); self.el += [(d, s, "R", 1 / (card["Lambda"] * i), 0.0), (g, s, "C", JFET_PF["gs"], 0.0), (g, d, "C", JFET_PF["gd"], 0.0)]
            elif k == "NPN":
                e, b, c = end("1"), end("2"), end("3")
                self.vc.append((c, e, b, e, lambda f: NPN["gm"])); self.el.append((b, e, "R", NPN["beta"] / NPN["gm"], 0.0))
            elif k in ("opamp", "LM1875"):
                m = LM1875 if k == "LM1875" else TL07X
                trios = [("1", "2", "4")] if k == "LM1875" else [("3", "2", "1"), ("5", "6", "7")] + ([("10", "9", "8"), ("12", "13", "14")] if len(pins) > 8 else [])
                for p, q, o in trios:
                    if o not in pins: continue
                    out = end(o); self.el.append((out, None, "R", m["ro"], 0.0))
                    self.vc.append((None, out, end(p), end(q), lambda f, m=m: m["a0"] / (1 + 1j * f * m["a0"] / m["gbw"]) / m["ro"]))
            elif k == "LM317":                                             # the output follows the ADJ pin, plus what is left of the input's ripple
                out = end("2"); self.el.append((out, None, "R", LM317_OHM, 0.0))
                self.vc += [(None, out, end("1"), None, lambda f: 1 / LM317_OHM), (None, out, end("3"), None, lambda f: LM317_RIPPLE / LM317_OHM)]

    def at(self, f, fx=False, pedal="", mid=False, **knobs):
        """The circuit solved at frequency f. pedal: nets whose footswitch contact is closed; mid: the mid-cut switch closed;
        fx: something plugged into the effect return; knobs: POT_x = 0..1, the share of the track between lug 1 and the wiper."""
        w = 2j * math.pi * f; N, M = len(self.nets), len(self.gpads); Y = np.zeros((N, N), complex); B = np.zeros((N, M), complex)
        pots = {**KNOBS, **knobs}
        def stamp(row, sign, term, y):                     # current sign * y * v(term) into the equation of node `row`
            if row is None or row[0] != "n" or term is None: return
            if term[0] == "n": Y[row[1], term[1]] += sign * y
            else: B[row[1], term[1]] -= sign * y
        for a, b, k, v, x in self.el:
            if k == "R": y = 1 / v
            elif k == "C": y = 1 / (x + 1 / (w * v))
            elif k == "L": y = 1 / (x + w * v)
            elif k == "closed": y = 1e-9 if v in pedal else 1 / x
            elif k == "pot": ref, half = x; y = 1 / max(v * (pots[ref] if half == 0 else 1 - pots[ref]), 1.0)
            else: y = 1 / (x or 0.05) if (v == "fx" and fx) or v in pedal or (v == "SW_MID" and mid) else 1e-9
            stamp(a, 1, a, y); stamp(a, -1, b, y); stamp(b, 1, b, y); stamp(b, -1, a, y)
        for a, b, p, q, gm in self.vc:                     # gm * (v(p) - v(q)) flows from a to b
            y = gm(f)
            for row, s in ((a, 1), (b, -1)): stamp(row, s, p, y); stamp(row, -s, q, y)
        Y[np.arange(N), np.arange(N)] += 1e-12             # a node that only capacitors reach still has a defined level
        return Solved(self, f, np.linalg.inv(Y), B)

class Solved:
    def __init__(self, amp, f, Z, B): self.amp, self.f, self.Z, self.B = amp, f, Z, B
    def z(self, a, b=None): return self.Z[self.amp.n[a], self.amp.n[b or a]]         # volts at a per ampere into b
    def port(self, a, b): i, j = self.amp.n[a], self.amp.n[b]; Z = self.Z; return Z[i, i] + Z[j, j] - Z[i, j] - Z[j, i]
    def gain(self, out, src): return self.z(out, src) / self.z(src)
    def regulator(self, out="SPK_P", rail="+33V5"):
        """Volts at the loudspeaker per volt on the main rail, the part that comes through the LM317 (0 without one)."""
        pins = self.amp.parts.get("U1", ("", {}))[1]
        return self.z(out, pins["2"]) * LM317_RIPPLE / LM317_OHM * self.gain(pins["3"], rail) if "3" in pins else 0.0
    def pa_error(self, out="SPK_P"):
        """Volts at the loudspeaker per volt in series with the LM1875's input: what its finite supply rejection works on."""
        return self.z(out, "PA_OUT") * LM1875["a0"] / (1 + 1j * self.f * LM1875["a0"] / LM1875["gbw"]) / LM1875["ro"]
    def ground(self, out="SPK_P"):
        """What each ground pad does to the loudspeaker's voltage, which is measured against the loudspeaker's own return pad."""
        h = dict(zip(self.amp.gpads, self.Z[self.amp.n[out]] @ self.B))
        if out == "SPK_P": h[self.amp.spk_ret] = h.get(self.amp.spk_ret, 0) - 1.0
        return h
