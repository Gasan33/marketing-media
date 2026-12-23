from PIL import Image,ImageDraw,ImageFont,ImageChops,ImageEnhance,ImageFilter
import os,time,math,random,json
from functools import lru_cache as cache
import numpy as np
from math import sin,cos,pi,exp
W,H=1080,1920
size=(W,H)
white='#fffdf7';yellow='#ffe092';dark='#17142c';blue='#342060';violet='#6734e8';mint='#68f4d7';gray='#615873';lav='#d7c9ff';pink='#d03956';green='#046957'
def c(t):return max(0,min(1,t))
def sm(x):x=c(x);return x*x*(3-2*x)
def gauss(f,k,d):return exp(-((f-k)/d)**2)
def select(ar,en,arab):return arab if ar else en
def blank(sz=size):return Image.new('RGBA',sz)
@cache(180)
def font(sz,ar,w):
 return ImageFont.truetype(('fonts/NotoSansArabic-'+('Bold' if w else 'Regular')+'.ttf') if ar else 'fonts/'+('Poppins_700Bold.ttf' if w else 'Inter_400Regular.ttf'),sz)
def ft(t,sz,maxw,w=1):
 ar=any(1536<=ord(l)<=1791 for l in t)
 f=font(sz,ar,w)
 if f.getlength(t)>maxw:f=font(max(12,int(sz*maxw/f.getlength(t))),ar,w)
 return f
def text(d,x,y,msg,sz,fill,maxw=906,w=1,anchor='c',sw=0):
 f=ft(msg,sz,maxw,w);x0,y0,x1,y1=f.getbbox(msg)
 x-=((x0+x1)/2 if anchor=='c' else (x0 if anchor=='l' else x1))
 d.text((round(x),round(y-(y0+y1)/2)),msg,font=f,fill=fill,stroke_width=sw)
def disk(d,x,y,r,col):d.ellipse((x-r,y-r,x+r,y+r),fill=col)
def rect(d,x,y,w,h,r,col,stroke=None,th=1):d.rounded_rectangle((x,y,x+w,y+h),r,fill=col,outline=stroke,width=th)
def star(d,x,y,r,col):
 d.polygon([(x+r*cos(k*pi/4)*(1 if k%2==0 else .281),y+r*sin(k*pi/4)*(1 if k%2==0 else .281)) for k in range(8)],fill=col)
def tick(d,x,y,u,col):
 d.line([(x-u,y),(x-u*.23,y+u*.71),(x+u,y-.78*u)],fill=col,width=int(.321*u),joint='curve')
def logo(d,y,n,light=True):
 t='Rolefora';w=font(n,False,1).getlength(t)
 r=int(n*.511);x=540-w/2-13
 disk(d,x,y,r,'#844dff');text(d,x,y,'R',int(n*.835),white)
 text(d,x+r+24+w/2,y,t,n,white if light else dark)
def heart(d,x,y,s):
 p=[]
 for i in range(65):
  t=2*pi*i/64
  p.append((x+s*(sin(t)**3),y-s*(13*cos(t)-5*cos(2*t)-2*cos(3*t)-cos(4*t))/16))
 d.polygon(p,fill='#ff5571')
@cache(16)
def sky(typ):
 y,x=np.mgrid[0:H:4,0:W:4].astype('f');v=y/H;u=x/W
 if typ=='night':cols=['0e1644','181f48','444476','b69cbc','464582'];sun=None
 if typ=='dusk':cols=['201749','653770','ec846e','ffca81','f36b4f'];sun=(.801,.351)
 if typ=='magic':cols=['211143','593776','c96679','ffc071','f77540'];sun=(.136,.326)
 if typ=='morning':cols=['5996db','8abdef','abe3f5','ffe1b4','f69573'];sun=(.881,.282)
 if typ=='sunrise':cols=['59388c','b365a0','fa927c','ffe7a1','ff9256'];sun=(.47,.339)
 if typ=='brand':cols=['180b38','301364','462096','281057','160935'];sun=None
 if typ=='editor':cols=['170e36','44227d','8960ff','45288b','20124d'];sun=None
 a=np.zeros((*x.shape,3),np.float32)
 for i in range(3):
  a[:,:,i]=np.interp(v,[0,.16,.289,.469,1] if typ not in ('brand','editor') else [0,.18,.46,.71,1],[int(col[2*i:2*i+2],16) for col in cols])
 if sun:
  r2=((u-sun[0])**2+(1.778*(v-sun[1]))**2)
  a+=np.exp(-r2*13)[:,:,None]*[84,68,24]+np.exp(-r2*92)[:,:,None]*[72,91,58]
 if typ=='brand':a+=np.exp(-((u-.4)**2*7+(v-.654)**2*9))[:,:,None]*[16,16,41]
 im=Image.fromarray(a.clip(0,255).astype('uint8')).resize(size,Image.Resampling.BICUBIC)
 d=ImageDraw.Draw(im,'RGBA');r=random.Random(334)
 if sun:disk(d,W*sun[0],H*sun[1],72,(255,248,196,255))
 if typ not in ['morning']:
  for i in range(192):
   X=r.randrange(W);Y=r.randrange(H if typ in ['brand','editor'] else 499)
   disk(d,X,Y,r.randint(1,3),(253,232,196,r.randint(35,184)))
   if i%14==0:star(d,X,Y,r.randint(5,11),(255,238,181,189))
 if typ in ['magic','dusk','sunrise','morning']:
  for i in range(15):
   x=r.randint(-650,W);y=r.randint(343,810);l=r.randrange(195,771)
   d.polygon([(x,y),(x+l*.45,y-r.randint(7,29)),(x+l,y+3)],fill=(255,219,194,r.randint(15,45)))
 return im
def rad(x,y,rx,ry):
 a,b=np.mgrid[0:H:5,0:W:5].astype('f')
 return np.exp(-((a-y)/ry)**2-((b-x)/rx)**2)
@cache(12)
def mask(kind):
 if kind==0:a=.38*(1-rad(540,882,779,1149))+.21*rad(540,1667,1041,362)
 if kind==1:a=rad(563,1002,380,351)
 if kind==2:a=rad(835,354,522,532)
 if kind==3:a=rad(100,619,359,471)
 if kind==4:a=rad(500,850,619,744)
 return Image.fromarray((a*255).clip(0,255).astype('uint8')).resize(size,Image.Resampling.BILINEAR)
def screen(im,color,k,alpha):
 layer=Image.new('RGB',size,color)
 a=mask(k).point(lambda i:round(i*alpha))
 im.paste(ImageChops.screen(im,layer),mask=a)
def base(f):
 if 577<=f<=696:return sky('editor').copy()
 if f>900:return sky('brand').copy()
 k=(f-1)//2*2+1
 path=('frames/' if k<=72 or 697<=k<=840 else 'mid/')+('%04d.png'%k)
 if not os.path.isfile(path):raise FileNotFoundError(path)
 try:src=Image.open(path).convert('RGBA')
 except OSError:
  time.sleep(.64);src=Image.open(path).convert('RGBA')
 typ='night' if f<=72 else 'dusk' if f<237 else 'magic' if f<697 else 'morning' if f<=840 else 'sunrise'
 im=sky(typ).copy();im.paste(src,mask=src.getchannel('A'))
 table={'night':[(.686,2),(.786,6),(.968,18)],'morning':[(1.11,6),(1.058,5),(.984,5)],'dusk':[(1.127,6),(.984,0),(1.016,9)],'magic':[(1.124,9),(1.017,0),(1.01,5)],'sunrise':[(1.18,8),(1.079,6),(1.012,7)]}[typ]
 im=im.point([min(255,int(v*a+t)) for a,t in table for v in range(256)])
 im=ImageEnhance.Color(im).enhance(1.108)
 im.paste((17,8,47),(0,0,W,H),mask(0))
 if f<=72:screen(im,'#7096ff',1,.41*(1-sm((f-51)/16)))
 if 72<f<=236:screen(im,'#ff8735',2,.33)
 if 236<f<=576:screen(im,'#fc894d',3,.26)
 if 696<f<=900:screen(im,'#ffca89',2,.41)
 if 224<f<301:
  screen(im,'#ffe478',4,.86*gauss(f,247,7)+.16)
  d=ImageDraw.Draw(im,'RGBA')
  for i in range(38):
   phase=(f-227-i*.61)/45
   if 0<phase<1:
    a=phase*2+i*2.4;u=sin(pi*phase)
    star(d,491+u*352*sin(a)+phase*165,1151-phase*796+u*336*cos(a),u*(8+i%6), (255,239,164,round(222*u)))
 if 170<f<=189:
  d=ImageDraw.Draw(im);star(d,540,923,gauss(f,176,3)*77,white)
 if 841<=f<=900:screen(im,'#ffcb71',4,.112)
 return im
def paste(im,card,y,age,remain=10,offset=0,small=False):
 a=sm((age+1)/4)*sm((remain+1)/4)
 if a<.001:return
 zoom=1-.035*(1-a)+.018*gauss(age,4.6,1.83)
 if abs(zoom-1)>.002:card=card.resize((int(card.width*zoom),int(card.height*zoom)),Image.Resampling.LANCZOS)
 m=card.getchannel('A')
 if a<1:m=m.point(lambda i:int(i*a))
 im.paste(card,(round(540-card.width/2)+offset,round(y-card.height/2+29*(1-a))),m)
@cache(None)
def caption(who,t):
 lines=t.split('|');sz=65 if len(lines)>1 else 71
 w=min(886,round(max(ft(i,sz,812).getlength(i) for i in lines)+96))
 h=len(lines)*87+62
 a=blank((w,h));d=ImageDraw.Draw(a)
 rect(d,0,0,w-1,h-1,48,(20,13,43,231))
 for j,msg in enumerate(lines):text(d,w/2,h/2+(j-(len(lines)-1)/2)*88,msg,sz,yellow if who=='G' else white,w-73)
 return a
@cache(None)
def tag(t):
 f=ft(t,40,794);w=round(f.getlength(t)+70)
 a=blank((w,84));d=ImageDraw.Draw(a)
 rect(d,0,0,w-1,83,39,(20,13,43,202));text(d,w/2,40,t,40,white,795)
 return a
@cache(100)
def card(name,ar,sub=''):
 def t(x,y):return select(ar,x,y)
 wt=881
 h={'mail':354,'mama':223,'invite':259,'sent':127}[name]
 tile=blank((wt,h));d=ImageDraw.Draw(tile)
 rect(d,0,7,wt-1,h-9,55,(16,11,39,144))
 rect(d,0,0,wt-1,h-11,55,(255,253,253,251))
 x=wt-46 if ar else 46;anchor='r' if ar else 'l'
 def line(st,y,sz,col,w=1):
  text(d,x,y,st,sz,col,wt-94,w,anchor)
 if name=='mail':
  line(t('APPLICATION UPDATE    •    11:48 PM','تحديث طلب التوظيف     ١١:٤٨ م'),55,36,violet)
  line(t('Unfortunately, we’ve chosen','للأسف، قررنا اختيار'),132,51,dark)
  line(t('another candidate.','مرشّح آخر.'),201,51,dark)
  d.line((45,251,wt-47,251),'#e2dcec',3)
  if sub:line(sub,295,38,gray,0)
 if name=='mama':
  line(t('Mama','ماما'),62,48,violet)
  line(t('Any news, habibi?','في أخبار يا حبيبي؟'),146,57,dark)
  heart(d,69 if ar else wt-69,137,29)
 if name=='invite':
  line(t('Interview invitation','دعوة لمقابلة'),84,62,dark)
  line(t('Social Media Coordinator','منسّق تواصل اجتماعي'),163,44,gray)
  disk(d,79 if ar else wt-83,91,46,'#ccf8e7');tick(d,79 if ar else wt-83,92,22,green)
 if name=='sent':
  text(d,wt*.5,57,t('Application sent','تم إرسال الطلب'),49,green,wt-80)
 return tile
def dram(d,ar,y=1621):
 st=select(ar,'Dramatization.','مشهد تمثيلي')
 text(d,540,y+2,st,35,dark,850,1,'c',3);text(d,540,y,st,35,white,850)
DIALOGUE=[
 (183,226,'S','Sure. Why not?','أكيد... ليش لا؟'),
 (255,299,'G','Three wishes.|Make them count.','ثلاث أمنيات.|اختارها صح.'),
 (301,325,'S','A job.','وظيفة.'),
 (327,367,'G','I can’t make them|hire you.','ما أقدر أجبرهم|يوظّفونك.'),
 (368,400,'G','That’s their wish!','هذي أمنيتهم هم!'),
 (401,445,'G','“Responsible for|social media”?','«مسؤول عن|التواصل الاجتماعي»؟'),
 (446,490,'G','Habibi, what did|you actually do?','حبيبي، إيش سويت|بالضبط؟'),
 (491,535,'S','I made short videos|for a café workshop.','صوّرت مقاطع قصيرة|لورشة في مقهى.'),
 (536,576,'S','We filled every seat.','وكل المقاعد انحجزت!'),
 (793,840,'S','Mama…|I have an interview.','ماما...|عندي مقابلة.'),
 (841,870,'G','Two wishes left.','باقي لك أمنيتين.'),
 (871,900,'S','Keep them.|I’ve got this.','خلّهم لك.|أنا بكمّل.')]
def editor(im,f,ar):
 def t(x,y):return select(ar,x,y)
 u=f-577
 d=ImageDraw.Draw(im,'RGBA')
 logo(d,184,84)
 for i in range(3):
  r=410+i*163+u*.4;d.ellipse((540-r,960-r,540+r,960+r),outline=(185,157,255,75),width=3)
 # Floating phone close-up
 slide=round(169*(1-sm((u+2)/9)))
 y=296+slide
 rect(d,93,y+19,894,1350,88,(14,5,42,139))
 rect(d,93,y,894,1350,88,'#191531','#ba9fed',5)
 rect(d,112,y+20,856,1308,74,'#fcfaff')
 rect(d,447,y+42,186,30,15,'#191531')
 text(d,540,y+151,t('Compare CV with job','مقارنة السيرة بالوظيفة'),57,dark,756)
 rect(d,156,y+231,768,331,34,'#eae3ff')
 text(d,540,y+286,t('JOB POST','إعلان الوظيفة'),35,violet,711)
 text(d,540,y+387,t('Social Media Coordinator','منسّق تواصل اجتماعي'),55,dark,696)
 text(d,540,y+483,t('Short videos  •  Event promotion','مقاطع قصيرة وترويج للفعاليات'),41,blue,707)
 text(d,540,y+653,t('CV    /    EXPERIENCE','الخبرة في سيرتك'),40,violet,744)
 progress=sm((u-43)/8)
 if u<51:
  rect(d,156,y+722,768,334,33,'#fff0ef')
  for k,line in enumerate(t(['Responsible for','social media.'],['مسؤول عن','التواصل الاجتماعي.'])):
   text(d,540,y+831+k*101,line,61,dark,705)
   l=c((u-30-k*6)/6)
   if l>0:
    x=858 if ar else 222
    d.line((x,y+850+k*101,x+int((-636 if ar else 636)*l),y+850+k*101-l*38),pink,11)
  text(d,540,y+1187,t('Edit this section','عدّل هذا القسم'),51,violet,685)
 else:
  rect(d,156,y+722,768,370,33,'#def9ee')
  lines=t(['Created short videos','that helped fill every seat','at a café workshop.'],['صوّرت مقاطع قصيرة','ساعدت في حجز كل مقاعد','ورشة في مقهى.'])
  for k,line in enumerate(lines):
   a=sm((u-51-k*5+1)/4)
   if a>0:text(d,540,y+806+k*98+round((1-a)*19),line,56,green if k==0 else dark,716)
  text(d,540,y+1190,t('Use your own results.','اكتب نتائجك الفعلية.'),44,green,687)
 rect(d,417,y+1274,246,12,6,'#331957')
 if 47<=u<57:screen(im,'#ccb2ff',4,.319*gauss(u,51,2.8))
def end(im,f,ar):
 def t(x,y):return select(ar,x,y)
 d=ImageDraw.Draw(im,'RGBA')
 for i in range(6):
  r=524+i*59+1.23*(f-901)
  d.ellipse((540-r,908-r,540+r,908+r),outline=(199,183,255,60-i*7),width=3)
 logo(d,407,118)
 u=f-901
 for i in range(9):
  a=i*2.4+u*.0065;star(d,540+437*sin(a),872+688*cos(a),12+6*sin(i+u*.073),'#ffd27b')
 text(d,540,661,t('No lamp needed.','ما تحتاج مصباح سحري.'),56,yellow,884)
 text(d,540,865,t('Fix your CV.','عدّل سيرتك.'),115,white,892,1,'c',1)
 text(d,540,1024,t('Match the job.','طابقها مع الوظيفة.'),110,mint,891,1,'c',1)
 text(d,540,1212,t('Free plan available','تتوفر خطة مجانية'),51,white,773)
 yy=1351+round(24*(1-sm(u/7)))
 rect(d,171,yy-82,738,164,82,yellow)
 text(d,540,yy,'rolefora.com',83,dark,598)
 dram(d,ar,1578)
def layer(scene,f,ar,short=False):
 im=scene.copy()
 def t(x,y):return select(ar,x,y)
 if f<=72:
  if not short:
   paste(im,tag(t('DUBAI    /    MONTH 8','دبي، الشهر الثامن')),207,f+4,69-f)
  line=t('Thank you for the upd','شكراً على التحد')
  count=int(len(line)*(sm((f-16)/20)-sm((f-42)/9)))
  paste(im,card('mail',ar,(line[:count]+('' if ar else '|') if count else t('Reply…','ردّ...'))),1424,f-1,63-f)
 elif f<157:
  if f<109:paste(im,tag(t('FRIDAY   /   OUTSIDE DUBAI','الجمعة، خارج دبي')),215,f-73,108-f)
  if 102<=f<157:paste(im,card('mama',ar),350,f-102,156-f,round(6*sin(f*2)*gauss(f,106,4)))
 elif 577<=f<=696:editor(im,f,ar)
 elif 697<=f<=750:
  paste(im,tag(t('One role. One tailored CV.','لكل وظيفة سيرة مخصّصة')),222,f-697,750-f)
  if f>=721:paste(im,card('sent',ar),1468,f-721,750-f)
 elif 751<=f<=792:
  paste(im,tag(t('ONE WEEK LATER','بعد أسبوع')),221,f-751,792-f)
  paste(im,card('invite',ar),1412,f-751,792-f)
  dram(ImageDraw.Draw(im),ar)
 elif f>=901:end(im,f,ar)
 if short:
  cues=[(253,276,'G','Three wishes.','ثلاث أمنيات.'),(301,324,'S','A job.','وظيفة.'),(332,379,'G','I can’t make them|hire you.','ما أقدر أجبرهم|يوظّفونك.'),(402,443,'G','“Responsible for|social media”?','«مسؤول عن|التواصل الاجتماعي»؟')]
 else:cues=DIALOGUE
 for start,z,who,en,arab in cues:
  if start<=f<=z:
   paste(im,caption(who,t(en,arab)),1436 if 793<=f<=840 else 1461, f-start+1,z-f+1)
 if 793<=f<=840:dram(ImageDraw.Draw(im),ar)
 return im
shortmap=[*range(5,41),*range(161,185),*range(253,277),*range(301,325),*range(332,380),*range(402,444),*range(589,691),*range(901,961)]
assert len(shortmap)==360
if __name__=='__main__':
 import sys
 for f in map(int,sys.argv[1:]):
  im=base(f)
  for ar in [1,0]:
   pic=layer(im,f,ar)
   pic.resize((270,480),Image.Resampling.LANCZOS).save(f'proof/p{ar}_{f:04}.png')
