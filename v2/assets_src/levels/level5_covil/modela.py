"""Fase 5, Covil da Barata Rainha: modela tudo e exporta os GLBs.

Uso: blender -b --factory-startup --python v2/assets_src/levels/level5_covil/modela.py
Saída em v2/game/levels/level5_covil/. O .blend e as medidas vão para build/, fora do git.
"""
import json
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent
REPO = AQUI.parents[3]
# as peças das Fases 1 e 4 entram só por import, sem alterar os arquivos delas
sys.path[:0] = [str(AQUI), str(AQUI.parent), str(AQUI.parent / 'level4_casarao'), str(AQUI.parent / 'level1_casa_araxa')]
import texturas_cov  # noqa: E402,F401  (registra o tamanho das texturas novas)
import arq_cov  # noqa: E402
import kit  # noqa: E402
import moveis_cov  # noqa: E402
import objetos_cov  # noqa: E402
from kit import Peca  # noqa: E402

SAIDA = REPO / 'v2/game/levels/level5_covil'
FASE = next(f for f in json.loads((REPO / 'specs/data/levels.json').read_text(encoding='utf8'))['levels'] if f['id'] == 'fase5_covil_da_rainha')


def constroi():
    """Devolve {glb: {objeto: Peca}} e as luzes que vão para o lightmap."""
    luzes, leve, ceu = [], Peca('fitas_e_agua'), Peca('ceu')
    piso = arq_cov.piso()
    arq_cov.tesouros(piso)
    par = arq_cov.paredes()
    x, y, z = moveis_cov.LUSTRE
    for a, b in ((.78, 0), (-.78, 0), (0, .78), (0, -.78)):
        arq_cov.corrente(par, x + a, z + b, y, arq_cov.TETO)
    casa = [piso, par, arq_cov.tunel(luzes), moveis_cov.trono(), moveis_cov.pilha(), moveis_cov.caixotes()]
    casa += [f(leve, luzes) for f in (moveis_cov.norte, moveis_cov.leste, moveis_cov.sul, moveis_cov.oeste)]
    moveis_cov.agua(leve)
    ceu.add('ceu', '#ffffff', arq_cov.plano(arq_cov.disco_furado(.01, 1.5, 32), lambda a, b: (arq_cov.CX + a, arq_cov.Y_TAMPA + .10, arq_cov.CZ + b), (0, -1, 0)), varia=0)
    return dict(casa={p.nome: p for p in casa}, leves={leve.nome: leve}, exterior={ceu.nome: ceu}), luzes


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    grupos, luzes = constroi()
    for glb, pecas in grupos.items():
        kit.exporta(SAIDA / f'level5_{glb}.glb', [p.objeto() for p in pecas.values()])
    lustre, brilho = objetos_cov.lustre()
    portao, forma_portao = objetos_cov.portao()
    soltos = {p.nome: p.tris() for p in (lustre, brilho, portao)}
    kit.exporta(SAIDA / 'lustre_de_talheres.glb', [lustre.objeto(), brilho.objeto()])
    kit.exporta(SAIDA / 'portao_de_grade.glb', [portao.objeto()])
    props = objetos_cov.constroi()
    for nome, (p, _) in props.items():
        p.nome = nome
        kit.exporta(SAIDA / f'props/{nome}.glb', [p.objeto()])

    conta = lambda d: {k: p.tris() for k, p in d.items()}
    tris = dict({g: conta(d) for g, d in grupos.items()}, soltos=soltos, props={k: p.tris() for k, (p, _) in props.items()})
    colisores = {k: [[float(v) for v in c] for c in cx] for k, cx in kit.COLISORES.items()}
    x, y, z = moveis_cov.LUSTRE
    colisores['lustre_de_talheres'] = [[x - .58, y - .14, z - .58, x + .58, y, z + .58]]
    dados = dict(colisores=colisores, luzes=luzes, formas=dict(portao_de_grade=forma_portao), props={k: f for k, (_, f) in props.items()}, triangulos=tris,
                 lustre=moveis_cov.LUSTRE, portao=arq_cov.PORTAO, pocas=arq_cov.POCAS, crias=arq_cov.CRIAS, centro=[arq_cov.CX, 0, arq_cov.CZ])
    (REPO / 'build').mkdir(exist_ok=True)
    (REPO / 'build/level5_medidas.json').write_text(json.dumps(dados, indent=1, default=float), encoding='utf8')
    bpy.ops.wm.save_as_mainfile(filepath=str(REPO / 'build/level5_covil.blend'), compress=True)
    print('TRIÂNGULOS', json.dumps(tris, ensure_ascii=False))
    print('TOTAL', sum(sum(d.values()) for d in tris.values()), 'colisores', len(colisores))
    print('MATERIAIS', {k: len(p.p) for d in grupos.values() for k, p in d.items()})
    # confere com o levels.json: todo climbable tem colisor com o tampo na altura certa e todo prop existe e cabe no orçamento
    erros = []
    for c in FASE['climbables']:
        cx = colisores.get(c['id'])
        if not cx:
            erros.append(f"sem colisor: {c['id']}")
        elif abs(max(q[4] for q in cx) - c['top_m']) > .01:
            erros.append(f"{c['id']}: tampo em {max(q[4] for q in cx):.3f}, esperado {c['top_m']:.3f}")
    erros += [f"sem objeto: {p['id']}" for p in FASE['props'] if p['id'] not in props]
    erros += [f'objeto sobrando: {k}' for k in props if k not in {p['id'] for p in FASE['props']}]
    erros += [f'{k}: {n} triângulos, limite 1500' for k, n in tris['props'].items() if n > 1500]
    print('CONFERE', 'OK' if not erros else erros)
    sys.exit(bool(erros))


main()
