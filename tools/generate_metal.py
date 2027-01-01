"""Original Game Gear-style score. Render with libgme, NumPy and SoundFile."""
from functools import lru_cache
import math
import struct

import numpy as np
from chip_audio import ROOT, SR, master, render

OUT = ROOT / "assets/audio"
PSG, FM = 3579545, 7670454

# Each digit or letter starts a scale degree, dots hold and dashes rest.
# The first four bars carry the main theme, the next four its answer.
SONGS = {
    "title": (156,40,41,"02563410",
        "0..2 4.5. 9... 7..4 6..3 2... 4.7. 8.6. 5... 2.3. 4..6 9... 8.5. 4..1 0... ---- "
        "b..9 7..5 4.2. 5... 6.7. 4..3 1... -2.3 4..5 8... 7..4 6.3. 2... 1..4 7... ...."),
    "stage1": (176,66,38,"03450624",
        "2.4. 7..2 -5.4 2..0 3..7 8.5. 4... -3.2 5.9. 8..5 6..4 3.1. 0... 2..4 6.4. -1.4 "
        "9..b a... -7.9 5..2 8.6. 4..8 7... ..56 7.4. 3..1 2.5. 4..2 1..3 6.8. 7... ----"),
    "stage2": (184,68,41,"50431642",
        "-5.2 4..7 9.5. 7... 4.0. 2..4 -5.3 1..4 8..5 -3.5 7..6 4.2. 1..3 5..6 4... --23 "
        "4... 7.6. 5..3 -8.7 9..5 6.8. a... 9..6 5.7. 4..1 3..5 2... 4..2 0... -0.2 3.4."),
    "stage3": (168,64,37,"01630451",
        "0.4. 1.0. -6.. 3..1 4... 3.1. 0..6 7.6. 1..5 3.1. 4..0 -4.5 6.3. 1... 0..0 0341 "
        "8... 6..4 3..5 7... 9.6. -4.1 3.6. 5..3 4... -7.6 3.1. 5..1 0..3 4..1 0... ----"),
    "stage4": (192,72,40,"32560415",
        "3..5 7.3. 9... 8.6. 2..4 6.8. 7..4 -2.1 0.5. 4..7 8.9. 5... 6..4 -2.5 3... 1.2. "
        "7... 4.2. 3..5 8..9 b.8. 6... -4.6 9.5. 4..8 7..3 2.6. 4..1 0..4 5.7. 9... ..75"),
    "stage5": (178,66,43,"05234163",
        "7... -5.2 4.7. 6..2 3.1. 5... 4..0 2.5. 9..4 7... -6.7 8..5 4.1. 2..6 3... .... "
        "2..5 4..1 0... -2.4 5..7 a... 9.5. 6..4 3.8. 7..4 2..5 6... 8..7 4.2. 0... --24"),
    "stage6": (186,70,39,"03106451",
        "1..0 3..4 0.6. 5..3 4.7. 6..0 1... -3.4 8..4 5.1. 6... 4..3 1.4. -3.1 0... 0403 "
        "7.8. a..6 4... 1.3. 5..8 6..3 0.1. 4... 6..7 8.5. 3..4 1... 3..1 0... -0.4 6.4."),
    "stage7": (200,76,38,"05423064",
        "0..7 4.2. 5..9 7.4. 6.8. 4..1 2... -2.4 5..9 a.7. 8..4 2.1. 0.3. 5..6 7... 6421 "
        "9.7. 5.4. 8... -9.a b..7 6.8. 9.4. 5... 7..3 4..6 8.4. 2..4 6..1 0... ..24 5679"),
    "warning": (160,2,37,"01010101","1... 0.1. 5... ---- 1... 0.1. 8..8 8..."),
    "boss": (194,56,40,"06104315",
        "4.1. 0..4 7..1 0.3. 6... 3..0 1.5. 4..1 0.6. 4.0. -8.6 3..1 4.3. 1..0 0... -013 "
        "7..4 8.7. 6..1 3... 1..4 6..5 3.0. 1..3 4... 7.8. 6.3. 4..0 1... 0..3 1.0. -0.1"),
    "final": (202,64,36,"01450361",
        "1.4. 6..0 3.4. 0..1 5.3. 6..8 7... 4.1. 0..4 7.6. 3..1 8.6. 4..3 1..0 0.1. -3.4 "
        "b..8 6.7. 4... 1.4. 6..9 7..3 4.1. 0... 8.4. 6..3 1.5. 4..1 0..1 3.6. 7... 6431"),
    "ending": (152,48,41,"03245140",
        "4... ..2. 5..7 9... 8..5 6... 4... -1.2 3... 5.8. 7..4 2... 1..3 2... 0... .... "
        "7..9 b... 9..5 7... 6... -4.3 2.4. 5... 8..6 4... 3..1 2.5. 4... 2..1 0... ...."),
    "continue": (120,6,40,"35241000","3... -1.3 5..2 4... 1..4 2... 0... ...."),
    "clear": (174,3,41,"34000000","2..4 7.9. 5... -3.5 8.6. 4..1 2.4. 7..9 b... .... 7... ----"),
}


# Branch themes use the same bar count and BPM as the first route of each
# stage. Each row supplies a key, bass progression, two phrases and a groove.
BRANCHES = {
    "c": (2, 38, "25304165", "25987534", "86413642", 2),
    "e": (3, 41, "04253146", "40752964", "73415820", 0),
    "f": (3, 36, "06314051", "03614785", "a8743610", 3),
    "h": (4, 42, "36205143", "38652794", "475a9364", 1),
    "i": (4, 38, "01536421", "01451736", "85741031", 3),
    "j": (4, 43, "52403614", "597458b7", "84631542", 2),
    "l": (5, 40, "03415264", "04376851", "31872460", 1),
    "m": (5, 37, "50241635", "57248635", "97425310", 2),
    "n": (5, 41, "41635024", "41658379", "a8264173", 0),
    "o": (5, 36, "16043501", "16408135", "53164710", 3),
    "q": (6, 42, "02514360", "02497854", "68945720", 1),
    "r": (6, 38, "30526145", "37529064", "58496315", 2),
    "s": (6, 40, "06431524", "07415268", "97541632", 0),
    "t": (6, 35, "01361450", "01763045", "64153810", 3),
    "u": (6, 43, "50263415", "5974a867", "64275310", 2),
    "w": (7, 40, "02634510", "04679352", "73841620", 0),
    "x": (7, 37, "41623051", "41864302", "13574610", 3),
    "y": (7, 41, "30514623", "37502489", "b8476531", 1),
    "z": (7, 36, "10546301", "10465876", "43170521", 3),
    "z_prime": (7, 39, "03264501", "07431852", "96357420", 0),
    "v_prime": (7, 43, "05364210", "09745b86", "a7596420", 2),
}
BATTLES = {
    "anemone": (182,48,41,"04135624","04758136","85362041",1),
    "urchin": (188,52,36,"06314510","06134715","83041650",3),
    "lobster": (198,60,39,"02140356","07241530","68410321",0),
    "kraken": (174,48,37,"16053421","16407135","74856130",2),
    "manta": (204,64,42,"30415264","3754b926","64839521",1),
}


def phrases(a, b, groove):
    # Each pattern addresses eight notes across two bars. The second half
    # answers the opening with a new rhythm and a different cadence.
    patterns = (
        "0.1. 2..3 -4.5 6..7 4.6. 5.3. 2... -1.0",
        "-0.1 3.2. 4..5 7.6. 5... 2..4 -1.3 0...",
        "0... 2..1 3... -4.6 7..5 6.4. 2..1 0...",
        "01.0 2.30 4..5 6.7. 3.4. 1..2 0.0. -125",
    )

    def play(notes, beat):
        return "".join(notes[int(c)] if c.isdigit() else c for c in patterns[beat%4])

    return play(a,groove)+play(b,groove+1)+play(a,groove+2)+play(b,groove+3)


for zone, (stage, key, roots, a, b, groove) in BRANCHES.items():
    bpm, bars = SONGS[f"stage{stage}"][:2]
    SONGS[f"zone_{zone}"] = bpm, bars, key, roots, phrases(a,b,groove)
for boss, (bpm, bars, key, roots, a, b, groove) in BATTLES.items():
    SONGS[f"boss_{boss}"] = bpm, bars, key, roots, phrases(a,b,groove)

SONGS["route"] = (144,16,43,"03512450",
    "2..4 5... 7..9 8.5. 4... 1..3 2... ---- 5..7 9..5 8.6. 4... 3..1 2.4. 0... ....")
SONGS["gameover"] = (108,4,36,"54105410",
    "9... 7..5 4... .... 6..4 3... 1... ..3. 4... 1.0. 3... 1... 0... .... .... ----")


def vgm(commands, samples, fm=False):
    header = bytearray(64)
    header[:4] = b"Vgm "
    struct.pack_into("<III", header, 4, 61+len(commands), 0x150, PSG)
    struct.pack_into("<I", header, 24, samples)
    struct.pack_into("<HB", header, 40, 9, 16)
    struct.pack_into("<I", header, 44, FM if fm else 0)
    struct.pack_into("<I", header, 52, 12)
    return bytes(header)+commands+b"\x66"


def wait(n):
    return struct.pack("<BH", 0x61, n)


@lru_cache(None)
def bass_sample(midi):
    # YM2612 channel 1, algorithm 4. Two operator pairs provide a round
    # fundamental and a shorter picked harmonic audible on small speakers.
    commands = bytearray()

    def reg(addr, value):
        commands.extend((0x52, addr, value))

    reg(0x28, 0)
    reg(0xb0, 0x14)
    reg(0xb4, 0xc0)
    for slot, mult, level, decay in [(0,1,26,20),(8,1,7,6),(4,3,22,22),(12,2,19,14)]:
        for addr, value in [(0x30,mult),(0x40,level),(0x50,31),(0x60,decay),
                            (0x70,4),(0x80,0x6f),(0x90,0)]:
            reg(addr+slot, value)
    block = midi//12-1
    fnum = round(hz(midi)*144*2**(21-block)/FM)
    reg(0xa4, block*8 + (fnum>>8))
    reg(0xa0, fnum & 255)
    reg(0x28, 0xf0)
    length = SR//2
    commands.extend(wait(length))
    sample = render(vgm(commands, length, True))
    return sample/max(.001, np.max(np.abs(sample)))


def hz(midi):
    return 440*2**((midi-69)/12)


def write_psg(stream, channel, midi, attenuation):
    if midi is not None:
        div = max(1, min(1023, round(PSG/(32*hz(midi)))))
        stream.extend((0x50, 0x80+32*channel+div%16, 0x50, div>>4))
    stream.extend((0x50, 0x90+32*channel+min(15,attenuation)))


def compose(name, bpm, bars, key, roots, melody):
    line = melody.replace(" ", "")
    assert len(line)%16 == 0
    scale = (0,1 if name in ("stage3","stage6","boss","final","warning") else 2,
             4 if name in ("route","clear","ending") else 3,5,7,9 if name in ("route","ending","stage2") else 8,10)
    def pitch(degree):
        return key + 12*(degree//7) + scale[degree%7]

    step = SR*15/bpm
    length = round(bars*16*step)
    low = np.zeros(length)
    stream = bytearray([0x4f,0xff])
    lead = None
    age = 0
    hard = name.startswith("boss_") or name in ("boss","final","stage3","stage7")
    for bar in range(bars):
        section = int(8*bar/bars) if bars>8 else 0
        root = int(roots[bar%8])
        # A, response, high refrain, sparse bridge, solo, return and cadence.
        rhythm = ((0,2,4,6,8,10,12,14),(0,3,4,6,8,11,12,14),(0,4,7,8,12,15))
        hits = rhythm[2 if section==3 else (key+bar//4)%2]
        for slot in range(16):
            i = bar*16+slot
            ch = line[i%len(line)]
            if ch == "-":
                lead = None
            elif ch != ".":
                d = int(ch,16)
                if section == 5:
                    d += 4 if d < 5 else -3
                elif section in (2,6):
                    d += 2 if bar%4<2 else 0
                lead = pitch(d)+24
                age = 0
            if slot in hits:
                nxt = next((v for v in hits if v>slot),16)
                degree = root + (4 if slot in (6,11) else 0)
                bass = pitch(degree)
                if bass>45:
                    bass -= 12
                start = round(i*step)
                end = min(length,round((i+(nxt-slot)*.94)*step))
                sample = bass_sample(bass)[:end-start].copy()
                sample[-160:] *= np.linspace(1,0,160)
                low[start:end] += sample
            snare = slot in (4,12) or (bar%8==7 and slot>=13)
            kick = slot in (0,6,8,11) or (hard and slot%2==0 and not snare)
            pattern = (0, 4, 2, 7) if bar%4 < 2 else (7, 4, 6, 2)
            arp = root + pattern[slot%4]
            for tick in range(4):
                # Vibrato and envelopes at four control ticks per sixteenth.
                if section == 4 and slot >= 8:
                    # Short PSG runs answer the lead during the solo.
                    run = (0, 2, 4, 7, 6, 4, 2, 1) if bar%2 else (7, 4, 5, 2, 4, 1, 2, 0)
                    write_psg(stream, 0, pitch(root+run[slot-8])+24, 2+tick)
                elif lead is not None and section!=3:
                    vib = .19*math.sin(age*.74) if age>6 else 0
                    write_psg(stream,0,lead+vib,2+min(5,age//4))
                else:
                    write_psg(stream,0,None,15)
                if section == 3:
                    write_psg(stream, 1, pitch(root+pattern[(slot*2+tick//2)%4])+24, 4+tick%2)
                elif section in (2,6,7) and lead and slot<12:
                    write_psg(stream,1,pitch(d-2)+24,7+min(4,age//5))
                else:
                    write_psg(stream,1,pitch(arp)+24, (5 if section in (3,4) else 8)+tick)
                # Third tone doubles the bass or briefly sweeps down for kicks.
                if kick and tick<3:
                    write_psg(stream,2,(56,49,45)[tick],tick)
                else:
                    write_psg(stream,2,bass+12,5 if section!=3 else 7)
                if tick==0:
                    stream.extend((0x50,0xe5 if snare else 0xe4))
                volume = (1,3,5,8)[tick] if snare else (6,10,15,15)[tick] if slot%2==0 else 15
                write_psg(stream,3,None,volume)
                stream.extend(wait(round((i+(tick+1)/4)*step)-round((i+tick/4)*step)))
                age += 1
    high = render(vgm(stream,length))
    high /= np.sqrt(np.mean(high**2))
    low /= np.sqrt(np.mean(low**2))
    master(high+.92*low, OUT/f"bgm_{name}.ogg", 1.18)


if __name__ == "__main__":
    assert len(SONGS) == 42
    for cue, song in SONGS.items():
        compose(cue,*song)
        print(cue, flush=True)
