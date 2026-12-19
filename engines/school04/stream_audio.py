"""Bounded-buffer audio transduction, with FFmpeg outside the SynPre kernel."""
import subprocess, shutil
import numpy as np

KINDS=('waveform','fft','logmel','cochlear')
def schema(kind, rate, nfft, hop_ms, bands, stride):
    root=f'audio/headless/{kind}/ch0/hz={rate}'
    if kind=='waveform':return root+f'/stride={stride}/v1'
    return root+f'/n={nfft}/hop={max(1,int(rate*hop_ms/1000+.5))}'+('' if kind=='fft' else f'/bands={bands}')+'/v1'

def bank(kind,n,rate,bands):
    if kind=='logmel':scale=lambda f:2595*np.log10(1+f/700);inverse=lambda x:700*(10**(x/2595)-1)
    else:scale=lambda f:21.4*np.log10(1+.00437*f);inverse=lambda x:(10**(x/21.4)-1)/.00437
    points=inverse(np.linspace(scale(50),scale(rate/2-rate/n),bands+2));f=np.arange(n//2)*rate/n
    rows=[]
    for l,c,r in zip(points,points[1:],points[2:]):
        if kind=='logmel':w=np.maximum(0,np.minimum((f-l)/(c-l),(r-f)/(r-c)))
        else:w=(1+((f-c)/(1.019*24.7*(1+4.37*c/1000)))**2)**-4
        if not w.any():w[min(len(w)-1,int(c*n/rate+.5))]=1
        rows.append(w)
    return np.array(rows)

def decoded(path,rate):
    if not shutil.which('ffmpeg'):raise RuntimeError('Audio input needs FFmpeg (Ubuntu: sudo apt install ffmpeg)')
    cmd=['ffmpeg','-nostdin','-v','error','-i',str(path),'-map','0:a:0','-af','pan=mono|c0=c0','-ar',str(rate),'-f','f32le','-acodec','pcm_f32le','pipe:1']
    p=subprocess.Popen(cmd,stdout=subprocess.PIPE)
    try:
        while data:=p.stdout.read(4*16384):
            if len(data)%4:raise ValueError('Incomplete PCM sample')
            yield np.frombuffer(data,dtype='<f4').astype(float)
        if p.wait()!=0:raise ValueError('FFmpeg decoding failed')
    finally:
        p.stdout.close()
        if p.poll() is None:p.terminate()
        p.wait()

def audio_samples(path,kind,rate,nfft,hop_ms,bands,stride):
    if kind not in KINDS:raise ValueError('Unknown audio format')
    if not 1000<=rate<=192000 or nfft not in (256,512) or not 1<=bands<=256 or hop_ms<=0 or stride<=0:raise ValueError('Invalid audio options')
    chunks=decoded(path,rate)
    try:
        if kind=='waveform':
            count=0
            for block in chunks:
                for v in block[(-count)%stride::stride]:yield [float(v)]
                count+=len(block)
            if count==0:raise ValueError('Empty decoded audio')
            return
        n=nfft;hop=max(1,int(rate*hop_ms/1000+.5));window=np.hanning(n);norm=n*np.sum(window**2);weights=None if kind=='fft' else bank(kind,n,rate,bands)
        def feature(frame):
            power=abs(np.fft.rfft(frame*window)[:-1])**2/norm;power[1:]*=2
            return (power if weights is None else np.log(np.maximum(1e-12,weights@power))).tolist()
        buf=np.empty(0);base=0;next_start=0;total=0;produced=0
        for block in chunks:
            buf=np.concatenate((buf,block));total+=len(block)
            while next_start+n<=total:
                j=next_start-base;yield feature(buf[j:j+n]);produced+=1;next_start+=hop
            discard=min(len(buf),max(0,next_start-base));buf=buf[discard:].copy();base+=discard
        if not total:raise ValueError('Empty decoded audio')
        if not produced:yield feature(np.pad(buf,(0,n-len(buf))))
    finally:chunks.close()
