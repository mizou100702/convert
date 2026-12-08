import numpy as np, wave, sys
SR=44100; BPM=120; B=60/BPM; NB=68; N=int(NB*B*SR)+SR
rng=np.random.default_rng(3)
def T(n): return np.arange(n)/SR
def place(buf,sig,t,g=1.0):
    i=int(t*SR); j=min(len(buf),i+len(sig)); buf[i:j]+=sig[:j-i]*g
def lp(x,fc):
    X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/SR); X*=1/(1+(f/fc)**4); return np.fft.irfft(X,len(x))
def hp(x,fc):
    X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/SR); X*=1/(1+(fc/np.maximum(f,1))**4); return np.fft.irfft(X,len(x))
def saw(f,t):
    return 2*((t*f)%1)-1
# sounds
def kick():
    t=T(int(.45*SR)); f=45+120*np.exp(-t*35); ph=2*np.pi*np.cumsum(f)/SR
    return np.sin(ph)*np.exp(-t*7)*1.0+np.tanh(4*np.sin(ph))*np.exp(-t*30)*.3
def clap():
    t=T(int(.3*SR)); n=rng.standard_normal(len(t))
    env=np.exp(-t*22)+.5*np.exp(-np.maximum(t-.012,0)*30)*(t>.012)+.4*np.exp(-np.maximum(t-.024,0)*30)*(t>.024)
    return hp(lp(n,6000),900)*env*.55
def hat(l=.05,g=.18):
    t=T(int(l*SR)); return hp(rng.standard_normal(len(t)),7000)*np.exp(-t*(60/l*.05+40))*g*.8
def b808(f,l):
    t=T(int(l*SR)); fr=f*(1+.6*np.exp(-t*40)); ph=2*np.pi*np.cumsum(fr)/SR
    env=np.minimum(1,t*200)*np.exp(-t*1.2)*np.minimum(1,(l-t)*30)
    return np.tanh(2.2*np.sin(ph))*env*.55
def pluck(f,l=.35):
    t=T(int(l*SR)); s=(saw(f,t)+saw(f*1.005,t))*.5
    return lp(s,3500)*np.exp(-t*9)*np.minimum(1,t/0.004)*.2
def pad(fs,l,cut=2200):
    t=T(int(l*SR)); s=sum(saw(f*d,t) for f in fs for d in (.997,1,1.004))/ (3*len(fs))
    env=np.minimum(1,t/0.25)*np.minimum(1,(l-t)/0.3)
    return lp(s,cut)*env*.32
def impact():
    t=T(int(2.5*SR)); f=38+60*np.exp(-t*8)
    return (np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*1.6)*.9+lp(rng.standard_normal(len(t)),1500)*np.exp(-t*5)*.3)
def riser(l):
    t=T(int(l*SR)); n=rng.standard_normal(len(t)); out=np.zeros_like(n)
    seg=len(n)//16
    for k in range(16):
        a=k*seg; out[a:a+seg]=hp(n[a:a+seg],300+k*500)
    return lp(out,7000)*(t/l)**2.2*.13
roots={'Am':55.0,'F':43.65,'C':65.41,'G':49.0}
chords={'Am':[220,261.63,329.63],'F':[174.61,220,261.63],'C':[261.63,329.63,392],'G':[196,246.94,293.66]}
prog=['Am','F','C','G']
mel={'Am':[440,523.25,659.25,523.25,440,659.25,523.25,783.99],'F':[349.23,440,523.25,440,349.23,523.25,440,698.46],
     'C':[523.25,659.25,783.99,659.25,523.25,783.99,659.25,1046.5],'G':[392,493.88,587.33,493.88,392,587.33,493.88,783.99]}
drums=np.zeros(N); bass=np.zeros(N); pads=np.zeros(N); lead=np.zeros(N); fx=np.zeros(N)
full=lambda b: 8<=b<40 or 44<=b<60
for bar in range(NB//4):
    b0=bar*4; c=prog[bar%4]; t0=b0*B
    cut=900+bar*500 if b0<8 else (1400 if 40<=b0<44 else 2600)
    if b0<64: place(pads,pad(chords[c],4*B+.3,cut),t0,1.8 if (b0<8 or 40<=b0<44) else 1.0)
    if full(b0):
        for kb in (0,1.5,2.75) if bar%2==0 else (0,1.5,2.5,3.25):
            place(drums,kick(),t0+kb*B); place(bass,b808(roots[c]*(2 if kb==2.75 else 1),1.4*B if kb<3 else .7*B),t0+kb*B)
        for cb in (1,3): place(drums,clap(),t0+cb*B)
        for h in range(8):
            place(drums,hat(),t0+h*B/2,.2 if h%2 else .14)
        if bar%2==1:
            for h in range(6): place(drums,hat(.03,.12),t0+3*B+h*B/6)
        if b0>=16:
            for i,f in enumerate(mel[c]): place(lead,pluck(f),t0+i*B/2)
    elif b0==4:
        for h in range(8): place(drums,hat(.04,.06+h*.01),t0+h*B/2)
place(fx,riser(4*B),4*B-.05); place(fx,riser(4*B),40*B); place(fx,impact(),8*B); place(fx,impact(),44*B); place(fx,impact(),60*B,.8)
# sidechain pump on pads/lead
t=T(N); pump=np.ones(N)
for b in range(NB):
    if full(b):
        i=int(b*B*SR); l=int(.35*SR); pump[i:i+l]=np.minimum(pump[i:i+l],.35+.65*(np.arange(l)/l)**.6)
mix=drums*1.0+bass*1.0+(pads*1.0+lead*1.0)*pump+fx*.8
end=int(NB*B*SR); fade=np.ones(N); fade[end-int(1.5*SR):end]=np.linspace(1,0,int(1.5*SR)); fade[end:]=0
mix*=fade
mix/=np.percentile(np.abs(mix),99.9); mix=np.tanh(mix*1.1)/np.tanh(1.1); mix/=np.max(np.abs(mix))*1.12
st=np.stack([mix,np.roll(mix,int(.0007*SR))],1)
with wave.open(sys.argv[1],'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st[:end]*32767).astype('<i2').tobytes())
print("ok", end/SR)
