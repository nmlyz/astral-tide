#!/usr/bin/env python3
"""Astral Tide pilot: procedurally animated vertical short with synthesized score."""
import math, os, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS, DUR = 720, 1280, 24, 48
ROOT = os.path.dirname(os.path.abspath(__file__))
FONT = "/usr/share/fonts/truetype/noto/NotoSansDisplay-Black.ttf"
FONT2 = "/usr/share/fonts/truetype/noto/NotoSerifDisplay-Black.ttf"
rng = np.random.default_rng(1986)

def lerp(a, b, t): return tuple(int(a[i] + (b[i]-a[i])*t) for i in range(3))
def ease(t): return t*t*(3-2*t)

def nebula(top, mid, bot, blobs, seed):
    r = np.random.default_rng(seed)
    small = r.random((36, 20)).astype(np.float32)
    noise = np.array(Image.fromarray((small*255).astype(np.uint8)).resize((W+160, H+160), Image.BICUBIC), np.float32)/255
    small2 = r.random((90, 50)).astype(np.float32)
    noise2 = np.array(Image.fromarray((small2*255).astype(np.uint8)).resize((W+160, H+160), Image.BICUBIC), np.float32)/255
    y = np.linspace(0, 1, H+160)[:, None]
    img = np.zeros((H+160, W+160, 3), np.float32)
    for c in range(3):
        img[:, :, c] = np.where(y < .55, top[c]+(mid[c]-top[c])*(y/.55), mid[c]+(bot[c]-mid[c])*((y-.55)/.45))
    yy, xx = np.mgrid[0:H+160, 0:W+160]
    for (cx, cy, rad, col, amp) in blobs:
        d = np.exp(-(((xx-cx)**2+(yy-cy)**2)/(2*rad*rad))) * (0.45+0.75*noise) * amp
        for c in range(3): img[:, :, c] += d*col[c]
    img += (noise2[..., None]-.5)*22
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))

PALETTES = [
 ((8,6,48),(48,16,96),(10,40,80), [(240,300,300,(120,40,150),.8),(620,520,260,(0,120,160),.7),(430,900,340,(180,60,90),.45)]),
 ((26,4,54),(96,20,110),(16,60,90), [(180,260,280,(200,60,150),.75),(650,760,300,(0,170,190),.65),(420,1150,320,(240,140,60),.4)]),
 ((6,24,70),(20,90,130),(70,30,110), [(620,240,300,(80,200,220),.7),(150,700,300,(160,70,200),.6),(500,1180,300,(240,170,80),.45)]),
 ((4,30,44),(10,90,80),(44,16,90), [(360,420,340,(0,220,180),.55),(660,980,280,(190,80,220),.65),(120,1120,260,(240,190,80),.4)]),
 ((16,8,64),(80,30,130),(120,50,60), [(360,300,360,(230,120,80),.65),(120,900,300,(60,180,230),.6),(680,1050,280,(220,70,160),.55)]),
 ((6,10,60),(30,50,140),(90,20,100), [(200,350,320,(70,160,255),.7),(620,650,300,(230,80,180),.65),(380,1200,320,(0,210,190),.45)]),
 ((10,4,34),(70,14,70),(140,50,30), [(360,470,330,(255,140,50),.8),(120,1000,300,(120,50,200),.6),(660,1100,260,(0,190,210),.5)]),
 ((20,16,72),(130,60,120),(240,130,70), [(360,330,360,(255,180,90),.75),(140,760,300,(80,200,220),.55),(640,900,300,(220,80,170),.55)]),
]
BGS = [nebula(*p, 100+i) for i, p in enumerate(PALETTES)]
STARS = [(rng.random()*W, rng.random()*H, rng.random()*2.2+.6, rng.random()*6.28) for _ in range(260)]

def base(shot, t):
    dx = int(40 + 40*math.sin(t*.25+shot)); dy = int(40 + 40*math.cos(t*.2+shot*2))
    img = BGS[shot].crop((dx, dy, dx+W, dy+H)).convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    for x, y, s, ph in STARS:
        yy = (y + t*(4+s*4)) % H; a = int(110+120*abs(math.sin(t*1.7+ph)))
        d.ellipse([x-s, yy-s, x+s, yy+s], fill=(255,255,240,a))
        if s > 2.1:
            d.line([x-9, yy, x+9, yy], fill=(255,255,255,a//2), width=2)
            d.line([x, yy-9, x, yy+9], fill=(255,255,255,a//2), width=2)
    return img

def glow(img, cx, cy, r, col, alpha=150):
    ov = Image.new("RGBA", (W, H), (0,0,0,0)); d = ImageDraw.Draw(ov)
    d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=col+(alpha,))
    img.alpha_composite(ov.filter(ImageFilter.GaussianBlur(r*.55)))

def orb(img, cx, cy, r, col=(255,230,160), core=(255,255,245)):
    glow(img, cx, cy, r*2.6, col, 120)
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=core+(255,))
    d.ellipse([cx-r*.55, cy-r*.7, cx+r*.1, cy-r*.1], fill=(255,255,255,200))

def crystal(d, cx, cy, w, h, col, alpha=235):
    pts = [(cx, cy-h), (cx+w, cy-h*.25), (cx+w*.55, cy+h), (cx-w*.55, cy+h), (cx-w, cy-h*.25)]
    d.polygon(pts, fill=col+(alpha,), outline=(255,255,255,190))
    d.line([cx, cy-h, cx, cy+h], fill=(255,255,255,150), width=3)
    d.polygon([(cx, cy-h), (cx+w, cy-h*.25), (cx, cy+h)], fill=(255,255,255,55))

def ring_planet(img, cx, cy, r, t, body=(90,60,170), hi=(255,170,220)):
    glow(img, cx, cy, r*1.5, (150,80,220), 90)
    d = ImageDraw.Draw(img, "RGBA")
    # back ring
    for k, (rr, col, wd) in enumerate([(1.75,(255,190,90),10),(1.58,(120,230,255),7),(1.92,(255,120,210),6)]):
        box = [cx-r*rr, cy-r*rr*.34, cx+r*rr, cy+r*rr*.34]
        d.arc(box, 180, 360, fill=col+(230,), width=wd)
    d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=body+(255,))
    for i in range(9):
        yy = cy-r + (i+.5)*2*r/9; half = math.sqrt(max(0, r*r-(yy-cy)**2))
        col = lerp(hi, (40,30,120), i/8)
        d.line([cx-half, yy, cx+half, yy+math.sin(t+i)*3], fill=col+(105,), width=int(r/7))
    d.ellipse([cx-r, cy-r, cx+r, cy+r], outline=(255,235,255,220), width=4)
    d.arc([cx-r, cy-r, cx+r, cy+r], 110, 250, fill=(255,255,255,190), width=7)
    for rr, col, wd in [(1.75,(255,205,110),11),(1.58,(150,240,255),7),(1.92,(255,140,220),6)]:
        box = [cx-r*rr, cy-r*rr*.34, cx+r*rr, cy+r*rr*.34]
        d.arc(box, 0, 180, fill=col+(245,), width=wd)

def traveller(img, cx, base_y, h, t, staff=True, cloak=(16,90,105), trim=(255,190,80)):
    bob = math.sin(t*1.6)*h*.012; cy = base_y + bob
    d = ImageDraw.Draw(img, "RGBA"); u = h/100
    # flowing scarf
    wave = math.sin(t*2.2)*8*u
    d.polygon([(cx-8*u, cy-72*u),(cx-46*u, cy-62*u+wave),(cx-68*u, cy-40*u-wave),
               (cx-42*u, cy-42*u),(cx-56*u, cy-20*u+wave),(cx-18*u, cy-48*u)], fill=(232,84,140,235))
    # cloak with wavy hem
    hem = [(cx-38*u+ i*9.5*u, cy-2*u+math.sin(t*2.4+i*1.3)*3*u) for i in range(9)]
    d.polygon([(cx-17*u, cy-78*u),(cx+19*u, cy-78*u),(cx+36*u, cy-8*u)]+hem[::-1]+[(cx-36*u, cy-8*u)], fill=cloak+(255,))
    d.polygon([(cx, cy-78*u),(cx+19*u, cy-78*u),(cx+36*u, cy-8*u),(cx+8*u, cy-4*u)], fill=lerp(cloak,(210,245,255),.38)+(255,))
    d.line([(cx-17*u, cy-78*u),(cx-36*u, cy-8*u)], fill=(140,240,255,200), width=max(2,int(2*u)))
    d.line([(cx+19*u, cy-78*u),(cx+36*u, cy-8*u)], fill=trim+(220,), width=max(2,int(2*u)))
    # sash + pendant
    d.line([cx-20*u, cy-48*u, cx+22*u, cy-38*u], fill=trim+(255,), width=max(3,int(4*u)))
    crystal(d, cx, cy-58*u, 6*u, 9*u, (90,240,255))
    # hood + shadowed face
    d.polygon([(cx-24*u, cy-72*u),(cx-6*u, cy-102*u),(cx+14*u, cy-96*u),(cx+25*u, cy-70*u),(cx+12*u, cy-60*u),(cx-14*u, cy-60*u)], fill=lerp(cloak,(0,0,30),.25)+(255,))
    d.ellipse([cx-15*u, cy-90*u, cx+15*u, cy-62*u], fill=(18,10,38,255))
    d.arc([cx-17*u, cy-93*u, cx+17*u, cy-59*u], 180, 360, fill=trim+(255,), width=max(2,int(2.5*u)))
    for ex in (-6.5, 6.5):
        d.ellipse([cx+(ex-2.2)*u, cy-78*u, cx+(ex+2.2)*u, cy-74*u], fill=(255,205,90,255))
    # sleeve reaching to staff
    sx = cx+44*u
    d.polygon([(cx+14*u, cy-66*u),(sx, cy-52*u),(sx-4*u, cy-42*u),(cx+18*u, cy-48*u)], fill=cloak+(255,))
    if staff:
        top = cy-112*u
        d.line([sx, cy-4*u, sx, top], fill=(240,220,180,255), width=max(3,int(3*u)))
        d.arc([sx-17*u, top-17*u, sx+17*u, top+17*u], 300, 130, fill=(255,220,120,255), width=max(3,int(4*u)))
        orb(img, sx, top, 7*u, (255,200,90))
    return cy

def manta(img, cx, cy, s, t, rider=False):
    flap = math.sin(t*1.8)*.16*s
    d = ImageDraw.Draw(img, "RGBA")
    glow(img, cx, cy, s*1.15, (80,160,255), 70)
    d.polygon([(cx-s, cy-flap),(cx-s*.35, cy-s*.34),(cx+s*.35, cy-s*.34),(cx+s, cy-flap),
               (cx+s*.45, cy+s*.22),(cx, cy+s*.42),(cx-s*.45, cy+s*.22)], fill=(38,70,150,255))
    d.polygon([(cx, cy-s*.36),(cx+s*.5, cy+s*.05),(cx, cy+s*.42),(cx-s*.5, cy+s*.05)], fill=(74,140,210,255))
    for i in range(-3, 4):
        d.ellipse([cx+i*s*.16-5, cy+s*.08+abs(i)*4-5, cx+i*s*.16+5, cy+s*.08+abs(i)*4+5], fill=(255,220,140,230))
    # crystal horns + tail ribbons
    crystal(d, cx-s*.22, cy-s*.42, s*.07, s*.2, (150,240,255))
    crystal(d, cx+s*.22, cy-s*.42, s*.07, s*.2, (255,170,230))
    for k in range(3):
        pts = [(cx+(k-1)*s*.12+math.sin(t*2+j)*10, cy+s*.35+j*s*.16) for j in range(6)]
        d.line(pts, fill=[(255,150,210),(120,240,255),(255,210,110)][k]+(220,), width=6)
    d.ellipse([cx-s*.1, cy-s*.2, cx-s*.03, cy-s*.13], fill=(255,230,150,255))
    d.ellipse([cx+s*.03, cy-s*.2, cx+s*.1, cy-s*.13], fill=(255,230,150,255))
    if rider: traveller(img, cx, cy-s*.18, s*.72, t)

def sigil(img, cx, cy, r, t, col=(255,215,120)):
    glow(img, cx, cy, r*1.05, col, 80)
    d = ImageDraw.Draw(img, "RGBA")
    for rr, wd in [(r,6),(r*.82,3),(r*.58,4)]:
        d.ellipse([cx-rr, cy-rr, cx+rr, cy+rr], outline=col+(235,), width=wd)
    for i in range(12):
        a = t*.35 + i*math.pi/6
        x1, y1 = cx+math.cos(a)*r*.82, cy+math.sin(a)*r*.82
        x2, y2 = cx+math.cos(a)*r, cy+math.sin(a)*r
        d.line([x1,y1,x2,y2], fill=col+(235,), width=5)
        d.ellipse([x2-6,y2-6,x2+6,y2+6], fill=(255,255,255,240))
    pts = [(cx+math.cos(t*-.25+i*2*math.pi/5-math.pi/2)*r*.58,
            cy+math.sin(t*-.25+i*2*math.pi/5-math.pi/2)*r*.58) for i in range(5)]
    order = [0,2,4,1,3,0]; d.line([pts[i] for i in order], fill=(150,240,255,230), width=4)

def island(d, cx, cy, w, t, col=(34,70,80)):
    bob = math.sin(t*1.1+cx)*7
    d.polygon([(cx-w,cy+bob),(cx+w,cy+bob),(cx+w*.45,cy+w*.55+bob),(cx,cy+w*1.05+bob),(cx-w*.5,cy+w*.5+bob)], fill=col+(255,))
    d.ellipse([cx-w,cy-18+bob,cx+w,cy+20+bob], fill=(70,190,160,255))
    d.line([cx-w,cy+bob,cx+w,cy+bob], fill=(190,255,220,220), width=4)

def particles(img, t, n=42, col=(255,225,160)):
    d = ImageDraw.Draw(img, "RGBA"); r = np.random.default_rng(7)
    for i in range(n):
        x = (r.random()*W + math.sin(t+i)*18) % W
        y = H - ((r.random()*H + t*(36+i%5*9)) % H)
        s = 2+(i%4); a = 120+100*abs(math.sin(t*2+i))
        d.ellipse([x-s,y-s,x+s,y+s], fill=col+(int(a),))

def chrome_text(img, text, cy, size, spacing=6):
    font = ImageFont.truetype(FONT, size)
    widths = [ImageDraw.Draw(img).textlength(c, font=font)+spacing for c in text]
    total = sum(widths)-spacing; x = (W-total)/2
    mask = Image.new("L", (W,H), 0); md = ImageDraw.Draw(mask)
    for c, w in zip(text, widths):
        md.text((x, cy), c, font=font, fill=255, stroke_width=3, stroke_fill=255); x += w
    grad = np.zeros((H,W,3), np.uint8)
    stops = [(255,255,255),(170,230,255),(70,90,200),(255,190,240),(255,230,150)]
    for yy in range(H):
        f = ((yy-cy)/max(1,size)) % 1.0; pos = f*(len(stops)-1); i = min(len(stops)-2,int(pos))
        grad[yy,:] = lerp(stops[i], stops[i+1], pos-i)
    shadow = Image.new("RGBA",(W,H),(0,0,0,0)); sd = ImageDraw.Draw(shadow)
    sd.bitmap((5,6), mask, fill=(10,0,40,220))
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(4)))
    img.paste(Image.fromarray(grad).convert("RGBA"), (0,0), mask)

def caption(img, text, cy, size=34, col=(255,240,210)):
    font = ImageFont.truetype(FONT, size); d = ImageDraw.Draw(img,"RGBA")
    w = d.textlength(text, font=font)
    d.rounded_rectangle([(W-w)/2-24, cy-10, (W+w)/2+24, cy+size+16], 18, fill=(8,6,40,150))
    d.text(((W-w)/2, cy), text, font=font, fill=col+(255,))

def cliff(d, y=1010):
    d.polygon([(0,H),(0,y+90),(180,y),(430,y+55),(720,y-30),(720,H)], fill=(16,24,58,255))
    d.line([(0,y+90),(180,y),(430,y+55),(720,y-30)], fill=(140,240,255,220), width=5)
    for x, s in [(90,90),(610,120),(520,70)]:
        crystal(d, x, y+40, s*.28, s, (110,220,255), 220)

def shot(n, lt, t):
    img = base(n, t); d = ImageDraw.Draw(img,"RGBA")
    if n == 0:
        ring_planet(img, 360, 505, 190, t)
        for x,y,s,c in [(95,760,60,(255,150,220)),(625,700,80,(120,240,255)),(560,860,45,(255,210,110))]:
            crystal(d,x,y+math.sin(t+x)*8,s*.35,s,c)
        cliff(d, 980); traveller(img, 300, 1085, 430, t)
        chrome_text(img, "ASTRAL", 52, 92); chrome_text(img, "TIDE", 148, 92)
    elif n == 1:
        sigil(img, 360, 500, 300, t, (255,170,220))
        # giant hooded portrait
        d.polygon([(105,1180),(150,520),(250,230),(470,230),(575,520),(620,1180)], fill=(14,80,96,255))
        d.polygon([(360,205),(575,520),(620,1180),(430,1180)], fill=(52,130,140,255))
        d.ellipse([205,300,515,720], fill=(22,12,48,255))
        d.arc([190,285,530,735],180,360,fill=(255,195,90,255),width=10)
        # nebula hair strands
        for i in range(9):
            x = [238,262,286,434,458,482,250,470][i%8]; pts=[(x+math.sin(t*1.6+i+j)*10, 470+j*62) for j in range(7)]
            d.line(pts, fill=[(255,130,210),(110,230,255),(255,215,130)][i%3]+(190,), width=7)
        for ex in (292,428):
            glow(img,ex,520,42,(255,190,80),150); d.ellipse([ex-24,506,ex+24,534],fill=(255,214,110,255))
            d.ellipse([ex-8,510,ex+8,530],fill=(70,30,10,255))
        d.arc([320,590,400,650],15,165,fill=(255,180,190,255),width=7)
        for i in range(26):
            x,y = 230+(i*47)%270, 350+(i*83)%330
            d.ellipse([x-3,y-3,x+3,y+3],fill=(255,255,230,220))
        crystal(d,360,880,42,66,(110,240,255))
        caption(img,"SERA, THE STAR-WALKER",1120,36)
    elif n == 2:
        orb(img,590,230,86,(255,220,150))
        ring_planet(img,130,300,78,t,(60,150,190),(190,255,240))
        for cx,cy,w in [(150,620,150),(560,760,180),(330,980,210)]:
            island(d,cx,cy,w,t)
            for k in range(-2,3):
                x=cx+k*w*.28; pts=[(x+math.sin(t*3+j+k)*5,cy+20+j*34) for j in range(6)]
                d.line(pts,fill=(150,240,255,170),width=5)
            crystal(d,cx-w*.45,cy-55,26,72,(255,160,225))
            crystal(d,cx+w*.5,cy-42,20,54,(120,240,255))
        # bridge of light + traveller
        pts=[(60+i*60,690+math.sin(i*.8)*42-i*8) for i in range(11)]
        d.line(pts,fill=(255,225,150,255),width=9); d.line(pts,fill=(255,255,255,255),width=3)
        traveller(img,360,700,250,t)
        caption(img,"THE FLOATING REACHES",108,38)
    elif n == 3:
        sigil(img,360,470,285,t)
        for x,y,s,c in [(90,900,190,(90,240,200)),(190,1010,240,(150,120,255)),(540,990,260,(255,150,220)),(650,860,170,(110,220,255)),(360,1120,150,(255,210,110))]:
            crystal(d,x,y+math.sin(t*1.4+x)*6,s*.3,s,c,225)
        traveller(img,360,1010,390,t)
        orb(img,360,470,34,(255,220,130))
        caption(img,"SHE OPENS THE SIGIL GATE",1120,34)
    elif n == 4:
        # chrome pyramid temple
        glow(img,360,430,330,(255,160,90),90)
        d.polygon([(360,170),(640,760),(80,760)],fill=(70,60,140,255))
        d.polygon([(360,170),(640,760),(360,760)],fill=(128,110,200,255))
        for i in range(6):
            y=270+i*82; half=(y-170)*.475
            d.line([360-half,y,360+half,y],fill=[(255,210,120),(140,240,255),(255,150,220)][i%3]+(230,),width=6)
        sigil(img,360,430,128,t,(255,230,160))
        for i in range(7):
            y=790+i*58; w=150+i*34
            d.rectangle([360-w,y,360+w,y+30],fill=lerp((40,40,110),(150,80,160),i/6)+(255,),outline=(255,220,160,200),width=3)
        traveller(img,360,1015,300,t)
        caption(img,"THE CHROME TEMPLE",92,40)
    elif n == 5:
        for i in range(5):
            pts=[(-40+j*80,300+i*150+math.sin(j*.9+t*1.5+i)*36) for j in range(11)]
            d.line(pts,fill=[(255,140,220),(110,230,255),(255,215,130),(150,255,200),(190,150,255)][i]+(150,),width=16)
        ring_planet(img,610,210,92,t,(150,70,190),(255,190,230))
        manta(img,360,620+math.sin(t*1.8)*16,300,t,rider=True)
        caption(img,"A RIDE ON THE STAR-MANTA",104,34)
    elif n == 6:
        # eclipse climax
        glow(img,360,470,360,(255,140,60),130)
        for i in range(24):
            a=t*.25+i*math.pi/12; r1=215; r2=300+45*math.sin(t*2+i)
            d.line([360+math.cos(a)*r1,470+math.sin(a)*r1,360+math.cos(a)*r2,470+math.sin(a)*r2],
                   fill=[(255,190,90),(255,120,190),(130,230,255)][i%3]+(235,),width=9)
        d.ellipse([150,260,570,680],fill=(5,4,24,255),outline=(255,235,190,255),width=8)
        sigil(img,360,470,150,-t,(255,225,160))
        orb(img,360,470,30,(255,240,190))
        manta(img,360,1010+math.sin(t*1.8)*12,255,t,rider=True)
        caption(img,"THE DARK SUN BREAKS",100,40)
    else:
        ring_planet(img,360,445,175,t,(120,70,180),(255,205,170))
        manta(img,520,690+math.sin(t*1.8)*10,150,t)
        cliff(d,960); traveller(img,275,1065,450,t,cloak=(24,105,110))
        chrome_text(img,"ASTRAL TIDE",58,74)
        caption(img,"EPISODE ONE",1128,42,(255,235,190))
    particles(img,t)
    # vignette
    v = Image.new("RGBA",(W,H),(0,0,0,0)); vd=ImageDraw.Draw(v)
    vd.ellipse([-260,-420,W+260,H+420],outline=(0,0,20,150),width=180)
    img.alpha_composite(v.filter(ImageFilter.GaussianBlur(90)))
    return img.convert("RGB")

def make_audio(path):
    sr=44100; n=sr*DUR; tt=np.arange(n)/sr; out=np.zeros((n,2))
    chords=[[146.83,220,293.66,369.99,440],[123.47,185,246.94,311.13,370],
            [98,196,246.94,293.66,392],[110,220,277.18,329.63,440]]*2
    for ci,ch in enumerate(chords):
        seg=slice(ci*6*sr,(ci+1)*6*sr); lt=tt[seg]-ci*6
        env=np.minimum(1,lt/1.6)*np.minimum(1,(6-lt)/1.6)
        for fi,f in enumerate(ch):
            tone=np.sin(2*np.pi*f*lt+fi)+.35*np.sin(4*np.pi*f*lt)
            out[seg,0]+=tone*env*.055; out[seg,1]+=np.sin(2*np.pi*f*lt+fi+.4)*env*.055
        out[seg]+= (np.sin(2*np.pi*ch[0]/2*lt)*env*.09)[:,None]
    scale=[293.66,369.99,440,587.33,739.99,880,1174.66]
    notes=[0,2,4,3,5,4,2,1,0,2,4,6,5,4,3,2]*3
    for i,ni in enumerate(notes):
        start=int((.5+i*.98)*sr); ln=int(1.5*sr); lt=np.arange(ln)/sr
        env=np.exp(-lt*2.6)*(1-np.exp(-lt*60)); f=scale[ni]
        tone=(np.sin(2*np.pi*f*lt)+.4*np.sin(4*np.pi*f*lt)+.15*np.sin(6*np.pi*f*lt))*env*.16
        end=min(n,start+ln); out[start:end,0]+=tone[:end-start]*.8; out[start:end,1]+=tone[:end-start]
    out*=np.minimum(1,tt/1.2)[:,None]*np.minimum(1,(DUR-tt)/2.5)[:,None]
    out=np.clip(out/np.max(np.abs(out))*.82,-1,1)
    with wave.open(path,"wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((out*32767).astype(np.int16).tobytes())

def main():
    wav=os.path.join(ROOT,"score.wav"); make_audio(wav)
    cmd=["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}",
         "-r",str(FPS),"-i","-","-i",wav,"-c:v","libx264","-pix_fmt","yuv420p",
         "-crf","19","-preset","medium","-c:a","aac","-b:a","160k","-shortest",
         "-movflags","+faststart",os.path.join(ROOT,"video.mp4")]
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    for frame in range(FPS*DUR):
        t=frame/FPS; n=min(7,int(t//6)); lt=t-n*6
        img=shot(n,lt,t)
        # gentle crossfade at shot boundaries
        if lt>5.72 and n<7:
            nxt=shot(n+1,lt-6,t); img=Image.blend(img,nxt,ease((lt-5.72)/.28))
        p.stdin.write(img.tobytes())
        if frame%240==0: print(frame//FPS,"s",flush=True)
    p.stdin.close(); p.wait()
    os.remove(wav)
    print(os.path.join(ROOT,"video.mp4"))

if __name__=="__main__": main()
