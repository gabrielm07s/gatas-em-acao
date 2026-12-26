# Modelos 3D (`public/assets/models/`)

Todos os 7 arquivos `.GLB` (glTF 2.0) foram gerados a partir do pipeline procedural em `tools/oficina-3d/` usando:
- **Sistema de coordenadas**: metros, `+Y` para cima, frente em `+Z`, base em `Y = 0`.
- **Validação aplicada**:
  - `node nos.mjs`: todos os 7 modelos com hierarquia de nós/pivôs intacta e chão validado.
  - `node confere.mjs`: `bilili.glb` e `ziluzinha.glb` (`zilu.glb`) aprovados em repouso (1 ilha), passo e bote, com patas a `0.00–0.01 mm` do chão.
  - Cabeçalho/JSON glTF 2.0, `minY`, dimensões e contagem de triângulos inspecionados diretamente nos binários em `public/assets/models/`.
  - *Nota*: `gltf-validator` referenciado por `tools/oficina-3d/valida.mjs` (`../t/node_modules/gltf-validator`) não estava instalado localmente neste ambiente.

## Resumo geral

| Arquivo | Dimensões `L × A × P` (m) | Triângulos | Tamanho (MB) | Nós | Materiais | Texturas / Extensões | Chão `minY` (m) |
| --- | --- | ---: | ---: | ---: | ---: | --- | ---: |
| `bilili.glb` | `0.2385 × 0.4354 × 0.6147` | 92.612 | 3,15 | 13 | 11 | Atlas JPEG 2048² (0,77 MB) | `0.000002` |
| `ziluzinha.glb` | `0.1725 × 0.4435 × 0.5878` | 92.400 | 3,15 | 12 | 10 | Atlas JPEG 2048² (0,79 MB) | `0.000003` |
| `barata_comum.glb` | `0.1763 × 0.0445 × 0.2293` | 14.124 | 0,33 | 8 | 6 | Vertex color / `KHR_materials_clearcoat` | `0.000033` |
| `barata_alada.glb` | `0.2328 × 0.0587 × 0.3027` | 17.000 | 0,39 | 8 | 7 | Vertex color / `KHR_materials_clearcoat` | `0.000044` |
| `caixa_areia.glb` | `0.4570 × 0.1435 × 0.3570` | 44.304 | 1,06 | 4 | 5 | Vertex color | `0.000000` |
| `tigela.glb` | `0.1672 × 0.0726 × 0.1672` | 41.048 | 0,92 | 3 | 5 | Vertex color / `KHR_materials_clearcoat` | `0.000000` |
| `petisco.glb` | `0.1496 × 0.0594 × 0.0893` | 16.300 | 0,36 | 2 | 2 | Vertex color | `0.000000` |

**Total**: 7 arquivos, **317.788 triângulos**, **9,35 MB** (9.354.048 bytes).

> Mapeamento de nomes do pipeline original (`tools/oficina-3d/glb/`) para o repositório (`public/assets/models/`):
> `bilili.glb` → `bilili.glb`, `zilu.glb` → `ziluzinha.glb`, `barata.glb` → `barata_comum.glb`, `barata_voadora.glb` → `barata_alada.glb`, `caixa_de_areia.glb` → `caixa_areia.glb`, `tigela_de_racao.glb` → `tigela.glb`, `petiscos.glb` → `petisco.glb`.

---

## Nós e pivôs para animação no Three.js

Os valores de `translation` abaixo são **locais** (relativos ao nó pai), em metros.

### `bilili.glb` (13 nós)

| Nó | Pai | `translation` local `[x, y, z]` (m) | Triângulos |
| --- | --- | --- | ---: |
| `root` | `null` | `[0, 0, 0]` | 0 |
| `body` | `root` | `[0, 0.19, -0.02]` | 20.316 |
| `belly` | `body` | `[0, -0.066, -0.002]` | 5.200 |
| `head` | `body` | `[0, 0.072, 0.15]` | 28.224 |
| `ear_l` | `head` | `[0.026155, 0.072154, 0.047417]` | 3.816 |
| `ear_r` | `head` | `[-0.026155, 0.072154, 0.047417]` | 3.816 |
| `tail_base` | `body` | `[0, 0.048, -0.166]` | 2.600 |
| `tail_mid` | `tail_base` | `[0.011, 0.039, -0.135]` | 2.600 |
| `tail_tip` | `tail_mid` | `[0.01, 0.087, -0.028]` | 2.600 |
| `paw_fl` | `body` | `[0.048, -0.008, 0.118]` | 5.560 |
| `paw_fr` | `body` | `[-0.048, -0.008, 0.118]` | 5.560 |
| `paw_bl` | `body` | `[0.054, -0.004, -0.106]` | 6.160 |
| `paw_br` | `body` | `[-0.054, -0.004, -0.106]` | 6.160 |

### `ziluzinha.glb` (12 nós)

| Nó | Pai | `translation` local `[x, y, z]` (m) | Triângulos |
| --- | --- | --- | ---: |
| `root` | `null` | `[0, 0, 0]` | 0 |
| `body` | `root` | `[0, 0.204, -0.015]` | 19.000 |
| `head` | `body` | `[0, 0.058, 0.135]` | 28.704 |
| `ear_l` | `head` | `[0.021936, 0.064209, 0.040116]` | 3.928 |
| `ear_r` | `head` | `[-0.021936, 0.064209, 0.040116]` | 3.928 |
| `tail_base` | `body` | `[0, 0.02, -0.135]` | 4.600 |
| `tail_mid` | `tail_base` | `[-0.014, 0.04, -0.146]` | 4.600 |
| `tail_tip` | `tail_mid` | `[-0.014, 0.092, -0.038]` | 4.600 |
| `paw_fl` | `body` | `[0.032, -0.014, 0.105]` | 5.360 |
| `paw_fr` | `body` | `[-0.032, -0.014, 0.105]` | 5.360 |
| `paw_bl` | `body` | `[0.036, -0.012, -0.095]` | 6.160 |
| `paw_br` | `body` | `[-0.036, -0.012, -0.095]` | 6.160 |

### `barata_comum.glb` (8 nós)

| Nó | Pai | `translation` local `[x, y, z]` (m) | Triângulos |
| --- | --- | --- | ---: |
| `root` | `null` | `[0, 0, 0]` | 0 |
| `body` | `root` | `[0, 0.0095, 0]` | 5.604 |
| `wing_l` | `body` | `[0.0075, 0.0075, 0.017]` | 1.376 |
| `wing_r` | `body` | `[-0.0075, 0.0075, 0.017]` | 1.376 |
| `antenna_l` | `body` | `[0.0042, 0.0035, 0.056]` | 252 |
| `antenna_r` | `body` | `[-0.0042, 0.0035, 0.056]` | 252 |
| `legs_l` | `body` | `[0.011, -0.001, 0.018]` | 2.632 |
| `legs_r` | `body` | `[-0.011, -0.001, 0.018]` | 2.632 |

### `barata_alada.glb` (8 nós)

| Nó | Pai | `translation` local `[x, y, z]` (m) | Triângulos |
| --- | --- | --- | ---: |
| `root` | `null` | `[0, 0, 0]` | 0 |
| `body` | `root` | `[0, 0.01254, 0]` | 5.604 |
| `wing_l` | `body` | `[0.0099, 0.0099, 0.02244]` | 2.814 |
| `wing_r` | `body` | `[-0.0099, 0.0099, 0.02244]` | 2.814 |
| `antenna_l` | `body` | `[0.005544, 0.00462, 0.07392]` | 252 |
| `antenna_r` | `body` | `[-0.005544, 0.00462, 0.07392]` | 252 |
| `legs_l` | `body` | `[0.01452, -0.00132, 0.02376]` | 2.632 |
| `legs_r` | `body` | `[-0.01452, -0.00132, 0.02376]` | 2.632 |

### `caixa_areia.glb` (4 nós)

| Nó | Pai | `translation` local `[x, y, z]` (m) | Triângulos |
| --- | --- | --- | ---: |
| `root` | `null` | `[0, 0, 0]` | 0 |
| `box` | `root` | `[0, 0, 0]` | 14.384 |
| `sand` | `root` | `[0, 0.04, 0]` | 24.920 |
| `scoop` | `root` | `[0.1, 0.062, 0.01]` | 5.000 |

### `tigela.glb` (3 nós)

| Nó | Pai | `translation` local `[x, y, z]` (m) | Triângulos |
| --- | --- | --- | ---: |
| `root` | `null` | `[0, 0, 0]` | 0 |
| `bowl` | `root` | `[0, 0, 0]` | 12.536 |
| `food` | `root` | `[0, 0.04, 0]` | 28.512 |

### `petisco.glb` (2 nós)

| Nó | Pai | `translation` local `[x, y, z]` (m) | Triângulos |
| --- | --- | --- | ---: |
| `root` | `null` | `[0, 0, 0]` | 0 |
| `treats` | `root` | `[0, 0, 0]` | 16.300 |

---

## Como rodar `tools/oficina-3d/` e gerar versões mais leves para celular

### Pré-requisitos

- **Node.js 20+** (testado em `v22.23.4`) e **Git Bash** (no Windows, para os scripts `.sh`).
- Pacote `sharp`: em `tools/oficina-3d/glb.mjs`, o import atual aponta para `C:/projects/agenda-online/node_modules/sharp`. Se rodar em outra máquina, instale `sharp` localmente ou ajuste esse caminho.
- *(Opcional)* `gltf-validator`: esperado por `valida.mjs` em `../t/node_modules/gltf-validator`.

### Execução padrão (qualidade atual)

Dentro de `tools/oficina-3d/` (no Git Bash):

```bash
mkdir -p glb saida
bash roda.sh "bilili zilu" "corpo pernas cauda cabeca"
bash roda_i.sh
node nos.mjs
node confere.mjs glb/bilili.glb bilili
node confere.mjs glb/zilu.glb zilu
```

> Os diretórios temporários `tools/oficina-3d/saida/`, `tools/oficina-3d/glb/` e os logs `l_*.txt` já estão no `.gitignore`.

### Gerar versões mais leves para celular (mobile)

O pipeline oferece três alavancas diretas sem alterar pivôs nem proporções:

1. **Textura de pelagem menor (`MMPX`)**: `roda.sh` usa `MMPX=0.6` por padrão (gera atlas 2048²). Aumente o valor (menos pixels por milímetro) para reduzir resolução e peso do JPEG das gatas:
   ```bash
   MMPX=1.2 bash roda.sh "bilili zilu" "corpo pernas cauda cabeca"
   ```
   *(Ex.: `1.0`–`1.4` tende a gerar atlas ~1024² em vez de 2048², mantendo o mesmo UV e normal map.)*
2. **Qualidade JPEG do atlas (`glb.mjs`)**: em `glb.mjs` linha 14, `sharp(...).jpeg({ quality: 88, chromaSubsampling: '4:4:4' })` pode ser reduzido (ex.: `quality: 75` para cor e `80` para normal) para diminuir ainda mais o download.
3. **Contagem de triângulos (`alvo`)**:
   - Em `bilili.mjs` (`alvo:{body:17000,belly:5200,paw_f:5000,paw_b:5600,tail:2600,head:19000}`) e `zilu.mjs` (`alvo:{body:19000,paw_f:4800,paw_b:5600,tail:4600,head:19000}`), reduza os valores de `alvo` proporcionalmente (ex.: 40%–50%) antes de rodar `roda.sh`.
   - Em `barata.mjs` e `itens.mjs`, ajuste o segundo argumento de `fazMalha(S, alvo)` (ex.: areia `15000`, pazinha `5000`, peixinho `900`, abdome `2800`, pernas `2200`).
   - Depois de exportar, rode `node nos.mjs` e `node confere.mjs` para confirmar que os pivôs, malhas fechadas e contato com o chão (`Y = 0`) continuam intactos.
   - *(Pós-processamento opcional)*: para entrega em produção mobile, pode-se também aplicar `gltf-transform` (Draco/Meshopt ou redução de vértices preservando `nodes`) sobre cópias em uma pasta separada, mantendo os `.GLB` mestre em `public/assets/models/` intactos.
