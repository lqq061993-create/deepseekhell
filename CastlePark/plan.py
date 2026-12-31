# -*- coding: utf-8 -*-
from pathlib import Path
import csv,json, html
p=Path(__file__).resolve().parent;d=p/'Docs'
layout=json.loads((d/'layout.json').read_text(encoding='utf8'))
def write(name,fields,rows):
    with (d/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
write('Roads.csv',['kind','blender_x0','blender_y0','blender_x1','blender_y1','native_x0','native_z0','native_x1','native_z1'],[dict(kind=e['kind'],blender_x0=e['a'][0],blender_y0=e['a'][1],blender_x1=e['b'][0],blender_y1=e['b'][1],native_x0=-e['a'][0],native_z0=-e['a'][1],native_x1=-e['b'][0],native_z1=-e['b'][1]) for e in layout['vehicle_edges']])
write('CommercialPlan.csv',['name','blender_x0','blender_x1','blender_y0','blender_y1','native_x0','native_x1','native_z0','native_z1','planned_cells'],[dict(name=z['name'],blender_x0=z['x0'],blender_x1=z['x1'],blender_y0=z['y0'],blender_y1=z['y1'],native_x0=-z['x1'],native_x1=-z['x0'],native_z0=-z['y1'],native_z1=-z['y0'],planned_cells=(z['x1']-z['x0'])//8*((z['y1']-z['y0'])//8)) for z in layout['commercial_plots']])
write('ParkingBays.csv',['slot','blender_x','blender_y','native_x','native_z','yaw'],[dict(slot=i+1,blender_x=x,blender_y=y,native_x=-x,native_z=-y,yaw=yaw) for i,(x,y,yaw) in enumerate(layout['parking_bays'])])
# Diagram generated exclusively from design coordinates. Explicitly separate planned zones from native roads.
S=2.5;OX=60;OY=95
def q(x,y):return (OX+(x+160)*S,OY+(160-y)*S)
def rc(x0,y0,x1,y1,color,stroke='none',width=1):
    x,y=q(x0,y1);return f'<rect x="{x}" y="{y}" width="{(x1-x0)*S}" height="{(y1-y0)*S}" fill="{color}" stroke="{stroke}" stroke-width="{width}"/>'
def line(a,b,color,width=1,dash=''):
    x,y=q(*a);xx,yy=q(*b);return f'<line x1="{x}" y1="{y}" x2="{xx}" y2="{yy}" stroke="{color}" stroke-width="{width}" stroke-dasharray="{dash}"/>'
def label(x,y,s,color='#15252c',size=18):
    X,Y=q(x,y);return f'<text x="{X}" y="{Y}" font-size="{size}" fill="{color}" font-weight="600" text-anchor="middle">{html.escape(s)}</text>'
svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 1020" font-family="Microsoft YaHei, Noto Sans CJK SC, sans-serif">','<rect width="920" height="1020" fill="#eef2ef"/>','<text x="60" y="44" font-size="28" font-weight="700" fill="#243b35">苍隼堡 · 星芒公园 / 非对称 V2</text>','<text x="60" y="73" font-size="16" fill="#52675f">40×40 格 · 320m × 320m | 规划示意，不是实际游戏区划</text>']
svg+=[rc(-160,-160,160,160,'#cbdab4','#365544',2),rc(-160,-30,160,160,'#b0cba2'),rc(-68,17,68,137,'#618c9a'),rc(-51,33,51,118,'#d6c4a5','#64584b'),rc(-42,-145,32,-51,'#d8c8af'),rc(-153,-145,-52,-55,'#69777b')]
for z in layout['commercial_plots']:
    svg.append(rc(z['x0'],z['y0'],z['x1'],z['y1'],'#9bd191','#4b8c51',1.5))
    for x in range(z['x0'],z['x1']+1,8):svg.append(line((x,z['y0']),(x,z['y1']),'#edf6e9',.8))
    for y in range(z['y0'],z['y1']+1,8):svg.append(line((z['x0'],y),(z['x1'],y),'#edf6e9',.8))
for r in layout['vehicle_edges']:
    svg.append(line(r['a'],r['b'],'#344b58' if r['kind']=='Small Road' else '#d5bc88',32 if r['kind']=='Small Road' else 13))
for r in layout['pedestrian_edges']:svg.append(line(r[0],r[1],'#fff3d0',2.5,'5,3'))
for x,y,_ in layout['parking_bays']:svg.append(rc(x-2.5,y-1.65,x+2.5,y+1.65,'#85959b','#dce4df',.6))
for row in layout['native_objects']:
    if row['name'] in ('OakTree01','EU_ChestnutTree01','Cypress01','SycamoreMaple01','CherryBlossom01'):
        x,y=q(row['x'],row['y']);svg.append(f'<circle cx="{x}" cy="{y}" r="4" fill="#51744a" stroke="#e2edc9" stroke-width="0.4"/>')
x,y=q(0,-98);svg.append(f'<circle cx="{x}" cy="{y}" r="29" fill="#c6a15c" stroke="#8c6539" stroke-width="2"/>')
svg.extend([label(0,76,'苍隼堡',size=24),label(-116,146,'西林地'),label(117,146,'东花园'),label(-104,-45,'136 车位停车场','#f9f9ee',15),label(110,-108,'商业预留 84 格',size=17),label(0,-141,'31m 星芒广场',size=17),label(40,-154,'南入口','#f9f9ee',13)])
svg+=['<rect x="60" y="931" width="24" height="12" fill="#344b58"/><text x="92" y="942" font-size="14">游戏原生小路</text>','<rect x="240" y="931" width="24" height="12" fill="#d5bc88"/><text x="272" y="942" font-size="14">停车单向路</text>','<rect x="420" y="931" width="24" height="12" fill="#9bd191"/><text x="452" y="942" font-size="14">不预划区的空地</text>','<path d="M620 936h24" stroke="#a58a55" stroke-dasharray="4,2" stroke-width="2"/><text x="650" y="942" font-size="14">规划行人网络</text>','<text x="60" y="985" font-size="13" fill="#52675f">路网和空地已离线核对；真实区划与停车行为须在游戏内验证。</text></svg>']
(d/'ZonePlan.svg').write_text('\n'.join(svg),encoding='utf8')
