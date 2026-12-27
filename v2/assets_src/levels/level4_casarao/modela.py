"""Fase 4, Casarão Antigo: modela tudo e exporta os GLBs.

Uso: blender -b --factory-startup --python v2/assets_src/levels/level4_casarao/modela.py
Saída em v2/game/levels/level4_casarao/. O .blend, os lençóis simulados e as medidas vão para build/, fora do git.
"""
import json
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent
REPO = AQUI.parents[3]
# as peças da Fase 1 (portas, molduras, quadros, cadeira, cômoda) entram só por import, sem alterar os arquivos dela
sys.path[:0] = [str(AQUI), str(AQUI.parent), str(AQUI.parent / 'level1_casa_araxa')]
import texturas_cas  # noqa: E402,F401  (registra o tamanho das texturas novas)
import arq_cas  # noqa: E402
import kit  # noqa: E402
import moveis_cas  # noqa: E402
import objetos_cas  # noqa: E402
from kit import Peca  # noqa: E402

SAIDA = REPO / 'v2/game/levels/level4_casarao'
FASE = next(f for f in json.loads((REPO / 'specs/data/levels.json').read_text(encoding='utf8'))['levels'] if f['id'] == 'fase4_casarao_antigo')


def constroi():
    """Devolve {glb: {objeto: Peca}}, as luzes e os colisores inclinados."""
    luzes, bri = [], {}

    def brilhos(ident):
        return bri.setdefault(ident, Peca('brilho_' + ident))

    a = {k: Peca('arq_' + k) for k in ('porao', 'adega', 'hall', 'biblioteca', 'sotao')}
    vidros, casca, jardim = Peca('vidros_cortinas'), Peca('casca'), Peca('jardim')
    arq_cas.porao(a['porao'], a['adega'])
    prismas = arq_cas.escada_porao(a['porao'])
    arq_cas.poco_adega(a['adega'])
    arq_cas.terreo(a['hall'], a['biblioteca'], vidros, casca)
    prismas |= arq_cas.sotao(a['sotao'], vidros, casca)
    arq_cas.casca(casca)
    arq_cas.jardim(jardim)
    moveis = []
    for f in (moveis_cas.hall, moveis_cas.biblioteca, moveis_cas.porao, moveis_cas.adega, moveis_cas.sotao):
        r = f(vidros, luzes, brilhos)
        moveis += r if isinstance(r, tuple) else (r,)
    casa = {p.nome: p for p in (*a.values(), *moveis)}
    bri = {k: v for k, v in bri.items() if v.p}
    return dict(casa=casa, casca=dict(casca=casca), leves=dict(vidros_cortinas=vidros), exterior=dict(jardim=jardim)), luzes, prismas, bri


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    grupos, luzes, prismas, bri = constroi()
    for glb, pecas in grupos.items():
        kit.exporta(SAIDA / f'level4_{glb}.glb', [p.objeto() for p in pecas.values()])
    # peças que se mexem, cada uma no seu GLB, com a origem onde o jogo vai girar ou mover
    soltos, formas = {}, {}
    escada, formas['escada_do_sotao'] = objetos_cas.escada_do_sotao()
    porta, formas['porta_da_adega'] = objetos_cas.porta_da_adega()
    cabine, formas['monta_cargas_cabine'] = objetos_cas.cabine()
    rato, formas['ratoeira'] = objetos_cas.ratoeira()
    barril, formas['barril_do_contrapeso'] = objetos_cas.barril_do_contrapeso()
    trava, formas['trava_do_monta_cargas'] = objetos_cas.trava()
    for p in (escada, porta, cabine, rato, barril, trava, objetos_cas.alavanca()):
        soltos[p.nome] = p.tris()
        kit.exporta(SAIDA / f'{p.nome}.glb', [p.objeto()])
    for ident, p in bri.items():  # bulbos acesos, um GLB por interruptor
        soltos[p.nome] = p.tris()
        kit.exporta(SAIDA / f'{p.nome}.glb', [p.objeto()])
    lustre, brilho, formas['lustre_da_biblioteca'] = moveis_cas.lustre()
    soltos['lustre_da_biblioteca'] = lustre.tris() + brilho.tris()
    kit.exporta(SAIDA / 'lustre_da_biblioteca.glb', [lustre.objeto()])
    kit.exporta(SAIDA / 'brilho_interruptor_biblioteca.glb', [brilho.objeto()])
    props = objetos_cas.constroi()
    for nome, (p, _) in props.items():
        kit.exporta(SAIDA / f'props/{nome}.glb', [p.objeto()])

    conta = lambda d: {k: p.tris() for k, p in d.items()}
    tris = dict({g: conta(d) for g, d in grupos.items()}, soltos=soltos, props={k: p.tris() for k, (p, _) in props.items()})
    colisores = {k: [[float(v) for v in c] for c in cx] for k, cx in kit.COLISORES.items()}
    oclusores = [c for k in ('paredes', 'pisos', 'pisos_sotao', 'poco_do_monta_cargas')  # o poço tapa os furos das lajes
                  for c in colisores[k] if max(c[3] - c[0], c[5] - c[2]) > .6]
    dados = dict(colisores=colisores, prismas={k: [[[float(v) for v in q] for q in pr] for pr in lista] for k, lista in prismas.items()}, oclusores=oclusores, luzes=luzes,
                 formas=formas, props={k: f for k, (_, f) in props.items()}, triangulos=tris,
                 vaos=dict(escada=arq_cas.VAO_ESCADA, alcapao=arq_cas.ALCAPAO, dobradica=arq_cas.DOBRADICA, poco=arq_cas.POCO, duto=arq_cas.DUTO, alavanca=arq_cas.VAO_ALAVANCA,
                           comp_escada=objetos_cas.COMP_ESCADA))
    (REPO / 'build').mkdir(exist_ok=True)
    (REPO / 'build/level4_medidas.json').write_text(json.dumps(dados, indent=1, default=float), encoding='utf8')
    bpy.ops.wm.save_as_mainfile(filepath=str(REPO / 'build/level4_casarao.blend'), compress=True)
    print('TRIÂNGULOS', json.dumps(tris, ensure_ascii=False))
    print('TOTAL', sum(sum(d.values()) for d in tris.values()), 'colisores', len(colisores))
    # confere com o levels.json: todo climbable tem colisor com o tampo na altura certa e todo prop existe
    pisos = {r['id']: r['floor_y'] for r in FASE['rooms']}
    erros = []
    for c in FASE['climbables']:
        cx = colisores.get(c['id'])
        alvo = pisos[c['room']] + c['top_m']
        if not cx:
            erros.append(f"sem colisor: {c['id']}")
        elif abs(max(q[4] for q in cx) - alvo) > .01:
            erros.append(f"{c['id']}: tampo em {max(q[4] for q in cx):.3f}, esperado {alvo:.3f}")
    erros += [f"sem objeto: {p['id']}" for p in FASE['props'] if p['id'] not in props]
    erros += [f'objeto sobrando: {k}' for k in props if k not in {p['id'] for p in FASE['props']}]
    print('CONFERE', 'OK' if not erros else erros)
    sys.exit(bool(erros))


main()
