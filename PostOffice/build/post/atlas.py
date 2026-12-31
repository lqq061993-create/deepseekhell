"""Generate a shared postal atlas. Pillow and numpy, Windows CJK fonts."""
from pathlib import Path
import json,sys,os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageColor
root=Path(__file__).resolve().parents[2]
cache=Path(sys.argv[1])
art=root/'Art'/'WhaleBayPost'
art.mkdir(parents=True, exist_ok=True)
cache.mkdir(parents=True,exist_ok=True)
size=2048
base,emit,mask,norm,ctrl=[Image.new('RGBA',(size,size),c) for c in ['#e4ddc9','#000000',(0,255,0,46),(128,128,255,255),(0,0,0,255)]]
for im,suffix in [(base,''),(norm,'_normal')]:
    im.paste(Image.open(cache/('texture_pbr_20260108'+suffix+'.jpeg')).convert('RGBA').resize((1408,1408),Image.Resampling.LANCZOS),(0,0))
rects={}
pal=dict(white='eeeee4',shell='d0d6d4',metal='95acae',steel='4b6469',ink='122b34',green='006746',pine='003d36',jade='068462',mint='68d9b7',gold='d5a561',brass='936139',cream='fff1ce',warm='ffcf80',led='d7fffc',wood='b47545',wood2='89502e',dark='142326',asphalt='465058',kerb='89989a',red='cf422d',rust='ff8349',grass='527142',leaf='739842',lime='a7ba51',tree='255d47',olive='366f49',bark='534632',panel='224f68',blue='327d91',screen='0a4b50',yellow='f7bb36',tile='babcb3',stone='c9c7bb',roof='a4b1b4',slate='2d3d43',glass='265664',aqua='79acae',strip='ffeead',amber='eea463',mist='97d5cd')
rng=np.random.default_rng(220)
for i,(k,c) in enumerate(pal.items()):
    x=1412+126*(i%5);y=4+124*(i//5)
    rects[k]=(x+9,y+9,x+110,y+110)
    col=np.array(ImageColor.getrgb('#'+c))
    amount=3 if k in ('stone','grass','asphalt','tile','roof','wood','wood2') else .65
    noise=rng.normal(0,amount,(120,120,1))
    if k.startswith('wood'):noise+=rng.normal(0,4,(120,1,1))
    base.paste(Image.fromarray(np.clip(col+noise,0,255).astype('uint8')),(x,y))
    if k in ('warm','led','strip','mint','amber'):emit.paste('#'+c,(x,y,x+120,y+120))
    if k in ('gold','metal','steel','brass','panel','green','jade','glass'):
        mask.paste((80,255,0,116),(x,y,x+120,y+120))
def pane(k,x,y,w,h,col,light=False):
    rects[k]=(x+3,y+3,x+w-4,y+h-4)
    img=Image.new('RGB',(w,h),col)
    d=ImageDraw.Draw(img)
    if k.startswith('gl'):
        col=np.array(ImageColor.getrgb(col))
        for j in range(h):
            c=tuple(np.clip(col*(1.14-.54*j/h)+np.sin(j/36)*3,0,255).astype(int))
            d.line((0,j,w,j),c)
        for j in range(0,w,32):
            d.rectangle((j,h*.54+rng.integers(-22,22),j+31,h),fill='#214351' if j%96 else '#284c5a')
        d.rectangle((0,h*.72,w,h*.74),'#1b3541')
        d.rectangle((0,0,w,18),'#223e49')
        for a in range(0,w,90):
            d.polygon([(a,20),(a+28,20),(a+15,27),(a-13,27)],'#fdd9a2' if light else '#98bbc4')
        if light:
            d.rectangle((8,37,w-9,h*.7),'#967055')
            for j in range(40,int(h*.68),7):d.line((9,j,w-10,j),'#c49d75',2)
            ImageDraw.Draw(emit).rectangle((x+9,y+37,x+w-10,y+h*.7),'#ab6e35')
        for j in (w//2,):d.rectangle((j-2,0,j+2,h),'#17333b')
        mask.paste((63,255,0,132),(x,y,x+w,y+h))
    elif k=='pv':
        for j in range(0,w,19):d.line((j,0,j,h),'#4d7992',1)
        for j in range(0,h,34):d.line((0,j,w,j),'#6c8b98',2)
        d.rectangle((0,0,w-1,h-1),outline='#a2b8be',width=5)
    elif k=='pave':
        for j in range(0,h,24):
            for i in range(-24 if j%48 else 0,w,48):
                c=int(rng.integers(178,199))
                d.rectangle((i,j,i+46,j+22),(c+3,c+3,c-3))
    elif k=='door':
        for j in range(0,h,12):d.line((0,j,w,j),'#75868d',2)
        for i in range(10,w-15,48): d.rounded_rectangle((i,h*.41,i+37,h*.51),5,'#1a303c',outline='#f0f1de',width=2)
    base.paste(img,(x,y))
pane('gl1',1412,1000,300,200,'#5a8896')
pane('gl2',1732,1000,300,200,'#467e91')
pane('gl3',1412,1204,300,200,'#386271',True)
pane('pv',1732,1204,300,200,'#1e435b')
pane('pave',1412,1412,288,288,'#959792')
pane('door',1732,1412,300,288,'#9cabae')
def txt(d,box,s,fg,font='msyhbd.ttc'):
    x,y,w,h=box
    face=ImageFont.truetype(str(Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'/font),160)
    a,b,c,e=face.getbbox(s)
    stamp=Image.new('L',(c-a+4,e-b+4));ImageDraw.Draw(stamp).text((2-a,2-b),s,255,font=face)
    d.bitmap((x,y),stamp.resize((w,h),Image.Resampling.LANCZOS),fill=fg)
def wing(d,x,y,w,h,fg):
    for ps in [[(0,.15),(.59,.15),(.69,0),(1,0),(.49,.94),(.29,.94),(.7,.19),(.65,.19),(.54,.38),(.08,.38)],[(.105,.47),(.49,.47),(.36,.69),(.18,.69)],[(.61,.87),(.96,.23),(.98,.61),(.78,.61),(.63,.92)]]:
        d.polygon([(x+a*w,y+b*h) for a,b in ps],fg)
def sign(k,x,y,w,h,parts,bg='#006447',fg='#fff6da',logo=False):
    rects[k]=(x+1,y+1,x+w-2,y+h-2)
    for im,color,back in [(base,fg,bg),(emit,'#f8ddad' if fg!='#006447' else '#000000','#000000')]:
        d=ImageDraw.Draw(im)
        d.rectangle((x,y,x+w-1,y+h-1),back)
        if logo:wing(d,x+20,y+24,202,112,color)
        for text,l,t,a,b in parts:txt(d,(x+l,y+t,a,b),text,color)
sign('china',0,1416,1380,162,[('中国邮政',254,18,532,124),('CHINA POST',844,51,505,64)],logo=True)
sign('center',0,1590,1380,111,[('鲸 湾 邮 政 中 心',38,15,685,81),('WHALE BAY POST',781,34,547,44)],'#003d36')
for i,(s,en) in enumerate([('寄递服务','MAILING'),('综合业务','SERVICE'),('自助取件','24H  PICKUP'),('集邮文创','PHILATELY'),('邮件处理中心','SORTING  HALL'),('邮车通道','POSTAL  FLEET')]):
    sign('sign'+str(i),i*340,1710,332,108,[(s,25,12,280,53),(en,44,76,244,20)])
for i in range(8):
    sign('n%d'%i,i*119,1832,108,90,[(str(i+1).zfill(2),14,13,80,63)],'#103c3a')
sign('ems',960,1832,505,100,[('EMS',18,13,178,74),('特快专递',213,24,269,51)],'#143955','#ffdb91')
sign('post',1480,1832,550,100,[('24h  自助邮局',21,15,510,67)])
sign('way',0,1944,912,96,[('营业大厅    /    POSTAL  HALL',15,15,878,66)],'#003d36')
sign('smart',932,1944,1098,96,[('智慧邮局    /    SMART POST',24,13,1050,70)])
(cache/'atlas.json').write_text(json.dumps(rects))
for name,img in [('BaseColor',base),('Emissive',emit),('MaskMap',mask),('Normal',norm),('ControlMask',ctrl)]:
    for suffix,res in [('',2048),('_LOD1',512),('_LOD2',512)]:
        img.resize((res,res),Image.Resampling.LANCZOS).save(art/('WhaleBayPost'+suffix+'_'+name+'.png'))
