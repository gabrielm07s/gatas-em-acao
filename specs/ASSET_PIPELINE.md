# Pipeline 3D: Etapas B e C

Objetivo: trocar o visual geométrico por personagens animados e cenários modelados, **antes** de programar as interações. Ferramenta: Blender 4.5 LTS.

## 1. Ponto de partida

Os 7 GLBs foram inspecionados em 26/12/2026:

| Arquivo | Triângulos | Nós | Armature | Animações | Situação |
| --- | ---: | ---: | ---: | ---: | --- |
| `bilili.glb` | 92.612 | 13 | 0 | 0 | Reaproveitar e fazer rig |
| `ziluzinha.glb` | 92.400 | 12 | 0 | 0 | Reaproveitar e fazer rig |
| `barata_comum.glb` | 14.124 | 8 | 0 | 0 | Reaproveitar e fazer rig |
| `barata_alada.glb` | 17.000 | 8 | 0 | 0 | Reaproveitar e fazer rig |
| `caixa_areia.glb`, `tigela.glb`, `petisco.glb` | 101.652 | 9 | 0 | 0 | Usar como estão. A pazinha já é nó separado |

- As gatas usam atlas JPEG de 2048². As baratas usam cor por vértice e `KHR_materials_clearcoat`.
- Hoje cada pata, orelha e segmento de cauda é uma **malha rígida separada**, movida por código. Por isso o corpo parece de blocos.
- As versões leves em `public/assets/models/mobile/` (cerca de 27 mil triângulos por gata) servem de LOD.
- Teste feito: `bilili.glb` e `barata_comum.glb` importam e exportam no Blender 4.5.10 sem erro. O importador descarta 6 triângulos degenerados da Belinha.

**Os originais em `public/assets/models/` nunca são sobrescritos.** Eles pertencem à versão web.

## 2. Pastas e nomes

```text
v2/assets_src/            fontes .blend, texturas e áudio de trabalho (Git LFS)
  characters/<id>/<id>.blend
  levels/<id_da_fase>/<id_da_fase>.blend
  kit/                    peças usadas em mais de uma fase
v2/game/                  só o que o Godot importa: .glb, .webp, .tscn
```

- Nomes em `snake_case`, sem acento. Objeto de cenário usa **o mesmo id do JSON**.
- 1 unidade = 1 metro. No GLB, +Y para cima, frente em +Z e base em Y = 0.
- Aplicar escala e rotação (`Ctrl+A`) antes de exportar.
- O `git-lfs` já está instalado. Conferir a cota do GitHub antes de subir os `.blend`.

## 3. Etapa B: personagens

### 3.1 Rig das gatas

1. Importar o GLB num `.blend` novo e guardar as posições dos nós. Elas viram as articulações.
2. Juntar as malhas do corpo, preservando UV e materiais. Olhos, sino e bigodes ficam separados, presos a um osso.
3. Criar a armature: até **40 ossos** e **4 influências por vértice**.

| Grupo | Ossos | Origem no GLB |
| --- | --- | --- |
| Tronco | `root`, `pelvis`, `spine_01`, `spine_02`, `chest` | `root`, `body` |
| Cabeça | `neck`, `head`, `jaw`, `ear_l`, `ear_r`, `lid_l`, `lid_r`, `lid_low_l`, `lid_low_r` | `head`, `ear_l`, `ear_r` |
| Cauda | `tail_01` a `tail_08` | `tail_base`, `tail_mid`, `tail_tip` |
| Patas dianteiras | `scapula`, `upper`, `lower`, `paw_f`, com `_l` e `_r` | `paw_fl`, `paw_fr` |
| Patas traseiras | `thigh`, `shin`, `hock`, `paw_b`, com `_l` e `_r` | `paw_bl`, `paw_br` |
| Só Belinha | `belly` | `belly` |

4. Peso automático e correção manual em ombro, quadril, pescoço e base da cauda. Nas emendas, os dois lados recebem os **mesmos pesos**, para não abrir fresta.
5. Se ainda aparecer costura na corrida ou no Coelhinho, refazer a topologia só daquela junta e transferir a cor da textura.
6. Fazer as versões reduzidas depois dos pesos, para herdarem o rig.

Os pilotos rodam sem interface. A base comum é [gata.py](../v2/assets_src/characters/gata.py) e cada gata tem só juntas, pesos e clips: [Ziluzinha](../v2/assets_src/characters/ziluzinha/rig_ziluzinha.py) (38 ossos) e [Belinha](../v2/assets_src/characters/bilili/rig_bilili.py) (39, com `belly`, que balança e achata por escala). Os clips que as duas dividem ficam em [comuns.py](../v2/assets_src/characters/comuns.py). O script abre a boca cortando o pelo na linha já esculpida e acrescenta céu da boca, língua, dentes e pálpebras, com as medidas de `FACE` em cada gata. O `.blend` sai em `build/`, fora do git, pois o script o recria. `previa.py`, `valida_godot.py` e `video_godot.py`, na mesma pasta, geram a folha, conferem a importação e gravam o vídeo.

As duas gatas usam **os mesmos nomes de osso**. As proporções mudam, então cada uma tem seus clips. Compartilhar um clip só vale como rascunho.

### 3.2 Clips

A lista, a duração e o loop vêm de `animation_clips` em [characters.json](data/characters.json). Nome da Action no Blender = nome do clip.

| Grupo | Clips |
| --- | --- |
| Base, obrigatórios | `idle`, `walk`, `run`, `jump_start`, `jump_air`, `jump_land`, `basic_attack`, `special_attack`, `interact_eat`, `interact_litter`, `meow`, `hurt`, `dialogue_talk`, `victory` |
| As duas, extras | `faint`, `nap` |
| Só Zilu | `crawl` (Passagem Estreita), `pounce` (Bote Aéreo) |
| Só Belinha | `push` (Empurrão Pesado), `swat` (Tapa Arremessador) |

- 60 quadros por segundo, porque durações como 0,45 s e 0,15 s não fecham em 30. Animação **no lugar**, sem deslocar o `root`. Quem move é o código.
- `events` viram marcadores no quadro do impacto. O segundo de cada um está em `clip_events`, por gata, em `characters.json`. O dano usa o tempo do JSON e a animação se ajusta a ele.
- `basic_attack` tem três golpes em um clip, com cortes em `hit_1`, `hit_2` e `hit_3`.
- Loop, eventos e nomes são aplicados na importação por um `EditorScenePostImport` que lê o JSON.
- **Peso e atitude:** a Zilu para com pose e queixo erguido. A Belinha balança a barriga com atraso e nunca fica imóvel, salvo em `nap`.

Ordem de produção: `idle`, `walk`, `run`, pulo, `basic_attack`, `special_attack`. Validar no Godot antes de animar o resto.

### 3.3 Baratas

| Modelo | Como fazer |
| --- | --- |
| `barata_comum.glb` | Rig de 21 ossos: corpo, cabeça, 2 antenas em 2 segmentos, 2 asas, 6 patas com joelho |
| `barata_alada.glb` | Mesmo rig, com um par de asas de trás, que dobra por escala (23 ossos) |
| `barata_cascuda.glb` (nova) | Partir da comum. Malhas `casca_inteira` e `casca_rachada`: o jogo mostra uma por vez |
| `barata_entocada.glb` (nova) | Partir da comum. Mais achatada, cor de rodapé e antenas longas |
| `barata_toxica.glb` (nova) | Partir da comum. Malha `bolsa` com shape key `inflada` de 0 a 1. O Godot importa em 0: o jogo liga em 1 no estado inicial |

Feitas por [baratas.py](../v2/assets_src/enemies/baratas.py), com saída em `v2/game/enemies/`. Os 16 ossos do plano viraram cerca de 20, porque a pata precisa de joelho para andar e encolher.

Duração e loop em `animation_clips` de [enemies.json](data/enemies.json). Clips comuns: `idle`, `walk`, `run`, `attack`, `stunned`, `flipped`, `held`, `die`. A alada acrescenta `takeoff`, `fly` e `land`. A silhueta precisa distinguir as cinco **sem depender da cor**.

### 3.4 Dona Baratona

- Tamanho: 1,30 m de comprimento e 0,80 m de altura, o dobro das gatas.
- Visual: coroa de tampinha, colar de argolas de latinha, carapaça de tampas de garrafa, batom e pose de síndica.
- Cor: inseto roxo-ameixa com laquê lilás. Evitar pele marrom com lábios grandes e vermelhos, que lembra caricatura racista.
- Malhas do GLB: `corpo`, `coroa`, `carapaca_inteira`, `carapaca_rachada` e `asas`. O jogo mostra uma carapaça por vez no estágio 1 e as asas a partir do 2. A shape key `inflada`, em `corpo` e `asas`, vale para o estágio 3.
- A carapaça solta fica em `dona_baratona_carapaca_solta.glb`: duas metades e uma tampinha avulsa, que também serve à chuva de tampinhas.
- Rig de 48 ossos, com mandíbula, cantos da boca, olhos, pálpebras e sobrancelhas para as falas.
- Feita por [dona_baratona.py](../v2/assets_src/enemies/dona_baratona.py), com saída em `v2/game/enemies/`.
- Clips: `animation_clips` de `dona_baratona` em [enemies.json](data/enemies.json). `clip_overrides` troca a duração dos clips que ela divide com as baratas.

### 3.5 Retratos de diálogo

Renderizados no Blender a partir do **modelo com rig**, para bater com o jogo. Imagem de 512 × 512 em WebP com transparência, busto, luz igual para todos. Nome: `retrato_<id>_<emoção>.webp`, em `v2/game/portraits/`. Feitos por [retratos.py](../v2/assets_src/characters/retratos.py). O validador confere se toda emoção usada numa fala tem retrato.

A Zilu fica à esquerda da caixa e olha para a direita. Belinha e Dona Baratona ficam à direita e olham para a esquerda.

Emoções usadas hoje no roteiro (16 imagens):

| Personagem | Emoções |
| --- | --- |
| Ziluzinha (8) | `neutra`, `pose`, `brava`, `ofendida`, `sono`, `animada`, `assustada`, `orgulhosa` |
| Belinha (6) | `neutra`, `provocando`, `curiosa`, `animada`, `sono`, `orgulhosa` |
| Dona Baratona (2) | `brava`, `ofendida` |

Se faltar um retrato, o jogo usa `neutra` ou, na falta dela, o primeiro da lista, e avisa no console.

### 3.6 Saída da Etapa B

- [x] Todos os clips de `characters.json` e `enemies.json` tocam no Godot.
- [x] Sem fresta visível nas juntas em `run`, `special_attack` e `victory`.
- [x] Patas a até 1 cm do chão em `idle` e `walk`.
- [x] 16 retratos exportados.
- [ ] Triângulos dentro do orçamento da seção 5. Acima da meta: gatas (47,8 mil no PC e 27,9 mil no celular) e Barata Voadora (17 mil no PC).

## 4. Etapa C: cenários

### 4.1 Ordem para cada fase

1. **Blockout** com caixas nas medidas de `rooms` e `climbables`. Andar com cápsulas do tamanho das duas gatas e testar cada degrau.
2. Gravar em `levels.json` as posições que faltam (Fases 2 a 5) e rodar `node specs/validate.mjs`.
3. **Modelar** as peças modulares e os móveis de destaque.
4. **Materiais PBR**, UV2 e colisores.
5. Exportar, montar a cena no Godot e gerar o lightmap.
6. Medir no PC e no celular. Só então começa a próxima fase.

A Fase 1 vai primeiro porque a planta já existe. **O pilar de pedra (a `mureta` da v1) não é modelado.**

**Fase 1 feita por script**, sem interface, em [level1_casa_araxa](../v2/assets_src/levels/level1_casa_araxa/). O kit comum às fases é [kit.py](../v2/assets_src/levels/kit.py), as texturas saem de [texturas.py](../v2/assets_src/levels/texturas.py) e os materiais do Godot de [materiais.py](../v2/assets_src/levels/materiais.py).

```powershell
blender -b --factory-startup --python v2/assets_src/levels/texturas.py -- v2/game/levels/level1_casa_araxa/texturas
```

```powershell
blender -b --factory-startup --python v2/assets_src/levels/level1_casa_araxa/modela.py
```

```powershell
python v2/assets_src/levels/level1_casa_araxa/godot_fase1.py importa monta assa valida folha video
```

**Fase 2 no mesmo molde**, em [level2_casa_da_vo](../v2/assets_src/levels/level2_casa_da_vo/). Reaproveita o kit, as paredes, janelas, portas e a cadeira da Fase 1 por `import`, e as texturas comuns pelo caminho `res://` dela. As texturas próprias saem de `texturas_vo.py`.

```powershell
blender -b --factory-startup --python v2/assets_src/levels/level2_casa_da_vo/texturas_vo.py -- v2/game/levels/level2_casa_da_vo/texturas
```

```powershell
blender -b --factory-startup --python v2/assets_src/levels/level2_casa_da_vo/modela.py
```

```powershell
python v2/assets_src/levels/level2_casa_da_vo/godot_fase2.py importa monta assa valida folha video mede
```

- A validação da Fase 2 também pula de verdade cada degrau com as duas cápsulas, anda pelas prateleiras e testa as rotas de voo.
- O forro é uma face só: sem uma tampa sólida em cima, o sol vaza pelo vão das telhas.
- **Malha mudou, lightmap venceu.** Qualquer mudança em `level1_casa.glb` troca as UV2 e exige `assa` de novo.
- O Godot não gera lightmap por script. O passo `assa` abre o editor, aperta o botão e fecha sozinho.
- Quatro GLBs por fase: `casa` (com lightmap), `leves` (cortinas, vidros e folhas, iluminados pelas sondas), `exterior` e `colisores`. Cada objeto derrubável tem o seu GLB em `props/`.
- As sondas de reflexo somam lightmap e lâmpadas e saem claras demais. Na Fase 1 a intensidade é 0,40, e 0,62 no banheiro.

**Fase 3** em [level3_apartamento](../v2/assets_src/levels/level3_apartamento/), com as texturas próprias em `texturas_ap.py`.

```powershell
blender -b --factory-startup --python v2/assets_src/levels/level3_apartamento/texturas_ap.py -- v2/game/levels/level3_apartamento/texturas
```

```powershell
blender -b --factory-startup --python v2/assets_src/levels/level3_apartamento/modela.py
```

```powershell
python v2/assets_src/levels/level3_apartamento/godot_fase3.py importa monta assa valida folha video mede
```

- A Fase 3 não tem GLB de colisores: a cena cria um `StaticBody3D` por id, com os dados do apoio em metadata.
- O robô é o ator `robo_aspirador.tscn`, com a ronda no `Path3D` `rota_robo_aspirador`. A base e a porta do quarto são `AnimatableBody3D` próprios.
- Há duas malhas de navegação: a das gatas, ativa, e a das baratas (`navigation_layers` 2), que passa sob os móveis e fica desligada até a Etapa D dar um mapa a ela.

**Fase 4** em [level4_casarao](../v2/assets_src/levels/level4_casarao/), com as texturas próprias em `texturas_cas.py`.

```powershell
blender -b --factory-startup --python v2/assets_src/levels/level4_casarao/texturas_cas.py -- v2/game/levels/level4_casarao/texturas
```

```powershell
blender -b --factory-startup --python v2/assets_src/levels/level4_casarao/modela.py
```

```powershell
python v2/assets_src/levels/level4_casarao/godot_fase4.py importa monta assa valida legivel folha video mede
```

- Os lençóis são simulados com o tecido do Blender (`lencol.py`) e ficam em cache em `build/lencois/`.
- Só o luar projeta sombra. Lampiões, brasas e abajur vão para o lightmap. As lâmpadas dos interruptores são dinâmicas, sem sombra, e acendem pelo grupo `luz_<id do interruptor>`.
- Cada cômodo tem a sua camada de desenho (`camada_de_luz` na metadata do `Area3D`). A Etapa D põe os atores nela ao trocar de cômodo: sem isso, a lâmpada do andar de baixo atravessa o piso.
- `visibilidade.gd` mostra só os cômodos que a câmera alcança. O corte por oclusão não descarta malhas do tamanho de um cômodo acima ou abaixo da câmera, e os três andares eram desenhados sempre. As lajes e paredes que seguram o luar ficam em `casca`, que nunca é escondida.
- `mecanismos/` guarda as peças dos puzzles no estado inicial, com o estado resolvido em metadata: `giro_z_baixada`, `giro_y_aberta` e `y_no_sotao`.
- A navegação das gatas cobre porão, escada, térreo e sótão numa região só. As duas `NavigationLink3D` (escada do sótão e monta-cargas) começam desligadas.
- `legivel` fotografa a Ziluzinha nos cantos mais escuros, com e sem ela, e reprova contraste abaixo de 0,35 contra o fundo.

**Fase 5** em [level5_covil](../v2/assets_src/levels/level5_covil/), com as texturas próprias em `texturas_cov.py`.

```powershell
blender -b --factory-startup --python v2/assets_src/levels/level5_covil/texturas_cov.py -- v2/game/levels/level5_covil/texturas
```

```powershell
blender -b --factory-startup --python v2/assets_src/levels/level5_covil/modela.py
```

```powershell
python v2/assets_src/levels/level5_covil/godot_fase5.py importa monta assa valida legivel folha video mede
```

- O ralo e a claraboia ficam no mesmo eixo, em (11, 6). O feixe é um `SpotLight3D` acima da grade do teto: é a única luz com sombra e desenha as barras no piso.
- Num raio de 3,25 m em volta do ralo não há nenhum colisor. As tampinhas e moedas do piso têm menos de 2 cm e são só visuais.
- Os 7 apoios de `levels.json` levam o grupo `climbable`. As estantes, a bancada, os tambores e os canos usam as mesmas alturas, no grupo `apoio_de_cenario`, com `top_m`, `access` e `from` em metadata.
- `caixote_norte` e `caixote_sul` estão no grupo `boss_crate`, o alvo da investida.
- O lustre é um corpo só, com malha, luz e colisor, e origem no centro do tampo. A Etapa D pode descer o conjunto inteiro. As correntes ficam no teto.
- `mecanismos/portao_de_grade` começa erguido e guarda `y_aberto` e `y_fechado`.
- Há três malhas de navegação: gatas, ativa; crias (`navigation_layers` 2) e Dona Baratona (`navigation_layers` 4, raio de 0,50 m), desligadas até a Etapa D dar um mapa a cada uma.
- As crias têm marcadores próprios em `marcadores/invocacoes`, fora de `marcadores/baratas`, que o gameplay lê como spawn inicial.
- As câmeras ficam em `marcadores/cutscene`, com `shot`, `alvo` e `fov` em metadata. Os nomes de tomada são os de `dialogues.json`.

### 4.2 Kit modular

- Grade de 0,5 m. Paredes de 0,14 m de espessura, no pé-direito de cada piso.
- Peças: parede lisa, com porta, com janela, canto, rodapé, forro, piso, degrau e batente.
- Pivô no canto inferior esquerdo da peça, para encaixar sem conta.
- Bordas com chanfro de 3 a 10 mm e normais ponderadas. É o que mais tira o aspecto de caixa.
- Nada de móvel feito só de caixas: tecido com dobra, madeira com desgaste nas quinas, almofada afundada.
- Repetição quebrada com 2 ou 3 variações e sujeira por decal.

| Fase | Identidade | Peças de destaque |
| --- | --- | --- |
| 1. Araxá | Sobrado mineiro, fim de tarde dourado | Escada de cerâmica, sofá, filtro de barro, caixa de areia rosa |
| 2. Casa da Vó | Azulejo antigo, crochê e fogão a lenha | Fogão, prateleiras altas, tanque, muro do quintal |
| 3. Apartamento | Branco, concreto e neon | Estantes suspensas, ilha, robô aspirador |
| 4. Casarão | Madeira escura, lua e poeira | Escadaria, monta-cargas, lustre, quadro de luz |
| 5. Covil | Lixo que virou palácio | Trono de latas, lustre de talheres, caixotes |

### 4.3 Materiais

- Metal/rugosidade do glTF: cor base, normal e ORM (oclusão, rugosidade e metal em R, G e B).
- Densidade: 512 px/m no cenário e 1024 px/m em objeto que a câmera vê de perto.
- Atlas compartilhado por cômodo. Até 8 materiais por cômodo no Android.
- Vidro e gás são os únicos transparentes. Folhas e franjas usam recorte (alpha scissor).
- Conferir na importação se o Godot mantém o verniz (`KHR_materials_clearcoat`) das baratas e da tigela. Se perder, ligar `clearcoat` no material.

### 4.4 Colisores

| Sufixo no Blender | Uso |
| --- | --- |
| `-colonly` | Malha simples só de colisão, para paredes, pisos e escadas |
| `-convcolonly` | Casco convexo só de colisão, para móveis |
| `-navmesh` | Malha de navegação da IA e das baratas |

- Nunca usar a malha visual como colisor (`-col`), salvo em peça com menos de 100 triângulos.
- Tampo de móvel: caixa única, plana, na altura `top_m` do JSON, com tolerância de 1 cm.
- Escada: rampa invisível com os degraus só no visual.
- Fresta da Passagem Estreita: 0,26 m de largura por 0,22 m de altura. O corpo da Belinha tem 0,30 m e não passa.
- Objetos derrubáveis: caixa, cilindro, esfera ou casco de até 32 vértices, com a massa de `prop_types`. Ficam congelados (`freeze`) até a Etapa D.
- A porta emperrada é um corpo próprio, com origem na dobradiça e passagem de gato de 0,264 × 0,225 m.

### 4.5 Luz

- `LightmapGI` para o que não se move, com **UV2** gerado na importação. Densidade de 40 texels por metro: com 20, a sombra borrava as portas dos armários.
- Gatas, baratas e objetos recebem luz das sondas do próprio lightmap.
- Uma luz dinâmica com sombra por cena. No Android, sombra de 1024 px.
- Fase 4: um lightmap com luzes apagadas. As lâmpadas dos interruptores são dinâmicas, sem sombra, até 4 visíveis.
- Gerar lightmap exige o editor com renderer Mobile ou Forward+. Nesta GPU integrada será lento: testar com qualidade baixa e gerar a final uma vez por fase.

## 5. Orçamento

São metas iniciais, a confirmar com medição.

| Item | PC (UHD 630) | Android |
| --- | ---: | ---: |
| Triângulos visíveis | 600 mil | 250 mil |
| Chamadas de desenho | 400 | 150 |
| Memória de textura | 700 MB | 300 MB |
| Gata, LOD0 / LOD1 | 45 mil / 27 mil | 27 mil / 10 mil |
| Barata, LOD0 / LOD1 | 14 mil / 3 mil | 3 mil / 1 mil |
| Dona Baratona | 60 mil | 30 mil |
| Móvel de destaque | até 8 mil | até 3 mil |
| Objeto derrubável | até 1.500 | até 600 |
| Maior textura | 2048 | 1024 |
| Compressão de textura | BC7 | ASTC |

As gatas atuais têm 92 mil triângulos. No PC vale reduzir para 45 mil, com o detalhe em normal map.

## 6. Exportação

`File > Export > glTF 2.0`, formato GLB, com:

- `+Y Up`, só objetos visíveis e modificadores aplicados.
- Personagem: Skinning, Shape Keys e Animation no modo Actions. Limite de 4 influências.
- Cenário: sem animação. Texturas em arquivos separados, para o Godot comprimir.
- Sem Draco.

A exportação roda também sem interface, para repetir sem clique:

```powershell
& "C:\Program Files\Blender Foundation\Blender 4.5\blender.exe" --background arquivo.blend --python exporta.py
```

## 7. Saída da Etapa C, por fase

- [ ] Todo `climbable`, `prop` e cômodo do JSON tem nó com o mesmo id.
- [ ] As duas cápsulas percorrem a fase inteira. A da Belinha não entra nas rotas da Zilu.
- [ ] Nenhum colisor invisível fora do lugar e nenhuma fresta no piso.
- [ ] Fase 1 sem `pilar`, `mureta` ou `coluna`.
- [ ] Lightmap sem manchas nem emendas.
- [ ] Orçamento cumprido na pior vista.
- [ ] Capturas de cada cômodo na altura da câmera das gatas, aprovadas antes da programação.

## Fontes

- [Sufixos de importação do Godot](https://docs.godotengine.org/en/stable/tutorials/assets_pipeline/importing_3d_scenes/node_type_customization.html)
- [Iluminação global](https://docs.godotengine.org/en/stable/tutorials/3d/global_illumination/introduction_to_global_illumination.html) e [comparação de renderers](https://docs.godotengine.org/en/stable/tutorials/rendering/renderers.html)
- [Contrato dos modelos atuais](../docs/MODELS.md)
