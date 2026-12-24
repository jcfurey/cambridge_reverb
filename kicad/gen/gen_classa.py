#!/usr/bin/env python3
"""Generate the Class-A variant of the power amplifier as a schematic of its own.

EXPLORATION ONLY: it is on neither board, no board has a place for its extra parts, and it is not a
drop-in replacement (docs/classA-power-amp.md). An LM317 as a constant-current sink, 1.25 V / R_set =
0.5 A from the output to power ground, keeps the LM1875's upper transistor conducting: single-ended
class A up to about 1 W into 8 ohm, AB beyond.

The LM1875 stage, the loudspeaker and the star point are drawn by the same functions as on the boards'
schematic (gen_kicad.output_stage, speaker_and_star). Until 2026-12 they were a copy, and the copy
missed the ripple filter of errata #21, the power ground of #32 and the voltage ratings of #36: 0.4 V of
hum at the loudspeaker (errata #60).

    python3 kicad/gen/gen_classa.py       # writes kicad/power_amp_classa.kicad_sch and .kicad_pro; exit code 1 = do not use the result
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_kicad as g

def build():
    """The sheet; its parts are in g.COMPONENTS afterwards."""
    g.set_profile("tht"); g.COMPONENTS.clear()
    s = g.Sheet("Power Amp, Class-A variant", "power_amp_classa.kicad_sch", root=True)
    s.frame(6, 6, 158, 61, "EXPLORATION ONLY: ON NEITHER BOARD, NOT A DROP-IN FOR THE POWER AMP PAGE",
        "Neither board has a place for U_ccs and R_set or for the heat, and nothing of this has been built or measured. The LM1875 stage below is the one of the boards, part for part; its explanations are on their Power Amp page.")
    g.output_stage(s)

    # ---- the current sink: the only thing that differs from the boards. Its ADJ pin and R_set go to
    # the same end of the power ground: 1.25 V across R_set sets the current. The signal ground would
    # take the 0.5 A through R_gnd and the planes (errata #32).
    s.frame(6, 63, 82, 97, "CLASS-A CURRENT SINK, 0.5 A",
        "1.25 V / R_set = 0.5 A from PA_OUT to PGND, signal or not. As long as the loudspeaker takes less than that (0.5 A peak = 1 W into 8 ohm) the LM1875's upper transistor never turns off; above that the stage works in class AB.\n"
        "U_ccs' TAB IS ITS OUTPUT PIN: LIVE, +1.25 V. INSULATE IT FROM THE HEATSINK. Bolted bare to grounded metal it shorts R_set, and the sink then draws the LM317's own limit, 1.5 A or more (2.2 A typical).\n"
        "The price, in the model, before a note is played: 8.5 W in the LM1875, 6.7 W in U_ccs, 0.6 W in R_set, 16 W of heat for as long as the amplifier is on (18 W at 132 V mains). +33V5 sags to 30 V, and each half of the transformer's winding carries 0.75 A, 72 % of its rating. "
        "Whether it can be heard is open: the LM1875 is at 0.015 % distortion in class AB already (data sheet, 20 W).")
    s.node("PA_OUT", 17, 84, "l")
    s.comp("LM317", "U_ccs", "LM317T", 26, 84, {"3": "PA_OUT", "2": "CCS_O", "1": "PGND"}, t="ar")
    s.comp("R", "R_set", "2.5R/2W", 36, 86, {"1": "CCS_O", "2": "PGND"}, 270)     # 0.63 W: a 2 W part. 2.4R (E24) gives 0.52 A

    s.frame(84, 63, 158, 97, "WHERE IT IS CONNECTED",
        "PA_IN comes from the tremolo page's output buffer, +33V5 from behind F1, VREG_IN (31 V, filtered) from C_filt1, AC1 from one end of the transformer's winding, PGND from the transformer's centre tap and C_main. The loudspeaker and the two 0R links that join the grounds are drawn as on page 9 of the boards' schematic.\n"
        "The diamonds (PWR_FLAG) are for KiCad's rule check only: they stand where a supply enters this drawing.")
    s.comp("JACK", "J_PAIN", "from IC2-B", 92, 83, {"1": "PA_IN", "2": "GND"}, t="a")
    s.node("PA_IN", 97, 82, "r")
    s.comp("JACK", "J_SUP", "from the supply", 92, 92, {"1": "VREG_IN", "2": "AC1"}, t="a")
    g.speaker_and_star(s, 136, 82)
    for ref, net, x in (("#FLG1", "+33V5", 107), ("#FLG2", "PGND", 113), ("#FLG3", "GND", 119)):
        s.comp("PWR_FLAG", ref, "", x, 84, {"1": net})
    return s

def write_project_file():
    """The project file kicad-cli needs beside it, with the rule-check settings of the boards' project."""
    main = json.load(open(os.path.join(g.ROOT, "cambridge_reverb.kicad_pro"))); name = "power_amp_classa"
    pro = {"erc": main["erc"], "libraries": main["libraries"], "meta": dict(main["meta"], filename=name + ".kicad_pro"), "schematic": {}, "sheets": []}
    open(os.path.join(g.ROOT, name + ".kicad_pro"), "w").write(json.dumps(pro, indent=2) + "\n")

if __name__ == "__main__":
    g.write_primitives_lib(); s = build(); bad = g.net_problems() + s.problems()
    path = s.render(); write_project_file()
    for b in bad: print(b)
    print(f"{len(bad)} PROBLEMS in the Class-A sheet, see above" if bad else f"generated {os.path.relpath(path, os.path.join(g.ROOT, '..'))}, {len(g.COMPONENTS)} parts")
    sys.exit(1 if bad else 0)
