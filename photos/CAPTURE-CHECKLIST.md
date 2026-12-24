# Photo & measurement capture checklist

> **You need** a multimeter, and a 100 Ω / 5 W resistor with two insulated clip leads. The resistor is on no parts list.

> **First, every time:** pull the plug; the power switch is not enough. Empty the big filter capacitor: hold a 100 Ω /
> 5 W resistor across it for five seconds, by insulated leads. Measure across it: below 1 V, or do not touch it yet.
> More about it in [docs/03](../docs/03-wiring-harness.md#every-time-before-you-touch-anything-inside).
> **Everything on this page is done with the plug out.**

This page collects what only the old amplifier can tell. The sizes of the chassis have a sheet of their own:
[docs/07](../docs/07-chassis-measurement.md). The readings on the new board go into the form at the end of
[production/BRING-UP.md](../production/BRING-UP.md).

## Photos to take

**Before you remove anything**
- [ ] Full chassis, top and bottom
- [ ] Front control panel (all knob positions/labels)
- [ ] Rear panel (jacks, fuse, power entry)
- [ ] Under-chassis overview
- [ ] Close-up of the original PCB 25-5274-2 (both sides)
- [ ] **Mains side:** where the cord enters and how many cores it has, fuse holder, power switch, line-reverse switch, and
      every capacitor that sits on that switch or between a mains wire and the chassis
- [ ] Transformer T1: every lead with its colour, and any markings
- [ ] Heatsink bracket with the original output devices, and the room around it
- [ ] Footswitch socket: the wires on its six pins
- [ ] Input jacks: all their lugs. A third lug is a switch contact
- [ ] Reverb tank: the part number, and how it sits in the cabinet (flat or upright, open side, sockets)

**While you take it apart**
- [ ] Wire colours and routes, before you remove the loom (label both ends)
- [ ] Pot and jack lug wiring before you unsolder it

**While you build**
- [ ] The boards as they arrive, both sides
- [ ] The new board after each step of BRING-UP
- [ ] The wiring in the chassis, before it goes back into the cabinet

Keep filenames descriptive (`01-chassis-bottom.jpg`, `08-T1-secondary.jpg`).

## Readings to take, with the ohmmeter

Take one wire off each part first, otherwise you measure the rest of the amplifier with it. What to do when a part
fails: [docs/08](../docs/08-verified-bom.md).

| Part | Measure | Yours | Right |
|---|---|---|---|
| Reverb tank, input coil | core to shell of the INPUT socket, cable off | | about 200 Ω. From under 1 Ω to about 60 Ω: wrong type |
| Reverb tank, output coil | the same at the OUTPUT socket | | about 200 Ω |
| MRB inductor | its two leads; if you can, the inductance as well | | 50 to 100 Ω; about 1 H |
| The six pots | outer lugs. They are replaced ([docs/08](../docs/08-verified-bom.md)); this only shows whether the factory's schematic fits your amplifier | | VOLUME, BASS, TREBLE 10k; REVERB 3k; SPEED 50k; DEPTH 1M |
| Pots and knobs | hole in the panel, shaft, hole in the knob | | the new ones: 7.5 mm, 6 mm |
| Loudspeaker | its two terminals | | 3 to 3.5 Ω: it has 4 Ω, the original's value. 6 to 7 Ω: it has 8 Ω |
| Transformer, secondary | each end to the centre tap | | both the same, a few ohms at most |
| Transformer, primary | its two leads | | clearly more than the secondary |
| Input jacks | tip lug to the third lug, without and with a plug | | 0 Ω without, open with |
| Input jacks | sleeve lug to the bare panel | | 0 Ω: metal jacks. Open: insulated jacks |
| Footswitch plug | which two pins close with REVERB / TREMOLO / MRB | | 3 and 6 / 1 and 6 / 4 and 6, by the factory's schematic |

The voltage of the transformer is **not** measured here. That needs the mains, a fuse and a series lamp:
[docs/03](../docs/03-wiring-harness.md#test-it-before-the-board-is-connected).
