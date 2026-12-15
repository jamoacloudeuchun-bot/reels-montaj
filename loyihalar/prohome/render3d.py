"""ProHome posti uchun 3D render (Blender bpy, Cycles CPU).
Ishlatish:  <python3.11 + bpy>  render3d.py  telefon|texnika  chiqish.png
Fon shaffof (film_transparent), pol soyasi shadow catcher orqali.
"""
import sys, math
import bpy
from mathutils import Vector

REJIM, CHIQ = sys.argv[-2], sys.argv[-1]


def tozala():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(nom, rang, metal=0.0, rough=0.4, coat=0.0, emit=None, emit_k=0.0, alpha=1.0):
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rang, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = emit_k
    return m


def rasm_mat(nom, yol, kuch=1.0):
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(yol)
    nt.links.new(t.outputs['Color'], b.inputs['Emission Color'])
    nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Emission Strength'].default_value = kuch
    b.inputs['Roughness'].default_value = 0.08
    b.inputs['Coat Weight'].default_value = 1.0
    return m


def quti(nom, olcham, joy, m, bevel=0.02, seg=4, aylan=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=joy, rotation=aylan)
    o = bpy.context.object
    o.name = nom
    o.scale = olcham
    bpy.ops.object.transform_apply(scale=True)
    if bevel > 0:
        md = o.modifiers.new('bev', 'BEVEL')
        md.width = bevel
        md.segments = seg
        md.limit_method = 'NONE'
    o.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    return o


def silindr(nom, r, chuq, joy, m, aylan=(0, 0, 0), bevel=0.0, ver=64):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=chuq, location=joy, rotation=aylan, vertices=ver)
    o = bpy.context.object
    o.name = nom
    if bevel:
        md = o.modifiers.new('bev', 'BEVEL')
        md.width = bevel
        md.segments = 3
    o.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    return o


def torus(nom, R, r, joy, m, aylan=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=joy, rotation=aylan,
                                     major_segments=96, minor_segments=24)
    o = bpy.context.object
    o.name = nom
    o.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    return o


def guruh(obs, ota):
    for o in obs:
        o.parent = ota


def bosh(nom, joy=(0, 0, 0), aylan=(0, 0, 0)):
    bpy.ops.object.empty_add(location=joy, rotation=aylan)
    e = bpy.context.object
    e.name = nom
    return e


def chiroq(nom, joy, kuch, rang, olcham, nishon=(0, 0, 0)):
    bpy.ops.object.light_add(type='AREA', location=joy)
    l = bpy.context.object
    l.name = nom
    l.data.energy = kuch
    l.data.color = rang
    l.data.size = olcham
    d = Vector(nishon) - Vector(joy)
    l.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return l


def kamera(joy, nishon, fokus=50, ortho=None):
    bpy.ops.object.camera_add(location=joy)
    c = bpy.context.object
    d = Vector(nishon) - Vector(joy)
    c.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    c.data.lens = fokus
    bpy.context.scene.camera = c
    return c


def sahna_sozla(w, h, samples=128):
    import os
    if os.environ.get("TEZ"):
        samples, w, h = 12, w // 3, h // 3
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.samples = samples
    s.cycles.use_denoising = True
    s.render.film_transparent = True
    s.render.resolution_x, s.render.resolution_y = w, h
    s.render.resolution_percentage = 100
    s.view_settings.view_transform = 'Standard'
    s.view_settings.look = 'None'
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGBA'
    w_ = bpy.data.worlds.new('dunyo')
    s.world = w_
    w_.use_nodes = True
    bg = w_.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.05, 0.16, 0.09, 1)
    bg.inputs['Strength'].default_value = 0.6


def soya_pol(z=0.0, olcham=20):
    bpy.ops.mesh.primitive_plane_add(size=olcham, location=(0, 0, z))
    p = bpy.context.object
    p.is_shadow_catcher = True
    return p


# --------------------------------------------------------------- iPhone 17 Pro
def iphone(nom, joy, aylan):
    """Orqa tomoni +Z ga qaragan telefon. O'lcham ~ 0.72 x 1.50 x 0.088 (x10 masshtab)."""
    to_q = mat('alyumin', (1.0, 0.22, 0.02), metal=0.75, rough=0.38, coat=0.25)
    plato = mat('plato', (1.0, 0.24, 0.03), metal=0.6, rough=0.3, coat=0.6)
    shisha = mat('linza', (0.01, 0.01, 0.015), metal=0.0, rough=0.03, coat=1.0)
    ichki = mat('linza_ich', (0.04, 0.05, 0.12), metal=0.6, rough=0.12, coat=1.0)
    halqa = mat('halqa', (0.85, 0.35, 0.12), metal=1.0, rough=0.18)
    chiroq_m = mat('flesh', (1.0, 0.92, 0.75), rough=0.3, emit=(1.0, 0.85, 0.6), emit_k=0.6)
    W, H, T = 0.72, 1.50, 0.088
    obs = [quti(nom + '_tana', (W, H, T), (0, 0, 0), to_q, bevel=0.09, seg=8)]
    # old ekran (qora)
    obs.append(quti(nom + '_ekran', (W - 0.02, H - 0.02, 0.004), (0, 0, -T / 2 - 0.001),
                    mat('ekran', (0.005, 0.005, 0.007), rough=0.05, coat=1), bevel=0.08, seg=6))
    # kamera platosi (butun eni bo'ylab)
    ph = 0.40
    obs.append(quti(nom + '_plato', (W - 0.03, ph, 0.04), (0, H / 2 - ph / 2 - 0.015, T / 2 + 0.016), plato, bevel=0.018, seg=5))
    z = T / 2 + 0.04
    for lx, ly in ((-0.18, 0.61), (-0.18, 0.39), (0.03, 0.50)):
        obs.append(silindr(nom + '_lh', 0.100, 0.045, (lx, ly, z), halqa, bevel=0.01))
        obs.append(silindr(nom + '_lsh', 0.082, 0.05, (lx, ly, z + 0.002), shisha))
        obs.append(silindr(nom + '_li', 0.042, 0.052, (lx, ly, z + 0.003), ichki))
    obs.append(silindr(nom + '_fl', 0.032, 0.036, (0.21, 0.62, z), chiroq_m))
    obs.append(silindr(nom + '_li2', 0.022, 0.036, (0.21, 0.42, z), shisha))
    # yon tugmalar
    obs.append(quti(nom + '_tug', (0.012, 0.16, 0.03), (W / 2 + 0.004, 0.25, 0), to_q, bevel=0.005))
    e = bosh(nom, joy, aylan)
    guruh(obs, e)
    return e


def telefon_sahna():
    sahna_sozla(1100, 1300, 160)
    iphone('tel_orqa', (-0.30, 0.12, -0.25), (math.radians(-14), math.radians(26), math.radians(16)))
    iphone('tel_old', (0.22, -0.10, 0.20), (math.radians(10), math.radians(-28), math.radians(-12)))
    kamera((0, 0, 6.2), (0, 0, 0), fokus=70)
    chiroq('kalit', (-2.5, 2.5, 4), 420, (1.0, 0.96, 0.9), 3, (0, 0, 0))
    chiroq('yumshoq', (2.5, -1.5, 3.5), 120, (1.0, 1.0, 1.0), 4, (0, 0, 0))
    chiroq('kontr_chap', (-3, 0.5, -1.0), 500, (1.0, 0.8, 0.45), 2, (0, 0, 0))
    chiroq('kontr_ong', (3, 0.8, -0.8), 500, (1.0, 0.8, 0.45), 2, (0, 0, 0))
    chiroq('tepa', (0, 4, 1.5), 250, (1.0, 0.95, 0.85), 2, (0, 0, 0))


# --------------------------------------------------------------- maishiy texnika
def texnika_sahna(ekran_rasm):
    sahna_sozla(1600, 1000, 128)
    zangsiz = mat('zangsiz', (0.62, 0.64, 0.67), metal=1.0, rough=0.3)
    xrom = mat('xrom', (0.9, 0.9, 0.92), metal=1.0, rough=0.08)
    qora = mat('qora_shisha', (0.01, 0.01, 0.012), rough=0.05, coat=1.0)
    oq = mat('oq_plastik', (0.92, 0.93, 0.94), rough=0.25, coat=0.6)
    kul = mat('kulrang', (0.55, 0.57, 0.6), rough=0.35)
    displey = mat('displey', (0.02, 0.05, 0.08), rough=0.1, coat=1, emit=(0.2, 0.7, 1.0), emit_k=2.0)
    # Muzlatgich (chapda)
    fx = -1.35
    quti('muz', (0.92, 0.78, 1.95), (fx, 0.0, 0.975), zangsiz, bevel=0.03)
    quti('muz_ajr', (0.93, 0.78, 0.012), (fx, -0.002, 1.32), qora, bevel=0.0)
    for zc, h in ((1.6, 0.42), (0.85, 0.75)):
        quti('muz_tut', (0.035, 0.05, h), (fx + 0.36, -0.43, zc), xrom, bevel=0.012)
    quti('muz_disp', (0.18, 0.01, 0.10), (fx - 0.05, -0.392, 1.12), displey, bevel=0.004)
    # Televizor (markazda, orqaroqda)
    tx, ty = 0.05, 0.55
    quti('tv', (1.75, 0.05, 1.0), (tx, ty, 0.66), qora, bevel=0.012)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(tx, ty - 0.027, 0.67), rotation=(math.radians(90), 0, 0))
    ek = bpy.context.object
    ek.scale = (1.68, 0.93, 1)
    ek.data.materials.append(rasm_mat('ekran', ekran_rasm, 3.0))
    for sx in (-0.6, 0.6):
        quti('tv_oyoq', (0.05, 0.28, 0.06), (tx + sx, ty, 0.03), kul, bevel=0.01)
        quti('tv_oyoq2', (0.04, 0.04, 0.16), (tx + sx, ty + 0.02, 0.12), kul, bevel=0.01)
    # Kir yuvish mashinasi (o'ngda)
    wx = 1.30
    quti('kir', (0.66, 0.64, 0.88), (wx, -0.05, 0.44), oq, bevel=0.035)
    quti('kir_panel', (0.64, 0.01, 0.14), (wx, -0.372, 0.78), kul, bevel=0.005)
    quti('kir_disp', (0.16, 0.012, 0.06), (wx + 0.02, -0.38, 0.78), displey, bevel=0.004)
    silindr('kir_tutq', 0.045, 0.03, (wx + 0.22, -0.385, 0.78), xrom, aylan=(math.radians(90), 0, 0))
    torus('kir_halqa', 0.22, 0.03, (wx, -0.38, 0.36), xrom, aylan=(math.radians(90), 0, 0))
    silindr('kir_oyna', 0.20, 0.02, (wx, -0.375, 0.36),
            mat('oyna', (0.05, 0.09, 0.14), metal=0.2, rough=0.04, coat=1), aylan=(math.radians(90), 0, 0))
    silindr('kir_baraban', 0.15, 0.01, (wx, -0.388, 0.36),
            mat('suv', (0.1, 0.35, 0.65), rough=0.1, coat=1, emit=(0.1, 0.4, 0.8), emit_k=0.3),
            aylan=(math.radians(90), 0, 0))
    # Sovg'a qutilari (oldinda)
    def sovga(nom, joy, o, rang, aylan_z):
        e = bosh(nom, joy, (0, 0, math.radians(aylan_z)))
        q = mat(nom + '_q', rang, rough=0.35, coat=0.4)
        lenta = mat(nom + '_l', (1.0, 0.72, 0.12), metal=0.8, rough=0.25)
        a, b, c = o
        obs = [quti(nom + 'b', (a, b, c), (0, 0, c / 2), q, bevel=0.01),
               quti(nom + 'k', (a + 0.02, b + 0.02, c * 0.18), (0, 0, c - c * 0.09), q, bevel=0.01),
               quti(nom + 'l1', (a * 0.16, b + 0.025, c + 0.012), (0, 0, c / 2 + 0.003), lenta, bevel=0.003),
               quti(nom + 'l2', (a + 0.025, b * 0.16, c + 0.012), (0, 0, c / 2 + 0.003), lenta, bevel=0.003)]
        for s in (-1, 1):
            obs.append(torus(nom + 'bant', a * 0.16, a * 0.035, (s * a * 0.15, 0, c + a * 0.12), lenta,
                             aylan=(math.radians(90), math.radians(s * 35), 0)))
        guruh(obs, e)
    sovga('s1', (-0.45, -0.55, 0), (0.42, 0.42, 0.36), (0.75, 0.04, 0.06), 18)
    sovga('s2', (0.05, -0.70, 0), (0.30, 0.30, 0.26), (0.03, 0.35, 0.15), -12)
    sovga('s3', (0.50, -0.50, 0), (0.34, 0.34, 0.42), (0.35, 0.08, 0.55), 8)
    soya_pol()
    kamera((0.0, -7.2, 2.6), (0.0, 0.0, 0.9), fokus=42)
    chiroq('kalit', (-3.5, -4.5, 4.5), 900, (1.0, 0.95, 0.88), 4, (0, 0, 0.8))
    chiroq('yumshoq', (4, -4, 3), 350, (1.0, 1.0, 1.0), 5, (0, 0, 0.8))
    chiroq('kontr_chap', (-4, 3, 2.5), 900, (1.0, 0.78, 0.4), 3, (0, 0, 0.9))
    chiroq('kontr_ong', (4, 3, 2.5), 900, (1.0, 0.78, 0.4), 3, (0, 0, 0.9))
    chiroq('tepa', (0, -1, 6), 300, (1.0, 0.95, 0.85), 3, (0, 0, 0.5))


tozala()
if REJIM == 'telefon':
    telefon_sahna()
else:
    texnika_sahna(sys.argv[-3])
bpy.context.scene.render.filepath = CHIQ
bpy.ops.render.render(write_still=True)
print('tayyor', CHIQ)
