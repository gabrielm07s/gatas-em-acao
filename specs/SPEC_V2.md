# Gatas em Ação v2: especificação mestra

Versão da spec: 1. Motor: Godot 4.8 com C++ (GDExtension). Plataformas: Windows e Android.

Os números vivem em [`specs/data/`](data/). Este documento explica as regras. Se um número daqui divergir do JSON, **vale o JSON**.

| Documento | Conteúdo |
| --- | --- |
| [characters.json](data/characters.json) | Atributos, habilidades, clips, IA da parceira e personalidade |
| [enemies.json](data/enemies.json) | 5 arquétipos de barata e a Dona Baratona |
| [levels.json](data/levels.json) | 5 fases, móveis, objetos, puzzles, Petiscos e mapa |
| [dialogues.json](data/dialogues.json) | Cenas, falas curtas e cutscene do chefão |
| [MULTIPLAYER_SYNC.md](MULTIPLAYER_SYNC.md) | Contrato de rede local |
| [ASSET_PIPELINE.md](ASSET_PIPELINE.md) | Etapas B e C no Blender |
| [ENV_CHECK.md](ENV_CHECK.md) | Ferramentas instaladas e pendentes |

## 1. Escopo e etapas

| Etapa | Entrega | Pronta quando |
| --- | --- | --- |
| **A** (esta) | Spec, dados e auditoria | `node specs/validate.mjs` passa |
| **B** | Gatas, baratas e chefão com rig e clips, mais os retratos | Todo clip e retrato listado nos JSONs existe e toca no Godot |
| **C** | Os 5 cenários modelados, com colisor e lightmap | Dá para andar por cada fase, sem gameplay, dentro do orçamento |
| **D** | Core em C++ e jogo completo | Critérios da seção 9 |

Fora do escopo da v2.0: servidor online, mais de 2 jogadores, dublagem, iOS e loja.

A versão web publicada continua intacta. O projeto Godot nasce em `v2/`, sem tocar em `src/`, `public/`, `docs/`, `index.html` nem `vite.config.js`.

## 2. Arquitetura em duas camadas

```text
v2/
  core/            Camada Core: C++ (GDExtension), não conhece gatas nem baratas
    godot-cpp/     submódulo, compilado com api_version=4.8
    src/
    SConstruct     compila a DLL ou o .so e copia specs/data para v2/game/data
  game/            Camada de Conteúdo: projeto Godot
    data/          cópia gerada de specs/data, fora do git
    characters/ enemies/ levels/ ui/ audio/
```

**Regra de dependência:** o Conteúdo usa o Core. O Core nunca cita id, nome ou fase do jogo. Teste rápido: `grep -ri "zilu\|bilili\|barata" v2/core/src` precisa voltar vazio.

### 2.1 Camada Core (C++)

| Classe | Papel | Lê |
| --- | --- | --- |
| `DataRegistry` (singleton) | Carrega os JSONs no boot, confere `schema_version` e entrega structs tipadas. Erro de dado interrompe o boot com o caminho do campo | todos |
| `PetController` (`CharacterBody3D`) | Andar, pular, agarrar borda, subir degrau, passar em fresta, tolerância de pulo | `stats`, `abilities` |
| `PlayerSlot` | Liga um dispositivo de entrada (ou a rede, ou a IA) a um `PetController` | `world.swap` |
| `PartnerAI` | Segue, ajuda, espera no ponto e executa o papel no puzzle | `partner_ai` |
| `AbilitySystem` | Cooldown, energia, janela de acerto e flags das habilidades | `abilities` |
| `DamageResolver` | Aplica a tabela do estado de defesa, transições e retaliação | `defense_states` |
| `EnemyBrain` | Máquina de estados de IA configurada por ficha | `enemies` |
| `BossDirector` | Estágios, invocações, checkpoints e eventos para a barra de vida | `bosses` |
| `KnockableProp` (`RigidBody3D`) | Cutucar, cair, arremessar, quebrar e fazer barulho | `prop_types` |
| `DialogueRunner` | Cenas, falas curtas, cutscenes, pular e avançar | `dialogues` |
| `LevelDirector` | Contagem, puzzles, checkpoints, tempo e dano sofrido | `levels` |
| `RatingSystem` | Calcula os 3 Petiscos e grava o progresso | `petiscos`, `map` |
| `LanSession` | Descoberta, código de sala, entrar e sair | ver contrato de rede |

O Core fala com o Conteúdo por sinais: `damage_dealt`, `defense_state_changed`, `prop_fell`, `character_swapped`, `puzzle_step_done`, `boss_stage_changed`, `level_finished`.

### 2.2 Camada de Conteúdo

- Cenas `.tscn`, GLBs, materiais, áudio e interface. GDScript só para apresentação e colagem de cena.
- Cada nó de fase liga-se ao dado pelo **nome igual ao id** do JSON. Exemplo: o nó `sofa_encosto` é o climbable `sofa_encosto`. No boot da fase, o `LevelDirector` acusa id sem nó e nó sem id.
- Nova fase, personagem ou fala: editar o JSON, criar a cena e rodar o validador. Nada recompila.
- Só exige C++ novo: um tipo de dano, uma flag de habilidade ou um evento de transição que ainda não exista.

### 2.3 Decisões técnicas

| Tema | Decisão | Motivo |
| --- | --- | --- |
| Renderer | Mobile, no PC e no Android | Um visual só para ajustar. Suporta e gera lightmap. A GPU deste PC é integrada |
| Física | Jolt, a 60 Hz, com interpolação ligada | Pilhas de objetos estáveis. 60 Hz cabe no celular |
| Escala | 1 unidade = 1 metro, +Y para cima | Igual aos GLBs atuais |
| Gravidade | 12,5 m/s² | Mantém o pulo da v1 |
| Impulso do pulo | `v0 = sqrt(2 * gravidade * jump_height_m)` | O JSON guarda a altura, que é o que o cenário precisa |
| Save | `user://save.json`, versão e escrita em arquivo temporário seguida de troca | Não corrompe se o celular matar o app |

## 3. Referências aplicadas

| Referência | O que entra no jogo | Onde |
| --- | --- | --- |
| **Jogos LEGO** | Troca instantânea, parceira IA, entrar e sair no meio da fase, objetos quebráveis, humor físico, desmaio sem fim de jogo | `world.swap`, `partner_ai`, `world.knockout` |
| **It Takes Two** | Cada gata tem verbos exclusivos, todo puzzle exige as duas e o diálogo é de intriga | `abilities`, `puzzles`, `duo_dynamic` |
| **Stray** | Câmera na altura do gato, rota vertical pelos móveis, derrubar com a pata, miar para o mundo reagir | `climbables`, `derrubar_com_pata`, `miado` |
| **Crash / Mario 3D** | Mapa de fases, 3 Petiscos, quique no inimigo, chefão com entrada de cinema e barra no topo | `map`, `petiscos`, `bosses` |

## 4. Personagens

### 4.1 Quem são

| | **Ziluzinha (Zilu)** | **Belinha (Bilili)** |
| --- | --- | --- |
| Id no código | `ziluzinha` | `bilili` |
| Traços | Dramática, mandona, preguiçosa e cheia de pose | Preguiçosa no cochilo, elétrica, curiosa e provocadora na ação |
| Vida | 90 | 120 |
| Massa | 2,7 kg | 6,0 kg |
| Velocidade | 3,60 m/s (**+30,9%**) | 2,75 m/s |
| Pulo | 1,603 m (**+40%**) | 1,145 m |
| Básico | Arranhão Veloz: 13/13/22, cerca de 49 de dano por segundo | Unhada Dupla: 16/16/26, cerca de 44 |
| Especial | **Coelhinho**: agarra um alvo, rola de costas e chuta. 116 no total | **Barrigada Sísmica**: área de 1,08 m, 75 no centro e 32 na borda |
| Exclusivos | Passagem Estreita, Bote Aéreo | Empurrão Pesado, Tapa Arremessador |

O nome exibido é **Belinha**. O id continua `bilili` para casar com `bilili.glb` e com o código da v1.

### 4.2 Assimetria que vale no cenário

- **Só a Zilu:** frestas a partir de 0,26 × 0,22 m, degraus entre 1,10 m e 1,55 m, alvos no ar com o Bote Aéreo.
- **Só a Belinha:** objetos de até 40 kg, quebrar casca com a Barrigada, arremessar com mira.
- **As duas:** todo cômodo e toda barata. Nenhuma gata fica presa sem a outra, exceto nos puzzles de dupla.
- O validador confere cada degrau contra a altura real do pulo, com margem de 5 cm.

### 4.3 Troca e parceira IA

- Um botão troca de gata em qualquer momento fora de cutscene. Recarga de 0,4 s, câmera em 0,25 s, velocidade preservada.
- A IA causa e recebe metade do dano, usa no máximo um especial a cada 10 s, respeita as imunidades e nunca finaliza a última barata nem resolve puzzle sozinha.
- Se travar por 3 s ou ficar a mais de 8 m, a IA se teleporta fora da câmera.
- Em puzzle, a IA vai ao ponto dela quando a jogadora assume o outro papel. Depois de 25 s parada, dá uma dica.
- Desmaio: volta em 4 s ao lado da parceira com 60% da vida. Se as duas caírem, a fase recomeça do último checkpoint, com o dano já causado mantido.

### 4.4 Intriga

As duas não se dão muito bem e só cooperam porque barata é pior. Regras de roteiro em `duo_dynamic`: toda cena tem farpa, a farpa mira comportamento e nunca humilha, elogio só sai disfarçado de reclamação. A intriga diminui um pouco por fase, sem sumir.

Falas de troca tocam em 35% das trocas, com pelo menos 20 s entre elas, para não cansar.

## 5. Combate

**Regra central:** Barrigada e Coelhinho não resolvem tudo. Cada arquétipo começa num estado de defesa e o golpe certo muda esse estado.

`dano final = dano base × multiplicador do estado atual`. Multiplicador 0 é imunidade: som seco, faísca cinza, nenhum número na tela. A transição de estado acontece mesmo com dano 0.

### 5.1 Matriz no estado inicial ou mais perigoso

| Golpe | Comum | Cascuda (blindada) | Voadora (voando) | Entocada (na toca) | Tóxica (inflada) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Unhas | 1 | **0** | 0,5 | **0** | 0,5 e respinga |
| Coelhinho | 1 | **0** e se machuca | **0** | **0** | **0** e envenena |
| Bote Aéreo | 1 | **0** | **2** e derruba | **0** | 0,5 e respinga |
| Barrigada | 1 | 0,25 e **quebra a casca** | **0** | **0** | 0,25 e solta nuvem |
| Empurrão | 0,5 | 0 e **vira de costas** | 0 | 0 | 0,25 |
| Objeto | 1,5 | 0,5 e **quebra a casca** | 1,5 e derruba | 0, mas o barulho expõe | **3** |
| Miado Sônico | 0,25 | 0 | 0,25 e derruba | 0 e **expõe** | 0,25 e **murcha** |

A tabela completa de cada estado, com durações, está em `defense_states`.

### 5.2 Contra-jogo

| Arquétipo | Abre a defesa | Finaliza melhor | Erro que pune |
| --- | --- | --- | --- |
| **Comum** | Não precisa | Qualquer golpe | Barrigada de longe: o grupo se espalha |
| **Cascuda** | Barrigada, Empurrão ou objeto pesado | Coelhinho nela virada (×2) | Coelhinho na casca: 6 de dano na Zilu |
| **Voadora** | Bote Aéreo, objeto, Miado Sônico ou tremer o móvel | Qualquer especial com ela no chão | Barrigada com ela no ar |
| **Entocada** | Miado Sônico, barulho ou luz | Coelhinho (×2) em até 4 s | Barrigada: ela volta para a toca |
| **Tóxica** | Miado Sônico, que a murcha por 5 s | Objeto de longe (×3) | Coelhinho: 18 de dano. Barrigada: nuvem |

### 5.3 Mecânicas de apoio

- **Caixa de Areia Rosa (Zoomies):** cavar por 1,9 s dá 10 s de velocidade e pulo maiores para quem cavou. A caixa recarrega em 25 s. Não muda imunidades.
- **Faro de Bigodes:** toque curto no miado. Marca baratas a até 6,5 m por 4,5 s, inclusive a Entocada, sem expor. Com 3 ou menos restantes, fica sempre ativo.
- **Miado Sônico:** segurar o miado por 0,5 s. Custa 15 de energia e recarrega em 8 s. O da Zilu é longo e estreito, o da Belinha é curto e largo.
- **Dueto Sônico:** as duas miam com até 1,2 s de diferença. Limpa o gás em 5 m e dobra a duração do efeito. A IA responde sozinha.

## 6. Dona Baratona

Fase 5, sem outras caçadas. Vida total 2.400, em três estágios. A barra fica **no topo da tela**, com nome, título e três segmentos, e só aparece depois da cutscene.

| Estágio | Vida | Como abrir | Janela |
| --- | ---: | --- | --- |
| 1. Taxa de Condomínio | 750 | Duas Barrigadas na carapaça ou fazê-la bater num caixote | 6 s |
| 2. Barata de Luxo Também Voa | 800 | Dois Botes Aéreos, três objetos ou derrubar o lustre | 6 s |
| 3. Chilique Final | 850 | Dueto Sônico ou dois Miados Sônicos | 7 s |

- **Apresentação** (`chefao_apresentacao`): plano geral escuro, câmera sobe das patas à coroa, banner "DONA BARATONA, A Rainha do Ralo", farpa da dupla, rugido e barra enchendo. Pode ser pulada.
- Entre estágios: 3 s de invulnerabilidade, checkpoint e 30 de vida para cada gata.
- Meta de ritmo: cerca de 3 janelas por estágio. É hipótese de balanceamento, a ajustar com teste jogado.

## 7. Campanha

| # | Fase | Baratas | Ensina | Tempo-alvo | Dano máximo |
| ---: | --- | ---: | --- | ---: | ---: |
| 1 | Casa da Área 2 de Araxá | 15 | Troca, objetos, Faro, Zoomies | 5:00 | 60 |
| 2 | Casa da Vó | 18 | Cascuda, arremesso, empurrar móveis | 6:00 | 75 |
| 3 | Apartamento Moderno | 21 | Tóxica, Miado Sônico, robô aspirador | 7:00 | 90 |
| 4 | Casarão Antigo | 25 | Luz e escuro, puzzles em dois andares | 9:00 | 110 |
| 5 | Covil da Barata Rainha | Chefão | Tudo junto | 5:30 | 120 |

### 7.1 Fase 1: remoção obrigatória do pilar de pedra

O sobrado da v1 **não volta com o bloco de alvenaria interno**. No código da v1 não existe nada chamado "pilar". O bloco que corresponde à descrição é a `mureta` ([level1_casa_araxa.js:530](../src/levels/level1_casa_araxa.js)): 0,46 × 0,74 × 1,45 m, em x 4,945 e z 6,22, entre a porta da rua e a sala.

- Não modelar, não criar colisor e não trocar por outro bloco.
- A pose de vitória da Ziluzinha acontecia em cima dela ([game.js:706](../src/core/game.js)). O palco novo é o encosto do sofá, sob a janela.
- O validador falha se algum móvel ou objeto da Fase 1 tiver `pilar`, `mureta` ou `coluna` no nome.

O resto da planta, os 16 objetos soltos e as 15 posições de barata vêm da v1. As três que já nasciam escondidas viraram Entocadas.

### 7.2 Mapa da Vizinhança e Petiscos

- Depois de cada fase, o jogo volta ao mapa com as 5 casas. Uma casa abre quando a anterior tem o Petisco 1.
- **Petisco 1:** concluir. **Petisco 2:** tempo-alvo, com o relógio parado em diálogo e cutscene. **Petisco 3:** ficar no limite de dano **ou** achar o petisco dourado escondido.
- Só conta o dano em gata controlada por gente.
- O melhor resultado fica salvo. Rejogar nunca tira Petisco.
- `Petisco` é a medalha. O consumível que cura, feito com `petisco.glb`, chama-se `petisquinho`.

### 7.3 Adicionar uma fase

1. Acrescentar o objeto em `levels` com `order` igual a `extension.next_order` e atualizar esse campo.
2. Escrever as cenas de abertura e encerramento em `dialogues.json`.
3. Rodar `node specs/validate.mjs`.
4. Modelar conforme o [ASSET_PIPELINE.md](ASSET_PIPELINE.md) e criar a cena com nós de mesmo id.

## 8. Diálogos e interface

- Caixa de diálogo com retrato expressivo e nome. Até 110 caracteres por fala.
- Cada linha tem a chave `<bloco>.<índice>`, usada para tradução e voz futuras.
- Fala curta (bark) nunca trava o controle nem cobre os botões de toque.
- Barra de vida e energia por gata, contador de baratas, barra do chefão no topo.
- Toque: analógico à esquerda. À direita, pular, atacar, especial, interagir, miar e trocar. Alvos de pelo menos 48 dp e botões reposicionáveis.
- Acessibilidade: legendas sempre ligadas, tremor de câmera ajustável, marcador com forma além da cor.

## 9. Critérios de aceite da Etapa D

| Sistema | Aceite |
| --- | --- |
| Dados | Mudar a vida da Cascuda no JSON altera o jogo sem recompilar |
| Movimento | Altura de pulo medida no motor fica a até 2 cm do JSON |
| Troca | 100 trocas seguidas, com pulo e ataque no meio, sem travar nem atravessar parede |
| Combate | Teste automático percorre todos os estados e golpes e bate com os multiplicadores |
| IA | Completa as 5 fases com uma pessoa só, sem ficar presa por mais de 3 s |
| Chefão | Os 3 estágios caem no solo e em dupla, e a barra acompanha a vida |
| Co-op | Entrar e sair 10 vezes na mesma fase, sem reiniciar nem duplicar gata |
| Desempenho | 60 FPS neste PC (UHD 630) em 1080p. No Android, 30 FPS estáveis no aparelho de referência, ainda a definir |

## 10. Diferenças em relação ao GDD da v1

| Tema | v1 | v2 |
| --- | --- | --- |
| Nome | Bilili | Belinha, apelido Bilili |
| Personalidade da Bilili | Determinada e implacável | Preguiçosa no cochilo, elétrica, curiosa e provocadora |
| Personalidade da Zilu | Arisca e acrobática | Dramática, mandona, preguiçosa e cheia de pose |
| Pulo da Zilu | +35,2% | +40% |
| Vida | 100 para as duas | 90 e 120 |
| Especiais | Só custo de energia | Energia e cooldown |
| Voadora | 75 de vida, sem imunidade | 50 de vida, com estados de defesa |
| Fases 2 e 3 | Quintal à Noite e Padaria | Casa da Vó e Apartamento Moderno |

Os números novos são ponto de partida. O balanceamento final sai de teste jogado na Etapa D, sempre editando o JSON.
