"""Render actual authored 24fps display animations into short review sequences.
Each output frame is a real Blender render at the requested evaluated frame."""
import bpy,sys,argparse,math
from pathlib import Path
from mathutils import Vector
p=argparse.ArgumentParser()
p.add_argument('--out',required=True);p.add_argument('--shot',choices=('wheel','coaster','harbor','train'),required=True);p.add_argument('--width',type=int,default=720);p.add_argument('--height',type=int,default=420);p.add_argument('--samples',type=int,default=16);p.add_argument('--frames',type=int,default=48);p.add_argument('--first',type=int,default=1);p.add_argument('--step',type=int,default=3)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
out=Path(a.out)/a.shot;out.mkdir(parents=True,exist_ok=True)
s=bpy.context.scene;s.render.resolution_x=a.width;s.render.resolution_y=a.height;s.render.resolution_percentage=100
s.cycles.samples=a.samples;s.cycles.adaptive_threshold=.055;s.cycles.use_denoising=False
s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=2
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.world.mist_settings.start=300;s.world.mist_settings.depth=1600
cam=bpy.data.objects['10 Twilight promenade'];s.camera=cam;cam.data.type='PERSP';cam.data.clip_start=.13
# Subtle dolly arcs without motion blur or graphics compositing; the rides
# and train are evaluated from their actual reusable scene action tracks.
shots={
 'wheel':((66,83,33),(61,87,35),(0,212,40),33),
 'coaster':((351,259,51),(355,263,53),(338,312,31),21),
 'harbor':((148.86,-315.72,3.24),(151,-312,3.8),(162,-256.8,5.38),29),
 'train':((175,340,16),(198,343,15),(138,387,8),27)
}
start,end,target,lens=shots[a.shot];cam.data.lens=lens
for i in range(a.frames):
 path=out/('%05d.png'%i)
 if path.exists():continue
 s.frame_set(a.first+i*a.step)
 u=i/max(1,a.frames-1);cam.location=Vector(start).lerp(Vector(end),u)
 cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
 s.render.filepath=str(path.resolve());bpy.ops.render.render(write_still=True)
 print('MOTION_FRAME',a.shot,i,a.first+i*a.step,flush=True)
