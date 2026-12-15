"""Annotate a real top-down Blender render with scale and district names.
No regeneration or alteration of the underlying modeled geometry."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import argparse,json,math
p=argparse.ArgumentParser();p.add_argument('--image',required=True);p.add_argument('--audit',required=True);p.add_argument('--out',required=True);p.add_argument('--ortho-scale',type=float,default=1900);a=p.parse_args()
src=Image.open(a.image).convert('RGB');W,H=src.size
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
bold='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
F=lambda n:ImageFont.truetype(font,n,index=2)
B=lambda n:ImageFont.truetype(bold,n,index=2)
scale=W/a.ortho_scale
pad=max(32,round(W*.023));head=round(W*.085);footer=round(W*.065)
im=Image.new('RGB',(W+pad*2,H+head+footer+pad*2),'#EBE8DC');im.paste(src,(pad,pad+head));d=ImageDraw.Draw(im)
fg='#244748';secondary='#647771'
d.text((pad,pad),'LYTHOMERE    ·    AURELUNE PLEASURE GARDENS',font=B(round(W*.018)),fill=fg)
d.text((pad,pad+round(W*.029)),'璃境 · 浮光乐园    总平面与分区',font=B(round(W*.031)),fill=fg)
audit=json.loads(Path(a.audit).read_text());site=audit['site'];ha=site['hectares']
d.text((W+pad,pad+round(W*.035)),f'三岛陆地  {ha:.2f} ha',font=F(round(W*.019)),anchor='ra',fill=fg)
def pt(x,y):return pad+W/2+x*scale,pad+head+H/2-y*scale
colors={'north':'#B5825C','south':'#517D7B','center':'#D3B16E'}
labels=[(-675,195,'01','雾栖北翼'),(-675,-195,'02','花信谷'),(-272,190,'03','星环万象园'),(-272,-195,'04','琉光剧院城'),(0,135,'05','浮光中轴'),(272,195,'06','浮岚机械山'),(272,-195,'07','镜潮港'),(675,195,'08','云镜北翼'),(675,-195,'09','云镜南翼')]
# Readable compact numbered badges; exact underlying top render remains visible.
for x,y,number,name in labels:
 px,py=pt(x,y);rr=max(12,round(W*.011))
 d.ellipse((px-rr,py-rr,px+rr,py+rr),fill='#F5F0E3',outline=fg,width=max(2,round(W*.0012)))
 d.text((px,py),number,font=B(round(W*.0125)),fill=fg,anchor='mm')
 # name under badge with opaque frame only as wide as text
 f=F(round(W*.012));bw=d.textlength(name,font=f)+round(W*.013)
 d.rounded_rectangle((px-bw/2,py+rr+3,px+bw/2,py+rr+round(W*.0188)),radius=round(W*.004),fill='#F1EEE5')
 d.text((px,py+rr+4),name,font=f,fill=fg,anchor='mt')
# north arrow and 100 m scale bar in footer, independent of map's shape.
y=pad+head+H+round(W*.018)
d.text((pad,y),'N ↑  北',font=B(round(W*.016)),fill=fg)
start=pad+round(W*.12);length=100*scale;h=round(W*.006)
d.rectangle((start,y+3,start+length,y+3+h),fill=fg)
d.rectangle((start+length/2,y+3,start+length,y+3+h),fill='#F5F0E3',outline=fg,width=1)
d.text((start,y+round(W*.013)), '0',font=F(round(W*.01)),fill=fg)
d.text((start+length,y+round(W*.013)), '100 m',font=F(round(W*.01)),fill=fg,anchor='ra')
d.text((W+pad,y),'实测地形面积 · 非净游乐面积    |    Blender 实渲',font=F(round(W*.014)),fill=secondary,anchor='ra')
im.save(a.out,quality=93,subsampling=0,optimize=True)
