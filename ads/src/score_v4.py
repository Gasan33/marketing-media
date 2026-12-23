import numpy as np
from scipy.signal import butter,sosfilt
from scipy.io import wavfile
np.random.seed(404)
sr=48000
out=np.zeros((sr*40,2))
def w(d):return np.arange(int(sr*d))/sr
def mix(t,x,a=1,p=0):
 i=int(t*sr);n=min(len(x),len(out)-i)
 if n<=0:return
 out[i:i+n]+=a*x[:n,None]*np.sqrt(np.array([1-p,1+p]))
def flt(x,f,style='lowpass'):
 return sosfilt(butter(2,f,btype=style,output='sos',fs=sr),x)
def hz(k):return 440*2**((k-69)/12)
def phase(f):return 2*np.pi*np.cumsum(f)/sr
def note(t,k,d,a=.11,p=0,instr='marimba'):
 q=w(d);f=hz(k);u=q*2*np.pi*f
 if instr=='marimba':x=(np.sin(u)+.27*np.sin(3.99*u)*np.exp(-31*q)+.179*np.sin(2.007*u))*np.exp(-6*q/d)
 if instr=='bass':
  u=u*(1+.04*np.exp(-59*q));x=(np.sin(u)+.285*np.sin(2*u)+.17*np.sin(3*u)+.087*np.sin(4*u))*np.exp(-2.8*q/d)
 if instr=='keys':x=np.sin(u+.47*np.sin(2*u)*np.exp(-3*q))*np.exp(-3.7*q/d)
 if instr=='horn':
  u=u*(1-.069*np.exp(-29*q))+.12*np.sin(2*np.pi*6*q);x=(np.sin(u)+.37*np.sin(2*u)+.21*np.sin(3*u))*np.exp(-1.6*q/d)
 if instr=='bell':
  x=(np.sin(u)+.5*np.sin(2.01*u)*np.exp(-4*q)+.361*np.sin(3.92*u)*np.exp(-7*q))*np.exp(-4*q/d)
 x*=np.minimum(1,q*290)*np.minimum(1,(d-q)*63)
 mix(t,x,a,p);mix(t+.136,x,a*.086,-p)
def sweep(t,d,lo,hi,a=.13,p=0,curve=1):
 q=w(d);u=phase(lo*(hi/lo)**((q/d)**curve))
 mix(t,(np.sin(u)+.129*np.sin(2*u))*np.sin(q/d*np.pi)**.82,a,p)
def hit(t,size=.27,a=.25,f=157):
 q=w(size);u=phase(53+f*np.exp(-40*q))
 mix(t,(np.sin(u)+.18*np.sin(u*2))*np.exp(-6*q/size)*np.minimum(1,q*1300),a)
def noise(t,d,f1,f2,a=.1,p=0,mode=0):
 q=w(d);x=flt(np.random.randn(len(q)),[f1,f2],'bandpass')
 env=np.exp(-6*q/d)*np.minimum(1,q*610) if not mode else np.sin(np.pi*q/d)**mode
 mix(t,x*env,a,p)
def woosh(t,d,a=.34,pan=.64):
 noise(t,d,170,2700,a,-pan,3);noise(t+d*.16,d*.81,590,5300,a*.68,pan,4)
 sweep(t,d,113,38,a*.19)
def tick(t,a=.1):
 noise(t,.12,8400,14500,a,.25);noise(t,.04,2300,5200,a*.37,-.49)
def clap(t,a):
 noise(t,.18,1200,6300,a,.05)
 noise(t+.012,.096,500,3000,a,-.22)
 noise(t+.025,.13,1670,5600,a*.45,.27)
 sweep(t,.071,318,153,.088)
def tap(t,pan=0):
 noise(t,.06,2000,7000,.091,pan)
 sweep(t,.039,481,284,.066,pan)
def keys(t,m,d,vol=.16,p=0):
 q=w(d);f=hz(m)
 x=np.zeros_like(q)
 for i,a in enumerate([1,.536,.22,.118,.089,.05,.021,.008],1):
  theta=q*6.2831853*f*i*(1+.00032*i*i)
  x+=a*(np.sin(theta)+.49*np.sin(theta*1.0019))*np.exp(-q*(1.34+.313*i))
 env=(1-np.exp(-238*q))*np.minimum(1,(d-q)*5.6)
 mix(t,x*env,vol*.76,p)
 noise(t,.088,200,2500,vol*.115,p)
def pluck(t,k,d,v=.127,p=0):
 q=w(d);u=2*np.pi*hz(k)*q*(1+.016*np.exp(-q*48))
 xx=(np.sin(u)+.39*np.sin(u*2.001)*np.exp(-q*16)+.27*np.sin(u*3.004)*np.exp(-q*13)+.18*np.sin(u*4.007)*np.exp(-q*22))
 mix(t,v*xx*np.exp(-4.8*q/d)*np.minimum(1,411*q),1,p)
 noise(t,.065,310,5610,.031,p)
def strings(t,k,d,v,p):
 q=w(d);u=2*np.pi*hz(k)*q+.127*np.sin(32*q)
 x=np.zeros_like(q)
 for a in [.9971,1.0013,1.0044]:
  x+=np.sin(u*a)+.31*np.sin(u*a*2.002)+.176*np.sin(u*a*3.002)+.109*np.sin(u*a*4.001)
 mix(t,x*np.sin(q/d*pi)**1.13,v/2,p)
def buzz(t):
 for dt in (0,.144):
  q=w(.107)
  mix(t+dt,np.sin(pi*q/.107)**.44*(np.sin(2*pi*q*121)+.47*np.sin(2*pi*q*242)+.14*np.sin(2*pi*q*453)),.13,-.127)
def alert(t,hi=0):
 buzz(t)
 for j,k in enumerate([76,83,88][:2+hi]):note(t+j*.121,k,.972,.146-j*.024,.178,'bell')
def wind(t,d):
 q=w(d)
 x=flt(np.random.randn(len(q)),[150,700],'bandpass')
 mix(t,x*np.sin(pi*q/d)**.76*(.83+.34*np.sin(q*3.43)),.146,-.49)
 noise(t,d,740,1223,.046,.56,1)
def clink(t):
 noise(t,.112,1481,9111,.227,.11);hit(t,.145,.172)
 for i,k in enumerate([79,91,98,105]):
  note(t+i*.004,k,1.62-i*.24,.12-i*.02,.14,'bell')
def magic(t):
 noise(t,.81,66,1107,.411,-.23,1);woosh(t,.81,.371);hit(t+.34,.51,.373,109)
 for j,k in enumerate([57,64,69,73,76,81,85,88,92,93,97]):
  note(t+.225+j*.052,k,1.7,.129-.006*j,(j-5)*.159,'bell')
def scratch(t):
 sweep(t,.193,1511,196,.133);sweep(t+.169,.125,212,852,.148)
 noise(t,.312,590,5701,.128,0,1)
def pen(t):
 for i in range(2):
  noise(t+.24*i,.166,850,6900,.193,.051,1)
  sweep(t+.24*i,.128,324+53*i,174,.063)
def swipe(t):
 woosh(t,.253,.207,-.31);tap(t+.19)
def twinkle(t):
 for j,k in enumerate([74,81,86]):note(t+j*.081,k,.931,.125,.29,'bell')
from math import pi
def mixfilm(d):
 global out
 out=np.zeros((d*sr,2))
 short=d==15
 buzz(.073)
 if short:
  keys(.02,50,1.59);keys(.227,69,1.61,.141);wind(1.12,2.82);clink(1.93);magic(2.14)
  scratch(4.52);swipe(6.41);swipe(8.131);pen(9.054);twinkle(9.971)
  for j in range(7):tap(10+.061*j)
 else:
  for i,(t,k) in enumerate([(0,50),(.2,57),(.52,65),(1.41,64),(2.2,60),(3.08,46),(3.22,53),(3.52,62),(4.62,64),(5.28,65),(6.4,45),(6.71,57),(7.935,61),(8.476,69)]):
   keys(t,k,2.61,.159 if k>55 else .189,.212*(-1)**i)
  noise(.02,3.23,1310,7711,.021,-.21,1)
  for i in range(9):tap(.776+i*.083,.291*(-1)**i)
  for i in range(5):tap(1.78+i*.051)
  hit(2.79,.157,.191);wind(2.69,8.4);wind(10.91,12.7)
  for j in range(6):
   t=3.019+.601*j;noise(t,.331,191,1632,.224,(-1)**j*.412,1);hit(t,.19,.091)
  alert(4.227);clink(7.168)
  for i in range(4):noise(8.726+i*.198,.22,657,3860,.157,.12,1)
  magic(9.716);scratch(13.61)
  for i in range(3):tap(17.192+.287*i,.19)
  swipe(16.646);swipe(23.917);pen(25.212);twinkle(26.168)
  for i in range(9):tap(26.197+i*.06)
  for i in range(11):tap(29.013+i*.085,.35*(-1)**i)
  swipe(29.973);note(30.217,79,.5,.138,0,'bell')
  alert(31.318,1)
  sweep(33,.183,511,712,.104)
  wind(34.931,2.8)
 # plucked middle
 if not short:
  bars=[(10.49,50,[65,69,74,77]),(11.735,45,[64,67,73,76]),(14.218,46,[62,65,69,74]),(15.451,48,[64,67,72,76]),(16.689,41,[65,69,72,77]),(17.92,45,[64,67,73,76]),(19.16,50,[65,69,74,77]),(20.401,43,[62,65,70,74]),(21.64,46,[65,69,74,77]),(22.88,48,[67,72,76,79])]
 else:bars=[(2.91,50,[65,69,74,77]),(4.945,46,[62,65,69,74]),(6.194,48,[64,67,72,76]),(7.434,41,[65,69,72,77])]
 for i,(t,r,notes) in enumerate(bars):
  pluck(t,r,.581,.23,-.126);pluck(t+.622,r+7,.451,.128,-.094)
  for j,k in enumerate(notes):
   pluck(t+.301+(j%2)*.621+.024*(j//2),k,.35,.119,(j-2)*.218)
  if i%2==0:pluck(t+.77,notes[-1]+2,.315,.087,.194)
  if i%3:pluck(t+1.089,notes[-1],.448,.116,.35)
  if not short and i in (1,6):
   for j in range(3):note(t+.061*j,notes[3]-j*2,.425,.079,.33,'marimba')
 # finish in the relative major
 chords=[[46,53,62,65,69],[48,55,60,64,67],[50,57,62,65,69],[41,48,57,64,69],[46,53,62,65,69],[48,55,62,64,67],[41,48,57,60,65]]
 T=[24.056,26.161,28.279,30.361,32.466,34.57,37.51] if not short else [8.331,10.441,12.526]
 for j,t in enumerate(T):
  chord=chords[j if j<len(T)-1 else 6]
  final=j==len(T)-1
  for i,k in enumerate(chord):
   keys(t+i*.021,k,2.45,.131 if i<2 else .089,(i-2)*.16)
   if i>0:strings(t,k,2.446,.046,(i-2)*.31)
  if not final:
   for i,k in enumerate([chord[-1]+7,chord[-1]+5,chord[-1]+3,chord[-1]]):
    if i!=1 or j%2:keys(t+.521*i,k,1.481,.102,.31)
   if j<4 and not short:
    hit(t,.226,.155);hit(t+1.05,.221,.103)
    for i in range(4):tick(t+.279+.521*i,.047)
  else:
   for i,k in enumerate([69,72,77,81]):note(t+.083*i,k,2.005,.085,.227,'bell')
   woosh(t-.211,.388,.224)
 # light room reflections and limiter
 for delay,gain in [(.053,.114),(.117,.083),(.201,.071),(.337,.053)]:
  n=int(sr*delay);out[n:]+=out[:-n,::-1]*gain
 out[:250]*=np.linspace(0,1,250)[:,None];out[-22500:]*=np.linspace(1,0,22500)[:,None]
 out=.921*np.tanh(out*1.83)
 wavfile.write('score%d.wav'%d,sr,(out*32767).astype('int16'))
mixfilm(40);mixfilm(15)
