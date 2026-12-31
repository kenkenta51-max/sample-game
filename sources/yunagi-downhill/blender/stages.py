"""The same picture at four stages of the work, for comparison.
usage: stages.py <out> <tex> <sky> <cars> <trees> <bark> <dst> <rooms> <shade.jpg>"""
import bpy, sys, view
out,tex,sky,car,tree,bark,dst,rooms,shade=sys.argv[1:10]; V=(226,1.2,1.5,262,-2,3.2)
def shot(n): view.cycles(1280,720,24); sc=bpy.context.scene; sc.view_settings.exposure=view.EV+.35; view.camera(*V); sc.render.filepath=f'{dst}_{n}.png'; bpy.ops.render.render(write_still=True)
view.build(out,tex,sky); clay=view.flat((.45,.44,.42),.8); bpy.context.view_layer.material_override=clay; shot(1)
bpy.context.view_layer.material_override=None; shot(2)
view.build(out,tex,sky,extra=dict(trees=tree,bark=bark,cars=car)); shot(3)
view.build(out,tex,sky,extra=dict(trees=tree,bark=bark,cars=car),fine=(rooms,shade)); shot(4)
