"""Scene motion for scenic elevated rail. One 20-second north-line excerpt;
not a seamless passenger train loop or operational simulation."""
import bpy, math
from mathutils import Matrix, Vector, Quaternion
def apply():
 c=bpy.data.collections.get('asset__aurelune-scenic-train')
 if c is None:return
 root=bpy.data.objects.new('MOTION_Scenic_train_translation',None);c.objects.link(root)
 root.location=(112,387,6.66);root.empty_display_size=2.
 bpy.context.view_layer.update()
 objs=[o for o in c.all_objects if o!=root]
 for o in objs:
  if o.parent is None:
   mw=o.matrix_world.copy();o.parent=root;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_world=mw
 root.location=(112,387,6.66);root.keyframe_insert('location',frame=1)
 root.location=(247,387,6.66);root.keyframe_insert('location',frame=481)
 for fc in root.animation_data.action.fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
 for o in objs:
  if not o.name.startswith('Wheel'):continue
  q=o.rotation_euler.to_quaternion();o.rotation_mode='QUATERNION'
  for f in range(1,482,4):
   angle=(f-1)/480*135/.53
   o.rotation_quaternion=q@Quaternion((0,0,1),-angle)
   o.keyframe_insert('rotation_quaternion',frame=f)
  for fc in o.animation_data.action.fcurves:
   for k in fc.keyframe_points:k.interpolation='LINEAR'
 c['animation_notes']='Scenic train follows a 135m straight excerpt at 6.75m/s (20 seconds). This segment is a visual preview, not a transport simulator or seamless individual train loop.'
 bpy.context.scene.frame_set(1)
