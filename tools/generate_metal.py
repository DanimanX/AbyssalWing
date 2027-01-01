"""Original FM metal / arcade dance score. Run with numpy and soundfile from any directory."""
from pathlib import Path
import numpy as np
import soundfile as sf

OUT = Path(__file__).resolve().parents[1] / "assets/audio"
SR = 22050
# ID, BPM, bars, tonic, chord degrees, lead contour, rhythm mask
SONGS = [
    ("title",156,40,40,"05463245","02467542",0x9595),
    ("stage1",176,66,40,"00536451","02475231",0x9b99),
    ("stage2",184,68,38,"05304625","42035674",0xb4b5),
    ("stage3",168,64,36,"01045016","07532124",0x9393),
    ("stage4",192,72,41,"06230154","43210765",0xdb55),
    ("stage5",178,66,39,"03405261","25764231",0x955b),
    ("stage6",186,70,37,"01543041","31207453",0x9975),
    ("stage7",200,76,40,"06350451","67452310",0xbb5b),
    ("warning",160,2,36,"01","01010101",0x1111),
    ("boss",194,56,38,"01036154","01765432",0xbdb5),
    ("final",202,64,36,"01462051","76530241",0xddbb),
    ("ending",152,48,43,"03524650","02456742",0x5151),
    ("continue",120,6,38,"654310","75432021",0x1111),
    ("clear",174,3,43,"450","02467547",0x1515),
]
rng = np.random.default_rng(2612)
tau = np.pi * 2

def render(name, bpm, bars, key, chords, hook, mask):
    step = SR * 15 / bpm
    mix = np.zeros(round(bars * 16 * step))
    scale = [0, 1 if name in ('boss','final','stage6','warning') else 2,
             4 if name in ('clear','ending') else 3, 5, 7, 8, 10]

    def note(degree):
        return key + scale[degree % 7] + 12 * (degree // 7)

    def play(i, length, pitch, voice, gain):
        start = round(i * step)
        buf = mix[start:round((i + length) * step)]
        t = np.arange(len(buf)) / SR
        env = np.clip(np.minimum(t * 950, (len(buf)/SR - t)*190), 0, 1)
        f = 440 * 2**((pitch - 69)/12)
        p = tau * f * t
        if voice == 'guitar':
            mod = np.sin(2*p + 1.3*np.sin(3*p)) * (1.6 + np.exp(-40*t))
            x = np.tanh(2.7*np.sin(p + mod + .6*np.sin(p))) * np.exp(-8*t)
        elif voice == 'bass':
            x = np.sin(p + 1.85*np.sin(2*p)*np.exp(-21*t)) + .24*np.sin(2*p)
        elif voice == 'lead':
            p += .33*np.sin(35*t) - 1.5*np.exp(-60*t)
            x = np.sin(p + np.sin(2*p + .5*np.sin(3*p))*(.6+np.exp(-24*t)))
        elif voice == 'stab':
            x = np.sin(p + 1.9*np.sin(p)*np.exp(-8*t))*np.exp(-6*t)
        elif voice == 'psg':
            divider = round(3579545/(32*f))
            x = np.sign(np.sin(tau*3579545/(32*divider)*t))*np.exp(-14*t)
        elif voice == 'kick':
            x = np.sin(tau*(51*t + 2.4*(1-np.exp(-65*t))))*np.exp(-21*t)
        else:
            noise = rng.uniform(-1, 1, len(t))
            if voice == 'snare':
                x = (noise + .65*np.sin(tau*181*t))*np.exp(-16*t)
            else:
                x = np.diff(noise, prepend=0)*np.exp(-47*t)
        buf += x * gain * env

    # Two-bar calls and answers. Each digit selects a scale degree in the
    # song's own motif. Dots sustain, dashes leave room for bass and drums.
    phrases = [
        ("0..-12..-3.4..5.", "6.7.4...2..-1.0."),
        ("-0.1..2.3...-45.", "6..5.4.-3.2.1..."),
        ("0...-1.2..3..4.-", "-56.7..4.2..0..."),
        ("01.2.-3.4..56.7.", "6...5.3.-4.2.1.."),
        ("0..12.-34...-56.", "7.6..5.4..-32.1."),
    ]
    style = [entry[0] for entry in SONGS].index(name) % len(phrases)
    dance = name in ("stage2", "stage4", "stage6", "title", "continue")
    heavy = name in ("boss", "final", "stage7", "stage3")
    for bar in range(bars):
        section = int(bar*8/bars)
        root = int(chords[bar % len(chords)])
        solo = section in (4, 5)
        breakbeat = section == 3 and bars > 8
        chorus = section in (2, 6, 7)
        line = phrases[(style + int(chorus) + 2*int(solo)) % len(phrases)][bar%2]
        if name == "warning":
            line = "0...----1...----"
        if name == "clear":
            line = ("0.1.2..3.4..5...", "6..5.4..3.2.1...", "0...........----")[bar]
        for s in range(16):
            i = bar*16+s
            if dance and s%2:
                i += .1
            fill = bar%8 == 7 and s >= 12
            if fill:
                play(i,1,0,"snare",.18+.07*(s-12))
            elif s in ((8,) if breakbeat else (4,12)):
                play(i,3,0,"snare",.40)
            if s in ((0,10) if breakbeat else (0,4,8,12) if dance else (0,3,6,8,10,14)):
                play(i,2.5,0,"kick",.62)
            if heavy and solo and s%2 and s<12:
                play(i,1,0,"kick",.36)
            if s%2 == 0 and not breakbeat:
                play(i,1.6,0,"hat",.17 if s%4 else .07)
            bass = (0,3,6,7,10,12,14) if dance else (0,2,4,7,8,11,14)
            if s in bass:
                d = root + (4 if s==7 else -1 if s==14 and bar%2 else 0)
                play(i, .88 if s in (6,7) else 1.85, note(d)-(0 if s in (3,11) else 12),"bass",.31)
            if not breakbeat and (mask & (1<<s)) and (not dance or chorus or s%4==0):
                length = 1.8 if chorus and s%4==0 else .82
                play(i,length,note(root),"guitar",.21 if heavy else .15)
                play(i,length,note(root)+7,"guitar",.13)
            if s in ((2,6,10,14) if dance else (2,11)) and not solo:
                for d in (2,4,6):
                    play(i,1.9,note(root+d)+12,"stab",.08)
            if (solo or breakbeat) and (s%2 or solo):
                play(i,.86,note(root+(0,4,2,6)[s%4])+19,"psg",.065)
            if line[s].isdigit():
                end = s+1
                while end<16 and line[end]==".":
                    end += 1
                degree = int(hook[int(line[s])])
                if bar%8 in (3,7):
                    degree = 7-degree
                if solo:
                    degree += 2
                if name=="clear" and bar==2:
                    degree = 7
                pitch = note(degree)+12
                length = (end-s)*.91
                play(i,length,pitch,"lead",.285)
                if chorus:
                    play(i,length,note(degree+2)+12,"lead",.125)
                elif not breakbeat:
                    play(i+3,length,pitch,"lead",.065)
                if solo and length>2:
                    play(i+1,1,note(degree+1)+24,"psg",.07)
    sf.write(OUT / f"bgm_{name}.ogg", .8*np.tanh(mix), SR, subtype="VORBIS")

if __name__ == '__main__':
    for song in SONGS:
        render(*song)
    t = np.arange(SR//3)/SR
    sf.write(OUT/'sfx_coin.wav', .65*np.sin(tau*t*np.where(t<.07,988,1480))*np.exp(-9*t), SR)
