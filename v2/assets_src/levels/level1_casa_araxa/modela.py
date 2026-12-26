"""Fase 1, Casa da Área 2 de Araxá: modela tudo e exporta os GLBs.

Uso: blender -b --factory-startup --python v2/assets_src/levels/level1_casa_araxa/modela.py [-- so_arquitetura]
Saída em v2/game/levels/level1_casa_araxa/. O .blend vai para build/, fora do git, porque o script o recria.
"""
import json
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent
REPO = AQUI.parents[3]
sys.path[:0] = [str(AQUI), str(AQUI.parent)]
import arquitetura  # noqa: E402
import kit  # noqa: E402

SAIDA = REPO / 'v2/game/levels/level1_casa_araxa'
FASE = json.loads((REPO / 'specs/data/levels.json').read_text(encoding='utf8'))['levels'][0]


def main():
    so_arq = 'so_arquitetura' in sys.argv
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fixos, leves, luzes = arquitetura.constroi()
    props = {}
    if not so_arq:
        import moveis
        import objetos
        a, b, l = moveis.constroi()
        fixos |= a; leves |= b; luzes += l
        props = objetos.constroi()
    fora = []
    conta = lambda d: {k: p.tris() for k, p in d.items()}
    obs = [p.objeto() for p in fixos.values()]
    kit.exporta(SAIDA / 'level1_casa.glb', obs); fora += obs
    leves = dict(exterior=leves.pop('exterior')) | leves
    obs = [p.objeto() for p in leves.values()]
    kit.exporta(SAIDA / 'level1_leves.glb', obs[1:]); fora += obs
    kit.exporta(SAIDA / 'level1_exterior.glb', obs[:1])  # sem lightmap nem sondas: recebe a luz do céu
    porta, cx_porta = arquitetura.porta_banheiro()
    ob = porta.objeto()
    kit.exporta(SAIDA / 'porta_do_banheiro.glb', [ob]); fora.append(ob)
    for nome, (p, _) in props.items():
        ob = p.objeto()
        kit.exporta(SAIDA / f'props/{nome}.glb', [ob]); fora.append(ob)
    # colisores: paredes, pisos e escada em malha côncava simples. Móveis em casco convexo, um corpo por id
    esc = fixos['escada_ceramica']
    obs = [kit.colisor('escada', None, 'colonly', inclinado=esc.rampa), kit.colisor('corrimao', None, 'convcolonly', inclinado=esc.guarda)]
    MALHA = ('paredes_terreo', 'paredes_superior', 'pisos', 'vidros')
    for nome, cx in kit.COLISORES.items():
        if nome in MALHA:
            obs.append(kit.colisor(nome, cx, 'colonly'))
        else:
            obs += [kit.colisor(nome if len(cx) == 1 else f'{nome}_{i + 1:02d}', [c]) for i, c in enumerate(cx)]
    kit.exporta(SAIDA / 'level1_colisores.glb', obs)
    oclusores = [c for n in ('paredes_terreo', 'paredes_superior', 'pisos') for c in kit.COLISORES[n]]
    dados = dict(oclusores=oclusores, luzes=luzes, porta=cx_porta, props={k: f for k, (_, f) in props.items()}, triangulos=dict(casa=conta(fixos), leves=conta(leves), porta=porta.tris(), props={k: p.tris() for k, (p, _) in props.items()}))
    (REPO / 'build').mkdir(exist_ok=True)
    (REPO / 'build/level1_medidas.json').write_text(json.dumps(dados, indent=1), encoding='utf8')
    bpy.ops.wm.save_as_mainfile(filepath=str(REPO / 'build/level1_casa_araxa.blend'), compress=True)
    t = dados['triangulos']
    print('TRIÂNGULOS', json.dumps(t, ensure_ascii=False))
    print('TOTAL', sum(t['casa'].values()) + sum(t['leves'].values()) + t['porta'] + sum(t['props'].values()), 'colisores', len(obs))
    if so_arq:
        return
    # confere com o levels.json: todo climbable tem colisor com o tampo na altura certa, todo prop existe e nada proibido
    erros = []
    piso = {r['id']: r['floor_y'] for r in FASE['rooms']}
    for c in FASE['climbables']:
        cx = kit.COLISORES.get(c['id'])
        alvo = piso[c['room']] + c['top_m']
        if not cx:
            erros.append(f"sem colisor: {c['id']}")
        elif abs(max(q[4] for q in cx) - alvo) > .01:
            erros.append(f"{c['id']}: tampo em {max(q[4] for q in cx):.3f}, esperado {alvo:.3f}")
    erros += [f"sem objeto: {p['id']}" for p in FASE['props'] if p['id'] not in props]
    nomes = [o.name for o in bpy.data.objects]
    erros += [f'nome proibido: {n}' for n in nomes for x in FASE['forbidden_names'] if x in n]
    print('CONFERE', 'OK' if not erros else erros)
    sys.exit(bool(erros))


main()
