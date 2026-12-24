"""blender -b -P denoise.py -- in.exr out.exr ... : 컴포지터 OIDN 으로 라이트맵 노이즈 제거 (+ 같은 이름 .npy)"""
import bpy, sys, numpy as np
a = sys.argv[sys.argv.index('--')+1:]; s = bpy.context.scene
for src, dst in zip(a[::2], a[1::2]):
    img = bpy.data.images.load(src); img.colorspace_settings.name = 'Linear Rec.709'; W, H = img.size
    g = bpy.data.node_groups.new('dn', 'CompositorNodeTree'); g.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); s.compositing_node_group = g
    i = g.nodes.new('CompositorNodeImage'); i.image = img; d = g.nodes.new('CompositorNodeDenoise'); o = g.nodes.new('NodeGroupOutput')
    for k in d.inputs:
        if k.name == 'HDR': k.default_value = True
    g.links.new(i.outputs[0], d.inputs[0]); g.links.new(d.outputs[0], o.inputs[0])
    s.render.resolution_x, s.render.resolution_y = W, H; s.render.resolution_percentage = 100; s.render.use_compositing = True; s.render.image_settings.file_format = 'OPEN_EXR'; s.render.image_settings.color_depth = '16'; s.render.image_settings.color_mode = 'RGB'
    s.view_settings.view_transform = 'Raw' if 'Raw' in [x.identifier for x in type(s.view_settings).bl_rna.properties['view_transform'].enum_items] else s.view_settings.view_transform
    if s.camera is None: c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); s.collection.objects.link(c); s.camera = c
    s.render.engine = 'BLENDER_WORKBENCH'; s.render.filepath = dst; bpy.ops.render.render(write_still=True); r = bpy.data.images.load(dst); r.colorspace_settings.name = 'Linear Rec.709'; n = r.channels; b = np.empty(W*H*n, np.float32); r.pixels.foreach_get(b)
    np.save(dst.rsplit('.', 1)[0] + '.npy', b.reshape(H, W, n)[::-1, :, :3].astype(np.float16)); print('DENOISED', dst, W)
