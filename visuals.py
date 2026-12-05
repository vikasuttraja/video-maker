import sys, os, math, random, subprocess
from PIL import Image, ImageDraw, ImageFont
W,H,FPS=1080,1920,30
FB=next(p for p in ["/usr/share/fonts/truetype/freefont/FreeSansBold.ttf","/usr/share/fonts/freefont-ttf/FreeSansBold.ttf"] if os.path.exists(p))
def F(s): return ImageFont.truetype(FB,s,layout_engine=ImageFont.Layout.RAQM)
BG1=(10,16,36); BG2=(20,30,66)
ACC=(255,184,0); TEAL=(0,214,190); RED=(255,82,82); GRN=(60,220,120); WHITE=(240,244,255); GREY=(150,160,190)
SC=[];TOTAL=1
def set_scenes(sc):
    global SC,TOTAL
    SC=sc;TOTAL=sum(x[0] for x in sc)
bg=Image.new("RGB",(W,H))
g=Image.linear_gradient("L").resize((W,H))
bg=Image.composite(Image.new("RGB",(W,H),BG2),Image.new("RGB",(W,H),BG1),g.transpose(Image.FLIP_TOP_BOTTOM))
def lerp(a,b,t): return tuple(int(a[i]+(b[i]-a[i])*t) for i in range(3))
def ease(x): x=max(0,min(1,x)); return 1-(1-x)**3
def wrap(d,txt,font,maxw):
    lines=[];cur=""
    for w in txt.split(" "):
        t=(cur+" "+w).strip()
        if d.textlength(t,font=font)<=maxw: cur=t
        else: lines.append(cur);cur=w
    lines.append(cur);return lines
def text_block(d,txt,font,y,color,alpha,maxw=940,lh=1.25):
    c=lerp(BG2,color,alpha)
    for ln in wrap(d,txt,font,maxw):
        w=d.textlength(ln,font=font); d.text(((W-w)/2,y),ln,font=font,fill=c); y+=int(font.size*lh)
    return y
def padlock(d,cx,cy,s,col,opened=False):
    bw,bh=int(360*s),int(290*s); sw=int(46*s)
    top=cy-bh//2
    sh=int(300*s)
    if opened:
        d.arc((cx-sh//2+int(60*s),top-sh//2-int(70*s),cx+sh//2+int(60*s),top+sh//2-int(70*s)),180,360,fill=col,width=sw)
    else:
        d.arc((cx-sh//2,top-sh//2-int(20*s),cx+sh//2,top+sh//2-int(20*s)),180,360,fill=col,width=sw)
        d.line((cx-sh//2+sw//2,top-int(20*s),cx-sh//2+sw//2,top+int(10*s)),fill=col,width=sw)
        d.line((cx+sh//2-sw//2,top-int(20*s),cx+sh//2-sw//2,top+int(10*s)),fill=col,width=sw)
    d.rounded_rectangle((cx-bw//2,top,cx+bw//2,top+bh),radius=int(40*s),fill=col)
    d.ellipse((cx-int(34*s),cy-int(34*s),cx+int(34*s),cy+int(34*s)),fill=BG1)
    d.rectangle((cx-int(14*s),cy,cx+int(14*s),cy+int(95*s)),fill=BG1)
def chart_pts(seed,n=40,down=True):
    r=random.Random(seed);y=0.25;pts=[]
    for i in range(n):
        y+= (0.018 if down else -0.018)+r.uniform(-0.035,0.035); y=max(0.05,min(0.95,y)); pts.append(y)
    return pts
def chart(d,t,seed,x0=90,y0=420,w=900,h=620,col=RED):
    d.rounded_rectangle((x0-30,y0-30,x0+w+30,y0+h+30),radius=36,fill=(14,22,50),outline=(40,55,100),width=3)
    for i in range(1,5): d.line((x0,y0+h*i/5,x0+w,y0+h*i/5),fill=(32,44,84),width=2)
    pts=chart_pts(seed);k=int(len(pts)*ease(t/3.0))+1
    xy=[(x0+w*i/(len(pts)-1),y0+h*p) for i,p in enumerate(pts[:k])]
    if len(xy)>1: d.line(xy,fill=col,width=10,joint="curve")
    if xy: x,y=xy[-1]; d.ellipse((x-16,y-16,x+16,y+16),fill=col)
    d.ellipse((x0+10,y0+10,x0+90,y0+90),fill=(247,147,26)); f=F(34); d.text((x0+50-d.textlength("BTC",font=f)/2,y0+34),"BTC",font=f,fill=(255,255,255))
def v_hook(d,t): chart(d,t,7)
def v_lock(d,t):
    r=random.Random(3);f=F(46)
    for i in range(46):
        x=r.randint(40,1000);sp=r.uniform(60,180);y0=r.randint(0,1000);ch="01"[r.randint(0,1)]
        y=300+((y0+sp*t)%820); d.text((x,y),ch,font=f,fill=lerp(BG2,TEAL,0.35))
    s=0.95+0.03*math.sin(t*3); padlock(d,540,760,s,ACC)
def v_warn(d,t):
    p=1+0.04*math.sin(t*5);cx,cy=540,640;r=int(300*p)
    d.polygon([(cx,cy-r),(cx-int(r*0.95),cy+int(r*0.62)),(cx+int(r*0.95),cy+int(r*0.62))],fill=RED)
    f=F(300);d.text((cx-d.textlength("!",font=f)/2,cy-130),"!",font=f,fill=WHITE)
    for i,l in enumerate(["US","G7","EU"]):
        a=ease((t-0.6*i-0.4)/0.5);x=190+i*350;ff=F(70)
        d.rounded_rectangle((x-120,1010,x+120,1110),radius=50,fill=lerp(BG2,(40,60,120),a),outline=lerp(BG2,TEAL,a),width=4)
        d.text((x-d.textlength(l,font=ff)/2,1022),l,font=ff,fill=lerp(BG2,WHITE,a))
def ellipse_pts(cx,cy,a,b,rot,n=90,ph=0):
    pts=[]
    for i in range(n+1):
        th=2*math.pi*i/n+ph;x=a*math.cos(th);y=b*math.sin(th)
        pts.append((cx+x*math.cos(rot)-y*math.sin(rot),cy+x*math.sin(rot)+y*math.cos(rot)))
    return pts
def v_quantum(d,t):
    cx,cy=540,720
    for k in range(3):
        rot=k*math.pi/3+t*0.5;d.line(ellipse_pts(cx,cy,330,120,rot),fill=TEAL,width=6)
        ex,ey=ellipse_pts(cx,cy,330,120,rot,n=1,ph=t*2.2+k*2)[0]
        d.ellipse((ex-22,ey-22,ex+22,ey+22),fill=ACC)
    d.ellipse((cx-60,cy-60,cx+60,cy+60),fill=WHITE);f=F(80);d.text((cx-d.textlength("Q",font=f)/2,cy-48),"Q",font=f,fill=BG1)
    a=ease((t-4)/1.0)
    if a>0: padlock(d,540,1090,0.28,lerp(BG2,RED,a),opened=True)
def v_chart(d,t):
    chart(d,t,11); a=ease((t-3)/0.8)
    f=F(64);s="encryption = trust";c=lerp((14,22,50),TEAL,a);d.text((540-d.textlength(s,font=f)/2,1090),s,font=f,fill=c)
def v_real(d,t):
    cx,cy=540,700;a=ease(t/1.2);r=260
    d.ellipse((cx-r,cy-r,cx+r,cy+r),fill=lerp(BG2,(20,90,60),a),outline=lerp(BG2,GRN,a),width=14)
    p=ease((t-0.8)/1.0)
    pts=[(cx-110,cy+10),(cx-30,cy+95),(cx+120,cy-90)]
    seg=[pts[0],pts[1]] if p<0.5 else pts
    if p>0:
        if p<0.5: q=p/0.5;e=(pts[0][0]+(pts[1][0]-pts[0][0])*q,pts[0][1]+(pts[1][1]-pts[0][1])*q);d.line([pts[0],e],fill=WHITE,width=34)
        else:
            q=(p-0.5)/0.5;e=(pts[1][0]+(pts[2][0]-pts[1][0])*q,pts[1][1]+(pts[2][1]-pts[1][1])*q);d.line([pts[0],pts[1],e],fill=WHITE,width=34,joint="curve")
    f=F(84);s="NOT YET";b=ease((t-2)/0.6);d.text((540-d.textlength(s,font=f)/2,1040),s,font=f,fill=lerp(BG2,GRN,b))
def v_outro(d,t):
    cx,cy=540,690;a=ease(t/1.0);s=1+0.02*math.sin(t*3)
    pts=[(cx,cy-300*s),(cx+260*s,cy-210*s),(cx+260*s,cy+40*s),(cx,cy+320*s),(cx-260*s,cy+40*s),(cx-260*s,cy-210*s)]
    d.polygon(pts,fill=lerp(BG2,TEAL,a));padlock(d,cx,cy-10,0.38,BG1)
    f=F(54);s2="#bitcoin  #btc  #ai  #techstocks";b=ease((t-2)/1)
    d.text((540-d.textlength(s2,font=f)/2,1090),s2,font=f,fill=lerp(BG2,ACC,b))
VIS=dict(hook=v_hook,lock=v_lock,warn=v_warn,quantum=v_quantum,chart=v_chart,real=v_real,outro=v_outro)
def frame(si,t,gt):
    secs,hi,en,kind=SC[si];im=bg.copy();d=ImageDraw.Draw(im)
    f=F(44);tag="MARKET WATCH  |  मार्केट वॉच";d.text((540-d.textlength(tag,font=f)/2,110),tag,font=f,fill=GREY)
    d.rounded_rectangle((90,190,990,200),radius=5,fill=(30,42,80));d.rounded_rectangle((90,190,90+900*gt/TOTAL,200),radius=5,fill=ACC)
    VIS[kind](d,t)
    a=ease((t-0.3)/0.6);y=text_block(d,hi,F(64),1200,WHITE,a,maxw=1000)
    a2=ease((t-0.9)/0.6);text_block(d,en,F(52),y+30,ACC,a2)
    ff=F(32)
    for k,s in enumerate(["Educational only • Not investment advice","शैक्षिक जानकारी • निवेश सलाह नहीं"]):
        d.text((540-d.textlength(s,font=ff)/2,1775+k*46),s,font=ff,fill=GREY)
    fade=min(1,t/0.3,(secs-t)/0.3)
    if fade<1: im=Image.blend(Image.new("RGB",(W,H),(0,0,0)),im,max(0,fade))
    return im
def render_scene(si):
    secs=SC[si][0];start=sum(s[0] for s in SC[:si]);n=round(secs*FPS)
    out=f"s{si}.mp4";tmp=f"tmp_s{si}.mp4"
    p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-crf","18","-preset","veryfast","-pix_fmt","yuv420p","-r",str(FPS),tmp],stdin=subprocess.PIPE)
    for i in range(n):
        t=i/FPS;p.stdin.write(frame(si,t,start+t).tobytes())
    p.stdin.close()
    if p.wait()==0: os.replace(tmp,out)
