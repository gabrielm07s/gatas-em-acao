"""Fase 2, Casa da Vó: modela tudo e exporta os GLBs.

Uso: blender -b --factory-startup --python v2/assets_src/levels/level2_casa_da_vo/modela.py
Saída em v2/game/levels/level2_casa_da_vo/. O .blend vai para build/, fora do git, porque o script o recria.
"""
import json
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent
REPO = AQUI.parents[3]
# as peças da Fase 1 (paredes, janelas, portas, cadeira, vaso) entram só por import, sem alterar os arquivos dela
sys.path[:0] = [str(AQUI), str(AQUI.parent), str(AQUI.parent / 'level1_casa_araxa')]
import texturas_vo  # noqa: E402,F401  (registra o tamanho das texturas novas)
import casa  # noqa: E402
import comodos  # noqa: E402
import kit  # noqa: E402
import objetos_vo  # noqa: E402
from kit import Peca  # noqa: E402

SAIDA = REPO / 'v2/game/levels/level2_casa_da_vo'
FASE = json.loads((REPO / 'specs/data/levels.json').read_text(encoding='utf8'))['levels'][1]


def constroi():
    """Devolve {glb: {objeto: Peca}} e as luzes."""
    luzes = []
    arq, tel, var, quint = Peca('arq_casa'), Peca('arq_telhado'), Peca('arq_varanda'), Peca('arq_quintal')
    vidros, folhas, rendas, roupas, ext = Peca('vidros_cortinas'), Peca('folhagens'), Peca('rendas'), Peca('folhas_quintal'), Peca('exterior')
    casa.arquitetura(arq, vidros)
    casa.telhado(tel)
    casa.varanda(var)
    casa.quintal(quint)
    casa.exterior(ext)
    mesa, cadeiras = comodos.mesa_da_vo(rendas)
    desp, desp_obj = comodos.despensa(folhas, luzes)
    interior = dict(fogao=comodos.fogao_lenha(luzes), prateleiras_cozinha=comodos.prateleiras_cozinha(rendas), mesa=mesa, cadeiras=cadeiras,
                    pia=comodos.pia(vidros), cristaleira=comodos.cristaleira(vidros), cozinha_objetos=comodos.cozinha_cantos(folhas, luzes),
                    despensa_prateleiras=desp, despensa_objetos=desp_obj, varanda_moveis=comodos.varanda_moveis(folhas, luzes))
    jardim = comodos.quintal_moveis(roupas)
    return dict(casa=dict(arq_casa=arq, arq_telhado=tel, arq_varanda=var, **interior), quintal=dict(arq_quintal=quint, quintal_moveis=jardim),
                leves=dict(vidros_cortinas=vidros, folhagens=folhas, rendas=rendas, folhas_quintal=roupas), exterior=dict(exterior=ext)), luzes


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    grupos, luzes = constroi()
    fora = []
    for glb, pecas in grupos.items():
        obs = [p.objeto() for p in pecas.values()]
        kit.exporta(SAIDA / f'level2_{glb}.glb', obs); fora += obs
    porta, cx_porta = casa.porta_despensa()
    ob = porta.objeto()
    kit.exporta(SAIDA / 'porta_da_despensa.glb', [ob]); fora.append(ob)
    props = objetos_vo.constroi()
    for nome, (p, _) in props.items():
        ob = p.objeto()
        kit.exporta(SAIDA / f'props/{nome}.glb', [ob]); fora.append(ob)
    # colisores: paredes e pisos em malha côncava simples, rampa e telhado em prisma, móveis em caixa convexa
    var, = [p for p in grupos['casa'].values() if p.nome == 'arq_varanda']
    obs = [kit.colisor('degraus', None, 'colonly', inclinado=var.rampa), kit.colisor('telhado', None, 'colonly', inclinado=var.telhado)]
    MALHA = ('paredes', 'pisos', 'pisos_quintal', 'vidros')
    for nome, cx in kit.COLISORES.items():
        if nome in MALHA:
            obs.append(kit.colisor(nome, cx, 'colonly'))
        else:
            obs += [kit.colisor(nome if len(cx) == 1 else f'{nome}_{i + 1:02d}', [c]) for i, c in enumerate(cx)]
    kit.exporta(SAIDA / 'level2_colisores.glb', obs)
    oclusores = [c for n in ('paredes', 'pisos', 'muro_quintal') for c in kit.COLISORES[n]]
    conta = lambda d: {k: p.tris() for k, p in d.items()}
    dados = dict(oclusores=oclusores, luzes=luzes, porta=cx_porta, props={k: f for k, (_, f) in props.items()},
                 triangulos=dict({g: conta(d) for g, d in grupos.items()}, porta=porta.tris(), props={k: p.tris() for k, (p, _) in props.items()}))
    (REPO / 'build').mkdir(exist_ok=True)
    (REPO / 'build/level2_medidas.json').write_text(json.dumps(dados, indent=1), encoding='utf8')
    bpy.ops.wm.save_as_mainfile(filepath=str(REPO / 'build/level2_casa_da_vo.blend'), compress=True)
    t = dados['triangulos']
    print('TRIÂNGULOS', json.dumps(t, ensure_ascii=False))
    print('TOTAL', sum(sum(d.values()) for k, d in t.items() if k != 'porta') + t['porta'], 'colisores', len(obs))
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
    erros += [f'objeto sobrando: {k}' for k in props if k not in {p['id'] for p in FASE['props']}]
    nomes = [o.name for o in bpy.data.objects]
    erros += [f'nome proibido: {n}' for n in nomes for x in FASE['forbidden_names'] if x in n]
    print('CONFERE', 'OK' if not erros else erros)
    sys.exit(bool(erros))


main()
