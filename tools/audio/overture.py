"""《万市开卷》. Render with python3 tools/audio/overture.py (NumPy, FFmpeg).
The notes, instruments and stereo room are generated here without samples.
"""
from pathlib import Path
import subprocess

import numpy as np

SR = 44100
TAU = 2*np.pi
rng = np.random.default_rng(1120)
DESCENT = 32.5
DURATION = 35
mix = np.zeros((2, DURATION*SR))
# A steady 4/4 from the first opening of the rollers to the pullback.
START, ARRIVAL = 1.2, 26.55
BEAT = (ARRIVAL-START)/32

# Two four-bar sentences in D. The second keeps the same opening but
# answers the half cadence on A by reaching the high tonic at the reveal.
# Each triple gives onset (quarter notes), pitch, and right-hand emphasis.
MELODY = [
    [(0,'D4',1), (1.5,'E4',.68), (2,'F#4',.90), (3,'A4',.82)],
    [(0,'B4',1), (2,'A4',.79)],
    [(0,'F#4',.93), (1.5,'E4',.67), (2,'D4',.85), (3,'B3',.73)],
    [(0,'E4',.93), (3,'A3',.59), (3.5,'B3',.67)],
    [(0,'D4',1), (1.5,'E4',.69), (2,'F#4',.92), (3,'A4',.89)],
    [(0,'B4',1), (2,'D5',.97)],
    [(0,'A4',1), (1.5,'F#4',.75), (2,'B4',.97), (3,'A4',.74)],
    [(0,'E4',.89), (1.5,'F#4',.77), (2,'A4',.94), (3,'B4',1)],
    [(0,'D5',1.15)],
]
# Bass, second plucked note, and the two inner strings. Each new harmony
# comes only on the downbeat. The last open fifth is left ringing into mist.
HARMONY = [
    ('D3','A3',None,None),
    ('G2','D3','D4',None),
    ('B2','F#3','A3',None),
    ('A2','E3','B3',None),
    ('F#3','A3','A3','F#4'),
    ('G2','D3','B3','G4'),
    ('B2','F#3','D4','F#4'),
    ('A2','E3','A3','E4'),
    ('D3','A3','F#4','A4'),
]


def hz(key):
    midi = 12*(1+int(key[-1])) + {'D':2, 'E':4, 'F#':6, 'G':7, 'A':9, 'B':11}[key[:-1]]
    return 440*2**((midi-69)/12)


def times(seconds):
    return np.arange(round(seconds*SR))/SR


def ramp(x):
    u = np.clip(x,0,1)
    return u*u*(3-2*u)


def put(at, wave, gain, pan=0):
    i = round(at*SR)
    n = min(len(wave), mix.shape[1]-i)
    mix[:,i:i+n] += np.sqrt([[1-pan],[1+pan]])*wave[:n]*gain


def noise(t, low, high):
    f = np.fft.rfftfreq(len(t),1/SR)
    shape = np.minimum(f/low,1)**2 / (1+(f/high)**4)
    w = np.fft.irfft(shape*np.exp(1j*rng.random(len(f))*TAU),n=len(t))
    return w / w.std()


def zheng(at, key, length, gain, pan=0, bend=False):
    """Separate attack and after-ring, damped by the left hand at phrase breaks."""
    f = hz(key)
    t = times(length+.24)
    # The brief initial tension releases before vibrato starts on a held note.
    pitch = 1 + .006*np.exp(-t/.038)
    if bend:
        pitch += ramp((t-.19)/.34)*(.0036*np.sin(TAU*4.7*t)+.0015)
    phase = TAU*f*np.cumsum(pitch)/SR
    position = rng.uniform(.132,.175)
    y = np.zeros_like(t)
    for k in range(1,16):
        # String stiffness, excitation point and bridge colour. Keep the
        # fundamental of a bass stroke short and let its octave carry.
        partial = k*np.sqrt(1+.000036*(k*k-1))
        colour = np.sin(np.pi*k*position)/np.sin(np.pi*position)
        amplitude = colour*k**-1.58 / (1+(k*f/3900)**3)
        decay = 1.02+.30*k**1.22
        if f<180 and k==1:
            decay += 2.8
            amplitude *= .77
        y += amplitude*np.sin(partial*phase)*np.exp(-decay*t)
    y += .058*noise(t,1200,4600)*np.exp(-t/.021)
    put(at, y*ramp(t/.006)*ramp((length+.24-t)/.32), gain, pan)


def bows(at, key, length, gain, pan, width):
    """Soft section, with independent bow entrances and a common phrase arc."""
    t = times(length+.23)
    f = hz(key)
    attack = min(.23,length*.38)
    arc = ramp(t/attack)*ramp((length+.23-t)/.34)
    arc *= .73+.27*np.sin(np.pi*t/(length+.23))
    for seat in np.linspace(-1,1,8):
        rate = rng.uniform(4.5,5.6)
        vibrato = np.sin(TAU*rate*t+rng.uniform(0,TAU))*ramp(t/.34)
        offset = rng.normal(0,2.2) + 5*vibrato + 1.6*np.sin(4*t+seat)
        phase = TAU*f*np.cumsum(2**(offset/1200))/SR + rng.uniform(0,TAU)
        voice = np.zeros_like(t)
        for k,amp in enumerate([1,.56,.37,.24,.16,.13,.09,.07,.05,.04,.03,.02],1):
            body = 1/(1+(k*f/2700)**3)
            voice += amp*body*np.sin(k*phase+rng.uniform(0,TAU))
        put(at+rng.uniform(0,.036),voice*arc,gain/np.sqrt(8),pan+seat*width)


def drum(at, gain):
    t = times(1.1)
    phase = TAU*73.4*(t+.022*(1-np.exp(-t/.052)))
    skin = sum(np.sin(k*phase)*np.exp(-decay*t)*amp for k,decay,amp in
               [(1,7,.80),(1.53,9,.62),(2.14,12,.39),(3.21,15,.25),(4.58,23,.12)])
    hit = noise(t,410,1500)*np.exp(-32*t)*.22
    put(at,(skin+hit)*ramp(t/.005),gain)


# Pickup. The same A–B gesture will lead into the second sentence.
zheng(.18,'A3',.55,.42)
zheng(.76,'B3',.41,.37)
for bar, notes in enumerate(MELODY):
    down = START + 4*bar*BEAT
    bass, reply, inner, upper = HARMONY[bar]
    strength = [.85,.76,.79,.63,.9,.87,.95,1,1.12][bar]
    zheng(down,bass,.86,.50*strength,-.27)
    zheng(down+(.055 if bar==8 else BEAT),reply,.88,.31*strength,.24)
    if inner:
        bows(down+.09,inner,BEAT*(2.2 if bar<4 else 3.35),.122*strength,-.34,.38)
    if upper:
        bows(down+.19,upper,BEAT*3.12,.129*strength,.38,.39)

    for j,(beat,key,weight) in enumerate(notes):
        next_beat = notes[j+1][0] if j+1<len(notes) else 4
        length = (next_beat-beat)*BEAT
        onset = down + beat*BEAT
        # Keep the rhythm shared when handing the tune from plucked to bowed
        # strings. Play the reprise with a lighter touch.
        level = .60 if bar<4 else .43 if beat==0 else .29
        zheng(onset+.022,key,length,level*weight,.05,bend=length>1)
        if bar>=4:
            gain = [.203,.222,.256,.29,.33][bar-4]
            bows(onset-.068,key,length*(.78 if bar==8 else .93),gain*weight,0,.55)
    if bar==8:
        bows(down+.02,'D4',2.16,.238,0,.64)
    if bar in (0,4,8):
        drum(down,[.52,.68,.94][bar//4])

# One broad lift, then let the final D settle without a percussion fill.
t = times(4.6)
put(ARRIVAL-2.3,noise(t,4300,8300)*ramp(t/2.3)*np.exp(-2.4*np.maximum(0,t-2.3)),.032)
# Two quiet answering notes under the inscription. Let the original
# closing figure follow the camera down into the first walking phrase.
zheng(ARRIVAL+4*BEAT,'A4',1.36,.26,.18)
zheng(ARRIVAL+6*BEAT,'F#4',1.06,.22,-.13)
zheng(DESCENT+.04,'A4',.58,.25,.19)
zheng(DESCENT+.65,'D4',1.4,.25,-.15)

# A shared room: two early reflections followed by a diffuse stereo tail.
for channel in mix:
    t = times(3)
    ir = noise(t,520,4200)*np.exp(-2.52*t)*ramp((t-.04)/.08)
    ir *= .166/np.linalg.norm(ir)
    ir[round(.039*SR)] += .115
    ir[round(.069*SR)] += .08
    n = 2**int(np.ceil(np.log2(len(channel)+len(ir))))
    channel += np.fft.irfft(np.fft.rfft(channel,n)*np.fft.rfft(ir,n),n)[:len(channel)]
mix = .60*np.tanh(.48*mix)
mix *= ramp((DURATION-times(DURATION))/.75)
out = Path(__file__).resolve().parents[2]/'public/audio/overture.mp3'
out.parent.mkdir(parents=True,exist_ok=True)
subprocess.run(['ffmpeg','-loglevel','error','-y','-f','f32le','-ar',str(SR),'-ac','2',
                '-i','pipe:0','-b:a','160k','-metadata','title=万市开卷',str(out)],
               input=mix.T.astype('<f4').tobytes(), check=True)
