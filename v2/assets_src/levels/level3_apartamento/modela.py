"""Fase 3, Apartamento Moderno: modela tudo e exporta os GLBs.

Uso: blender -b --factory-startup --python v2/assets_src/levels/level3_apartamento/modela.py
Saída em v2/game/levels/level3_apartamento/. O .blend vai para build/, fora do git, porque o script o recria.
Os colisores não viram GLB: as caixas vão para build/level3_medidas.json e a cena cria um corpo por id.
"""
import json
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent
REPO = AQUI.parents[3]
# as peças da Fase 1 (paredes, quadros, plantas, cortina) entram só por import, sem alterar os arquivos dela
sys.path[:0] = [str(AQUI), str(AQUI.parent), str(AQUI.parent / 'level1_casa_araxa')]
import texturas_ap  # noqa: E402,F401  (registra o tamanho das texturas novas)
import arq_ap  # noqa: E402
import kit  # noqa: E402
import moveis_ap  # noqa: E402
import objetos_ap  # noqa: E402
from kit import Peca  # noqa: E402

SAIDA = REPO / 'v2/game/levels/level3_apartamento'
FASE = next(f for f in json.loads((REPO / 'specs/data/levels.json').read_text(encoding='utf8'))['levels'] if f['id'] == 'fase3_apartamento_moderno')


def constroi():
    """Devolve {glb: {objeto: Peca}} e as luzes."""
    luzes = []
    arq, vidros, folhas, ext = Peca('arq_apartamento'), Peca('vidros_cortinas'), Peca('folhagens'), Peca('cidade')
    arq_ap.casco(arq, vidros)
    arq_ap.sacada(arq, vidros)
    arq_ap.cidade(ext)

    class Leve:  # plantas vão para um objeto, vidro e pano para outro, pela mesma porta de entrada
        M, T = vidros.M, vidros.T

        def add(self, mat, *a, **k):
            alvo = folhas if mat == 'folha' else vidros
            alvo.M, alvo.T = self.M, self.T
            alvo.add(mat, *a, **k)
            alvo.M, alvo.T = kit.np.eye(3), kit.np.zeros(3)

    leve = Leve()
    comodos = {f.__name__: f(leve, luzes) for f in (moveis_ap.sala, moveis_ap.cozinha, moveis_ap.lavanderia, moveis_ap.corredor,
                                                    moveis_ap.escritorio, moveis_ap.quarto, moveis_ap.banheiro)}
    return dict(casa=dict(arq_apartamento=arq, **comodos), leves=dict(vidros_cortinas=vidros, folhagens=folhas), exterior=dict(cidade=ext)), luzes


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    grupos, luzes = constroi()
    for glb, pecas in grupos.items():
        kit.exporta(SAIDA / f'level3_{glb}.glb', [p.objeto() for p in pecas.values()])
    # peças soltas, cada uma no seu GLB, com a origem onde o jogo vai girar ou mover
    porta = Peca('porta_do_quarto')
    arq_ap.folha_lisa(porta, .895, 2.06, arq_ap.BRANCO, mac=-1)
    kit.exporta(SAIDA / 'porta_do_quarto.glb', [porta.objeto()])
    corpo, escovas = objetos_ap.robo()
    ob = corpo.objeto()
    filhos = []
    for e, origem in escovas.values():
        o = e.objeto(pai=ob)
        o.location = (origem[0], -origem[2], origem[1])
        filhos.append(o)
    kit.exporta(SAIDA / 'robo_aspirador.glb', [ob, *filhos])
    base, cx_base = objetos_ap.base_do_robo()
    kit.exporta(SAIDA / 'robo_base.glb', [base.objeto()])
    props = objetos_ap.constroi()
    for nome, (p, _) in props.items():
        kit.exporta(SAIDA / f'props/{nome}.glb', [p.objeto()])

    conta = lambda d: {k: p.tris() for k, p in d.items()}
    tris = dict({g: conta(d) for g, d in grupos.items()}, soltos=dict(porta_do_quarto=porta.tris(), robo_base=base.tris(),
                robo_aspirador=corpo.tris() + sum(e.tris() for e, _ in escovas.values())), props={k: p.tris() for k, (p, _) in props.items()})
    colisores = {k: [[float(v) for v in c] for c in cx] for k, cx in kit.COLISORES.items()}
    oclusores = [c for c in colisores['paredes'] if c[4] - c[1] > .5]
    dados = dict(colisores=colisores, oclusores=oclusores, luzes=luzes, base=cx_base,
                 props={k: f for k, (_, f) in props.items()}, triangulos=tris)
    (REPO / 'build').mkdir(exist_ok=True)
    (REPO / 'build/level3_medidas.json').write_text(json.dumps(dados, indent=1), encoding='utf8')
    bpy.ops.wm.save_as_mainfile(filepath=str(REPO / 'build/level3_apartamento.blend'), compress=True)
    print('TRIÂNGULOS', json.dumps(tris, ensure_ascii=False))
    print('TOTAL', sum(sum(d.values()) for d in tris.values()), 'colisores', len(colisores))
    # confere com o levels.json: todo climbable tem colisor com o tampo na altura certa e todo prop existe
    erros = []
    for c in FASE['climbables']:
        cx = colisores.get(c['id'])
        if not cx:
            erros.append(f"sem colisor: {c['id']}")
        elif abs(max(q[4] for q in cx) - c['top_m']) > .01:
            erros.append(f"{c['id']}: tampo em {max(q[4] for q in cx):.3f}, esperado {c['top_m']:.3f}")
    erros += [f"sem objeto: {p['id']}" for p in FASE['props'] if p['id'] not in props]
    erros += [f'objeto sobrando: {k}' for k in props if k not in {p['id'] for p in FASE['props']}]
    print('CONFERE', 'OK' if not erros else erros)
    sys.exit(bool(erros))


main()
