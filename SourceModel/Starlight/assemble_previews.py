from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,math
root=Path('.');doc=root/'revised/Docs/Starlight';diag=root/'diagnostics';orb=root/'orbit'
sans='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
bold='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def font(n,b=False):return ImageFont.truetype(bold if b else sans,n,index=2)
def board(title,subtitle,rows,cols,size=460,labels=None,rows_labels=None,dest='Starlight-Faces.jpg'):
    gutter=10;left=80 if rows_labels else 16;header=92;top=header+45;footer=45
    W=left+len(cols)*(size+gutter)+12;H=top+len(rows)*(size+gutter)+footer
    im=Image.new('RGB',(W,H),'#f3f4fb');d=ImageDraw.Draw(im);d.rectangle((0,0,W,header-4),fill='#302953')
    d.text((24,12),title,fill='white',font=font(32,True));d.text((25,55),subtitle,fill='#d5d0ef',font=font(19))
    for j,c in enumerate(cols):
        x=left+j*(size+gutter);d.text((x+size/2,header+4),c,fill='#423b66',font=font(24,True),anchor='mt')
    for i,row in enumerate(rows):
        if rows_labels:d.text((left/2,top+i*(size+gutter)+size/2),rows_labels[i],font=font(17,True),fill='#423b66',anchor='mm')
        for j,path in enumerate(row):
            src=Image.open(path).convert('RGB');src.thumbnail((size,size),Image.Resampling.LANCZOS)
            x=left+j*(size+gutter);y=top+i*(size+gutter);im.paste(src,(x+(size-src.width)//2,y+(size-src.height)//2))
            d.rectangle((x,y,x+size,y+size),outline='#d1cce3',width=1)
    d.text((24,H-34),'实际 Blender 网格渲染 · 非游戏实测 · DeepSeekhell',fill='#5c5778',font=font(17))
    im.save(doc/dest,quality=94,subsampling=0)
keys=['Chibi','Muse']
board('星芒双像 · 面部重修','同一光照 / 每款 1,000,000 三角面 / 脸部角度仅用于检查',[[diag/'base'/f'{k}-lit.png',diag/'new'/f'{k}-lit.png',diag/'new'/f'{k}-lit-quarter.png',diag/'new'/f'{k}-lit-side.png'] for k in keys],['旧版正面','新版正面','新版斜侧','新版侧面'],size=440,rows_labels=['Q 版','常规版'])
board('灰模 · 曲面诊断','无贴图，用于核对下颌形体和嘴下阴影过渡',[[diag/'base'/f'{k}-clay.png',diag/'new'/f'{k}-clay.png',diag/'base'/f'{k}-clay-side.png',diag/'new'/f'{k}-clay-side.png'] for k in keys],['旧版正面','新版正面','旧版侧面','新版侧面'],size=440,rows_labels=['Q 版','常规版'],dest='Starlight-Clay.jpg')
for k in keys:
    board('星芒 · '+('Q 版' if k=='Chibi' else '常规版'),'新版母模；统一原始姿态和比例',[[orb/k/f'{j:04d}.png' for j in [0,18,36,54]]],['正面','右侧','背面','左侧'],size=430,dest='Starlight'+k+'.jpg')
    board('星芒 · '+('Q 版' if k=='Chibi' else '常规版')+' 面部','百万面母模；平视头部',[[diag/'new'/f'{k}-{t}.png' for t in ['lit','lit-quarter','lit-side']]],['正面','斜侧','侧面'],size=520,dest='Starlight'+k+'-Portrait.jpg')
board('星芒双像 · 全身','同尺度，实际姿态与模型，无头部调平',[[orb/k/'0000.png' for k in keys]],['Q 版','常规版'],size=640,dest='Starlight.jpg')
# Verify every full-body frame fits: background corner sampled, mask robust to small quantization.
import numpy as np
report={}
for k in keys:
    files=sorted(orb.joinpath(k).glob('*.png'));assert len(files)==72
    margins=[]
    for p in files:
        a=np.array(Image.open(p).convert('RGB'),np.int16);bg=a[0,0]
        mask=np.max(np.abs(a-bg),axis=2)>19
        y,x=np.where(mask);assert len(y)>1000
        margins.append([int(x.min()),int(y.min()),int(a.shape[1]-1-x.max()),int(a.shape[0]-1-y.max())])
    report[k]={'frames':len(files),'yaw_step_deg':5,'minimum_margin_pixels':np.min(margins,axis=0).tolist()}
    assert min(report[k]['minimum_margin_pixels'])>=10,report
(doc/'orbit-validation.json').write_text(json.dumps(report,indent=2)+'\n')
