"""Retratos de diálogo, renderizados do GLB do jogo com o esqueleto em pose.

Uso: blender --background --factory-startup --python v2/assets_src/characters/retratos.py -- <ziluzinha | bilili | dona_baratona> [emoção ...]
Grava v2/game/portraits/retrato_<id>_<emoção>.webp, 512 x 512 com fundo transparente e a mesma luz para todos.
A Zilu fala do lado esquerdo da caixa e olha para a direita. As outras duas, o contrário.
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI / 'ziluzinha'), str(AQUI / 'bilili'), str(AQUI.parent / 'enemies')]
sys.dont_write_bytecode = True
import gata as G  # noqa: E402
from gata import SIDES, V  # noqa: E402

OUT = G.REPO / 'v2/game/portraits'
LADO = 512
# quadro: metros de lado a lado. alvo: do osso da cabeça ao centro da imagem. az: de que lado está a câmera
CAMERA = {'ziluzinha': dict(az=-27, el=3, quadro=.215, alvo=(0, .006, .006)), 'bilili': dict(az=27, el=3, quadro=.225, alvo=(0, .006, .002)),
          'dona_baratona': dict(az=27, el=2, quadro=.58, alvo=(0, .02, .030))}

# Além dos campos de pose: inclina gira a pálpebra (positivo = brava, negativo = aflita) e pupila abre ou fecha a íris
EMOCOES = {
    'ziluzinha': {
        'neutra': dict(lid=.24, neck=(-.05, -.05, 0), head=(-.04, -.10, 0)),
        'pose': dict(lid=.72, lidlow=.15, neck=(-.10, .05, 0), head=(-.20, .04, .12), ear_l=(-.05, .05, 0), ear_r=(-.05, -.05, 0)),
        'brava': dict(lid=.56, lidlow=.50, inclina=.62, pupila=.50, neck=(.05, -.08, 0), head=(.10, -.12, 0), ear_l=(-.55, .35, 0), ear_r=(-.55, -.35, 0), jaw=.36),
        'ofendida': dict(lid=.54, lidlow=.22, inclina=.34, pupila=.75, neck=(-.08, .06, 0), head=(-.10, .10, -.14), ear_l=(-.15, .20, .30), ear_r=(-.15, -.20, -.30), jaw=.10),
        'sono': dict(lid=.86, lidlow=.22, inclina=-.12, neck=(.08, -.05, 0), head=(.08, -.06, -.22), ear_l=(-.05, .20, .30), ear_r=(-.05, -.20, -.30)),
        'animada': dict(lid=0, lidlow=.12, pupila=1.45, neck=(-.04, -.08, 0), head=(-.08, -.12, .12), ear_l=(.10, 0, 0), ear_r=(.10, 0, 0), jaw=.38),
        'assustada': dict(lid=.10, inclina=-.40, pupila=1.85, neck=(-.14, 0, 0), head=(.10, -.10, .10), ear_l=(-.12, .30, .62), ear_r=(-.12, -.30, -.62), jaw=.15, off=(0, .010, -.008)),
        'orgulhosa': dict(lid=.60, lidlow=.88, neck=(-.08, -.06, 0), head=(-.14, -.10, -.10), ear_l=(.04, 0, 0), ear_r=(.04, 0, 0)),
    },
    'bilili': {
        'neutra': dict(lid=.05, neck=(0, .04, 0), head=(-.02, .10, 0)),
        'provocando': dict(lid=(.58, .22), lidlow=(.62, .35), neck=(-.03, .04, 0), head=(-.06, .10, .28), ear_l=(-.05, .10, .25), ear_r=(.05, 0, 0)),
        'curiosa': dict(lid=0, pupila=1.6, neck=(.03, .05, 0), head=(-.02, .10, -.36), ear_l=(.12, -.05, 0), ear_r=(.12, .05, 0)),
        'animada': dict(lid=0, lidlow=.45, pupila=1.25, neck=(-.04, .04, 0), head=(-.12, .10, -.10), ear_l=(.10, 0, 0), ear_r=(.10, 0, 0), jaw=.50),
        'sono': dict(lid=(.98, .74), lidlow=(.6, .2), inclina=-.12, neck=(.08, .05, 0), head=(.10, .06, .28), ear_l=(-.05, .20, .35), ear_r=(-.05, -.20, -.35), jaw=.14),
        'orgulhosa': dict(lid=.56, lidlow=.95, neck=(-.06, .04, 0), head=(-.16, .10, .08), ear_l=(.04, 0, 0), ear_r=(.04, 0, 0)),
    },
    'dona_baratona': {
        'brava': dict(chest=(.10, .06, 0), neck=(.04, 0, 0), head=(-.04, .10, .06), jaw=.52, boca=-.6, lid=.22, lidlow=.35, brow=(-.45, .62), arm=(.26, -.33, .52), cot=(1, .4, -.4), pulso=(-.5, 0, 0), ant=(-.25, .1, 0)),
        'ofendida': dict(chest=(-.10, .05, 0), neck=(-.04, .02, 0), head=(-.12, .10, -.14), jaw=.07, boca=-1, lid=.92, lidlow=.25, brow=(.85, -.35), eye=(.05, .22, 0), coroa=(0, 0, -.05), ant=(.05, .2, 0)),
    },
}


def carrega(who):
    """Módulo de pose, armadura e malhas do GLB."""
    if who == 'dona_baratona':
        from dona_baratona import Baratona
        b = Baratona()
        pose, solve, bones, head = b.pose, b.solve, b.bones, b.head
        base = b.pose(**b.CINTURA)
    else:
        m = __import__(f'rig_{who}')
        pose, solve, bones, head = G.pose, G.solve, G.BONES, G.HEAD
        base = G.pose(m.STAND, tail=G.tail_arc(-1.2, -1.4))  # cauda fora do quadro
    pasta = 'enemies' if who == 'dona_baratona' else f'characters/{who}'
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(G.REPO / f'v2/game/{pasta}/{who}.glb'))
    arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    for tr in arm.animation_data.nla_tracks:
        tr.mute = True
    arm.animation_data.action = None
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = o.parent != arm or o.name.split('.')[0] in ('carapaca_rachada', 'asas')
    return pose, solve, bones, head, base, arm


def posa(arm, bones, head, D, H):
    S = {}
    for n in bones:
        m = Matrix(np.array(D[n]).tolist()).to_4x4()
        m.translation = Vector(H[n] - D[n] @ head[n])
        S[n] = m
    for n, (pai, *_) in bones.items():
        if pai:
            r = arm.data.bones[n].matrix_local
            arm.pose.bones[n].matrix_basis = r.inverted() @ S[pai].inverted() @ S[n] @ r
    bpy.context.view_layer.update()


def pupilas(arm):
    """Função que alarga ou estreita as pupilas das gatas, na malha."""
    o = max((o for o in bpy.data.objects if o.type == 'MESH' and o.parent == arm), key=lambda o: len(o.data.vertices))
    mats = [m.name for m in o.data.materials]
    vs = {v for f in o.data.polygons if mats[f.material_index] == 'eye_pupil' for v in f.vertices}
    P = {i: np.array(o.data.vertices[i].co) for i in vs}

    def muda(f):
        for s, k in SIDES:
            g, lado, _ = G.eixos_do_olho(k)
            q = {i: p for i, p in P.items() if p[0] * k > 0}
            c = np.mean(list(q.values()), 0)
            olho = G.FACE['olho'] * V(k, 1, 1)
            for i, p in q.items():
                x = p + lado * ((p - c) @ lado) * (f - 1)
                o.data.vertices[i].co = olho + G.unit(x - olho) * np.linalg.norm(p - olho)  # continua sobre a esfera do olho
        o.data.update()
    return muda


def estudio(who):
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.samples, s.cycles.use_denoising = 64, True
    s.render.resolution_x = s.render.resolution_y = LADO
    s.render.film_transparent = True
    s.view_settings.view_transform = 'Standard'
    im = s.render.image_settings
    im.file_format, im.color_mode, im.quality = 'WEBP', 'RGBA', 92
    s.world = bpy.data.worlds.new('w')
    s.world.use_nodes = True
    fundo = s.world.node_tree.nodes['Background'].inputs
    fundo[0].default_value, fundo[1].default_value = (.80, .82, .90, 1), .55
    c = CAMERA[who]
    q, a, e = c['quadro'], math.radians(c['az']), math.radians(c['el'])
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    cam.data.lens, cam.data.clip_start = 85, .01
    s.collection.objects.link(cam)
    s.camera = cam
    lado = Vector((0, 0, 1)).cross(d).normalized()
    luzes = []
    # principal do lado para onde olha, preenchimento fraco e dois contornos: gata preta some sem eles
    sinal = 1 if c['az'] > 0 else -1
    for x, y, z, forca, tam, cor in ((-1.1 * sinal, 1.5, 1.2, 38, 1.0, (1, .95, .88)), (1.4 * sinal, 1.3, .2, 13, 1.4, (.85, .90, 1)),
                                     (1.3 * sinal, -1.2, 1.1, 170, .6, (.80, .88, 1)), (-1.5 * sinal, -1.0, .8, 120, .6, (1, .85, .72))):
        l = bpy.data.lights.new('l', 'AREA')
        l.energy, l.size, l.color = forca * (q / .28) ** 2 * .16, tam * q * 1.8, cor
        o = bpy.data.objects.new('l', l)
        s.collection.objects.link(o)
        luzes.append((o, (lado * x + d * y + Vector((0, 0, z))) * q * 2.2))
    dist = q / 2 / math.tan(math.atan(18 / 85))

    def mira(c0):
        alvo = c0 + Vector(c['alvo'])
        cam.location = alvo + d * dist
        cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        for o, p in luzes:
            o.location = alvo + p
            o.rotation_euler = (alvo - o.location).to_track_quat('-Z', 'Y').to_euler()
    return s, mira


def main():
    who, *so = sys.argv[sys.argv.index('--') + 1:]
    pose, solve, bones, head, base, arm = carrega(who)
    s, mira = estudio(who)
    pupila = pupilas(arm) if who != 'dona_baratona' else lambda f: None
    centro = head['head'] * .5 + bones['head'][2] * .5
    OUT.mkdir(parents=True, exist_ok=True)
    for nome in so or EMOCOES[who]:
        kw = dict(EMOCOES[who][nome])
        inclina = kw.pop('inclina', 0)
        pupila(kw.pop('pupila', 1))
        D, H = solve(pose(base, **kw))
        if inclina:
            for x, k in SIDES:
                g = G.eixos_do_olho(k)[0]
                giro = np.array(Matrix.Rotation(k * inclina, 3, Vector(g)))
                D[f'lid_{x}'] = D['head'] @ giro @ D['head'].T @ D[f'lid_{x}']
        posa(arm, bones, head, D, H)
        mira(Vector(D['head'] @ (centro - head['head']) + H['head']) * .5 + Vector(centro) * .5)
        s.render.filepath = str(OUT / f'retrato_{who}_{nome}.webp')
        bpy.ops.render.render(write_still=True)
        print(f'RETRATO {who} {nome}')


if __name__ == '__main__':
    try:
        main()
    except Exception:
        import traceback
        traceback.print_exc()
        sys.exit(1)
