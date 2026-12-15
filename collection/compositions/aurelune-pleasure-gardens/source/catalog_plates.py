"""Group actual catalog renders into readable Chinese/English thumbnail plates."""
from PIL import Image,ImageDraw,ImageFont,ImageOps
import json, pathlib, math, argparse
root=pathlib.Path(__file__).resolve().parent;ap=argparse.ArgumentParser();ap.add_argument('--out',default=str(root/'out'));arg=ap.parse_args();out=pathlib.Path(arg.out);src=out/'asset-thumbs';dest=out/'plates';dest.mkdir(exist_ok=True)
idx=json.loads((out/'asset-index.json').read_text())['assets'];lookup={a['id']:a for a in idx}
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';bold='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
F=lambda size:ImageFont.truetype(font,size=size,index=2)
B=lambda size:ImageFont.truetype(bold,size=size,index=2)
names={'park-infrastructure':'环园公共设施','central-spine':'浮光中轴','thrill-ridge':'浮岚机械山','water-harbor':'镜潮港','wonder-gardens':'星环万象园','indoor-quarter':'琉光剧院城','promenade-attractions':'亲子互动长街','social-quarter':'文游会馆','promenade-public-realm':'风物长街','presentation':'独立展陈环境','east-island-infrastructure':'云镜岛公共设施','island-north':'云镜岛北翼','island-south':'云镜岛南翼','west-island-infrastructure':'雾栖岛公共设施','west-north':'雾栖岛北翼','west-south':'雾栖岛南翼','interior-props':'室内微观器物','outdoor-props':'户外微观器物'}
kind_label={'ride':'游乐设施','experience':'互动体验','building':'建筑/场馆','service':'服务配套','scenery':'景观','transport':'交通','terrain':'地形','environment':'展陈背景','prop':'精细道具'}
def shorten(draw,t,font,maxwidth):
 if draw.textlength(t,font=font)<=maxwidth:return t
 while t and draw.textlength(t+'…',font=font)>maxwidth:t=t[:-1]
 return t+'…'
def make(files,title,stem):
 if not files:return
 W,H=384,360;cols=4;rows=math.ceil(len(files)/cols)
 im=Image.new('RGB',(cols*W+48,rows*H+126),'#EDEBE5');d=ImageDraw.Draw(im)
 d.text((24,17),'LYTHOMERE · AURELUNE',font=F(20),fill='#426661')
 d.text((24,48),title,font=B(30),fill='#1F4748')
 d.text((cols*W+24,49),f'{len(files)} 个实际模型视图',font=F(19),anchor='ra',fill='#52636B')
 for i,p in enumerate(files):
  x=24+(i%cols)*W;y=98+(i//cols)*H
  cut=p.stem.endswith('-cutaway');slug=p.stem.removesuffix('-cutaway');a=lookup.get(slug,{})
  d.rounded_rectangle((x,y,x+W-14,y+H-14),radius=12,fill='#FAF9F5',outline='#C5CCC6',width=1)
  tile=ImageOps.contain(Image.open(p).convert('RGB'),(W-20,262),Image.Resampling.LANCZOS)
  im.paste(tile,(x+(W-14-tile.width)//2,y+6+(262-tile.height)//2))
  name=str(a.get('title',slug));d.text((x+13,y+274),shorten(d,name,B(18),W-42),font=B(18),fill='#294D4C')
  sub=kind_label.get(a.get('kind'),a.get('kind',''))+(' · 掀顶' if cut else '')
  d.text((x+13,y+304),sub,font=F(15),fill='#667A77')
  d.text((x+13,y+325),shorten(d,slug,F(12),W-38),font=F(12),fill='#70817E')
 im.save(dest/(stem+'.jpg'),quality=91,optimize=True,subsampling=0)
for folder in sorted(src.iterdir()):
 if not folder.is_dir():continue
 files=sorted(p for p in folder.glob('*.png') if not p.stem.endswith('-cutaway'))
 for i in range(0,len(files),24):
  suffix='' if len(files)<=24 else '-%02d'%(i//24+1)
  make(files[i:i+24],names.get(folder.name,folder.name)+' · 独立资产',folder.name+suffix)
 files=sorted(p for p in folder.glob('*-cutaway.png'))
 for i in range(0,len(files),24):
  suffix='' if len(files)<=24 else '-%02d'%(i//24+1)
  make(files[i:i+24],names.get(folder.name,folder.name)+' · 室内掀顶',folder.name+'-cutaways'+suffix)
# Cross-district inventories complement the grouped sheets.
files_by_id={p.stem:p for folder in src.iterdir() if folder.is_dir() for p in folder.glob('*.png') if not p.stem.endswith('-cutaway')}
for stem,title,kinds in [('micro-gallery','全园微观器物图录',{'prop'}),('rides-gallery','全园游乐项目图录',{'ride'}),('experience-gallery','全园互动与文化体验图录',{'experience'})]:
 matched=[files_by_id[a['id']] for a in sorted(idx,key=lambda a:(a.get('prop_category') or '',a['zone'],a['id'])) if a['kind'] in kinds and a['id'] in files_by_id]
 for i in range(0,len(matched),24):make(matched[i:i+24],title,stem+'-%02d'%(i//24+1))
print('Rendered contact plates:',len(list(dest.glob('*.jpg'))))
