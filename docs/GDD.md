# Gatas em Ação — Game Design Document (GDD)

Versão 1.1 para computador e celular, com publicação no GitHub Pages.

O jogo usa Vite 6, Three.js, WebGL 2, GLSL, Web Audio API e C++17 compilado para WebAssembly.

---

## 1. Visão Geral do Jogo

**Gatas em Ação** é um jogo 3D de ação e plataforma em terceira pessoa estrelado por **Bilili** e **Ziluzinha**, duas gatas com físicos, animações e estilos de combate distintos que precisam limpar um sobrado de dois andares em Araxá (MG) de uma invasão de **15 baratas** (12 comuns e 3 aladas).

### Pilares de Design
1. **Assimetria real entre personagens:** escolher Bilili ou Ziluzinha muda a velocidade, altura de salto, aceleração, peso, timbre de miado, iluminação da tela inicial, golpe especial e cena de vitória.
2. **Exploração vertical fiel em escala real (metros):** todos os 7 modelos `.GLB` e todos os cômodos/móveis compartilham a mesma escala métrica (`+Y` para cima, `+Z` para frente, base em `Y = 0`), permitindo subir degrau a degrau e saltar sobre mesas, sofás, camas, balcões e arranhadores.
3. **Feedback tátil e audiovisual imediato:** *squash & stretch*, balanço massa-mola da pança, *hitstop*, *screen shake*, ondas de choque GLSL, partículas em GPU e áudio 100% sintetizado em tempo real via Web Audio API.
4. **Acessibilidade e desempenho Desktop + Mobile:** interface responsiva com controles táteis adaptativos, alternância ao vivo entre **Qualidade: Alta / Mobile** e otimização dedicada dos `.GLB` para celulares.

---

## 2. Personagens Jogáveis

### 2.1 Bilili — A Caça-Baratas Pesada
- **Perfil:** Gata frajola gordinha, determinada e implacável.
- **Lema:** *"Pesada, sem pressa e sem dó. Quando a pança cai, a sala inteira sente."*
- **Modelo 3D:** `bilili.glb` (`0.2385 × 0.4354 × 0.6147 m`, 13 nós articulados incluindo nó dedicado `belly`).
- **Identidade visual e palco:** Paleta rosa-claro (`#ffdfe4` / `#f4738f` / `#cbdc4a`) com iluminação quente de fim de tarde em Araxá.
- **Estilo de jogo:** Controle de área (AoE), empurra objetos com mais força e esmaga múltiplas baratas de uma vez.
- **Pose de vitória:** Deita de barriga para cima no ponto mais livre do cômodo, com a pança respirando, patas relaxadas no ar e cabeça voltada para a câmera.

### 2.2 Ziluzinha — A Acrobata Veloz
- **Perfil:** Gata preta peluda, leve, arisca e acrobática.
- **Lema:** *"Leve, peluda e rápida. Agarra a barata no bote e resolve no chute."*
- **Modelo 3D:** `ziluzinha.glb` (`0.1725 × 0.4435 × 0.5878 m`, 12 nós articulados com cauda cheia em 3 segmentos `tail_base` → `tail_mid` → `tail_tip`).
- **Identidade visual e palco:** Noite verde esmeralda e âmbar (`#06110d` / `#3fd394` / `#eba653`) com luz de lua e *rim-light* destacado no pelo escuro.
- **Estilo de jogo:** Alta mobilidade (**+30,9% mais rápida** e **+35,2% de pulo mais alto** que a Bilili) com eliminação cinematográfica de alvo único.
- **Pose de vitória:** Salta sobre a mureta ensolarada da entrada e se acomoda em pose **"pãozinho"** (patas recolhidas sob o peito, cauda cheia enrolada no corpo e cabeça virada de lado observando o ambiente).

---

## 3. Física e Atributos Comparativos

A simulação avança a **120 Hz**, com gravidade de 12,5 m/s². A grade espacial filtra as caixas próximas antes de resolver o deslocamento em cada eixo. A subida automática vence um degrau de cada vez. Apoios nos móveis e sondas de borda mantêm o corpo na altura da superfície.

| Atributo | Bilili | Ziluzinha | Diferença |
| --- | ---: | ---: | --- |
| Velocidade base | `2,75 m/s` | `3,60 m/s` | **+30,9%** para Ziluzinha |
| Velocidade com Zoomies | `4,50 m/s` | `5,60 m/s` | +24,4% |
| Impulso de pulo (`v₀`) | `5,35 m/s` | `6,22 m/s` | — |
| Altura máxima de pulo (`v₀² / 2g`) | `1,15 m` | `1,55 m` | **+35,2%** para Ziluzinha |
| Pulo com Zoomies | `5,90 m/s` (`1,39 m`) | `6,75 m/s` (`1,82 m`) | +30,9% |
| Aceleração no chão | `17 m/s²` | `31 m/s²` | Resposta ágil na Ziluzinha |
| Peso relativo (`peso`) | `1,00` | `0,45` | Impacto e inércia maiores na Bilili |
| Meia-largura do colisor (`hw`) | `0,150 m` | `0,125 m` | Ziluzinha passa por vãos estreitos |
| Tolerância de borda no ar (`borda`) | `0,21 m` | `0,30 m` | Escalada mais generosa na Ziluzinha |
| Combo Unhada (3 golpes) | `16 / 16 / 26` dano | `13 / 13 / 22` dano | Bilili bate mais forte; Ziluzinha mais rápido (`0,21 s` vs `0,27 s`) |

---

## 4. Combate, inimigos e interações

### 4.1 Ataques e leitura do combate

Os especiais custam 20 de energia. A barra se recupera ao longo do tempo, com ração e com petiscos. Alvos bloqueados por paredes ficam fora da assistência de mira.

- A **Unhada** alterna as patas dianteiras. O arco acompanha o golpe, o terceiro acerto empurra a barata e as garras também atingem objetos.
- Na **Barrigada**, Bilili salta, gira para expor a pança e acelera na descida. Ao tocar o piso ou o tampo do móvel, comprime o corpo e desloca os objetos. O raio de 1,08 m causa entre 32 e 75 de dano. Uma pausa de impacto de cerca de 70 ms, a onda em GLSL, a poeira e o recuo de câmera reforçam o peso.
- No **Coelhinho**, Ziluzinha dá o bote em um alvo a até 2,4 m, rola de costas e o prende ao peito. As patas traseiras dão sete chutes alternados a intervalos de 92 ms. A finalização lança a barata de pernas para cima e Ziluzinha rola de volta às quatro patas. Sem alvo, o bote vira um salto com giro e recupera 10 de energia.

### 4.2 A caçada e o Faro de Bigodes

A fase tem 12 baratas comuns com 30 de vida e três aladas com 75. O movimento das pernas e das antenas acompanha a velocidade. A IA sonda chão, bordas e obstáculos para patrulhar, se esconder, fugir ou atacar. A alada abre as asas e emite um aviso por 0,59 s antes do contra-ataque. Uma barra de vida aparece por alguns instantes após o golpe. A barata abatida é esmagada ou capota antes de desaparecer.

Ao **miar**, a gata revela por 4,5 s as baratas em um raio de 6,5 m e com diferença de altura inferior a 1,6 m. As escondidas saem do abrigo. O **Faro de Bigodes** indica a barata viva mais próxima com uma direção, uma distância e pegadas pulsantes. Se o alvo estiver no outro andar, a indicação guia a gata até a escada e mostra se deve subir ou descer. Quando restam três ou menos, o Faro fica ativo até o fim da caçada.

### 4.3 Itens e objetos soltos

| Interação | Resposta | Efeito |
| --- | --- | --- |
| Tocar em um dos 16 petiscos | Mastigação e som crocante | +15 de vida e +30 de energia |
| Comer em uma das três tigelas | A gata abaixa o focinho e mastiga. A ração volta em 35 s | +40 de vida e +55 de energia |
| Usar a caixa no banheiro | A gata entra, cava por 1,9 s e levanta areia alternando as patas dianteiras | 10 s de Zoomies com velocidade e pulo maiores, contorno luminoso e rastro. Recarga de 25 s |

Há **16 objetos físicos** distribuídos pelos cômodos, entre eles canecas, copos, almofadas, novelos, o controle no sofá, um livro na cômoda e o rolo de papel no banheiro. Corpo, Unhada e Barrigada podem deslocá-los. O objeto gira, quica, faz som conforme o material e entra em repouso. Uma queda forte assusta as baratas com linha de visão a até 2,35 m e desnível de até 1,05 m. A marca de revelação dura pelo menos 3,2 s.

---

## 5. Fase 1 — Casa de dois andares na Área 2 de Araxá

**Térreo, Y = 0 m.** Na sala, os braços arredondados do sofá, as almofadas e a manta separam as superfícies macias da madeira da mesa e do rack. O tapete tem trama e franja. A TV, os vasos com folhas curvas, as esquadrias e a luz filtrada pelas cortinas orientam a exploração. A cozinha reúne mesa, cadeiras, bancada de granito com cuba rebaixada, torneira curva, armários, geladeira de duas portas e fogão com grades e forno de vidro.

**Escada.** As quinas metálicas destacam os degraus cerâmicos. Rodapé, corrimão de madeira e suportes acompanham a subida. A física resolve cada desnível e a câmera suaviza as mudanças de altura. O vão mantém a visão entre os pisos.

**Andar superior, Y = 2,90 m.** O corredor distribui dois quartos e o banheiro. Camas com colchões arredondados, travesseiros e edredons soltos, armários com puxadores e retratos emoldurados distinguem os quartos. O banheiro combina azulejo, box translúcido, chuveiro, pia, espelho planar, vaso, toalha e caixa de areia. Guarnições, rodapés, tomadas, interruptores e luminárias completam o sobrado.

### Materiais e luz

O gerador em `surfaceMaps.js` cria mapas de cor e de dados para cerâmica, madeira, tecido, reboco, azulejo e granito. O relevo usa o canal vermelho e a rugosidade usa o verde da mesma textura de dados. Assim, veios, rejuntes e fibras coincidem nos três mapas.

A luz solar direcional usa sombras PCF suaves. A luz hemisférica, os reflexos de um ambiente interno pré-filtrado com PMREM e a luz indireta preservam os detalhes da pelagem preta. Os reflexos de olhos, focinhos, asas e quitina distinguem os materiais. Feixes, poeira, brilho difuso e a curva ACES entram na composição HDR. A conversão para sRGB ocorre uma vez na saída.

---

## 6. Ficha Técnica dos 7 Modelos `.GLB` (Alta vs. Mobile)

Os sete modelos originais ficam em `public/assets/models/` e as variantes leves em `public/assets/models/mobile/`. Os dois conjuntos preservam a hierarquia, os 50 nós, os pivôs, as cores de vértice e a base em Y = 0. Os ajustes de materiais e animação ocorrem no Three.js. Consulte [MODELS.md](MODELS.md) para o contrato de cada modelo.

| Modelo | Nós | Alta (Tris) | Alta (MB) | Mobile (Tris) | Mobile (MB) | Redução Tris | Instâncias Fase 1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `bilili.glb` | 13 | 92.612 | 3,00 | 27.498 | 0,92 | -70,3% | 1 (ativa ou oculta) |
| `ziluzinha.glb` | 12 | 92.400 | 3,01 | 27.196 | 0,88 | -70,6% | 1 (ativa ou oculta) |
| `barata_comum.glb` | 8 | 14.124 | 0,31 | 2.883 | 0,08 | -79,6% | 12 |
| `barata_alada.glb` | 8 | 17.000 | 0,38 | 3.767 | 0,09 | -77,8% | 3 |
| `caixa_areia.glb` | 4 | 44.304 | 1,01 | 7.084 | 0,17 | -84,0% | 1 |
| `tigela.glb` | 3 | 41.048 | 0,88 | 7.332 | 0,17 | -82,1% | 3 |
| `petisco.glb` | 2 | 16.300 | 0,34 | 1.630 | 0,04 | -90,0% | 16 |
| **Total (arquivos únicos)** | **50** | **317.788** | **8,93 MiB** | **77.390** | **2,35 MiB** | **-75,6%** | — |

A contagem acima soma os arquivos únicos. O total enviado à GPU varia com a câmera, os objetos visíveis, as instâncias, o nível de detalhe e os passes de sombra e reflexão. A escolha de perfil fica salva e pode ser alterada durante a fase.

---

## 7. Controles, animação, câmera e áudio

| Ação | Computador | Celular |
| --- | --- | --- |
| Movimento | WASD ou setas | Analógico esquerdo |
| Câmera | Arrastar ou Q/E, roda para zoom | Arrastar na metade direita |
| Pulo | Espaço | Pular |
| Unhada e especial | J ou clique esquerdo, K/Shift ou clique direito | Unhada e especial da gata |
| Faro e interação | M para miar, F ou E junto a um item | Miar, Comer ou Areia |
| Pausa | Esc ou P | Pausar |

### Poses e câmera

`catRig.js` combina o movimento das quatro patas com a velocidade real. O passo muda de caminhada para trote e corrida, o corpo se inclina nas curvas e escadas e o pulo passa por agachamento, extensão e amortecimento. As gatas respiram, mexem as orelhas e balançam a cauda em repouso. A mola da pança de Bilili e a cauda articulada de Ziluzinha acentuam as diferenças de peso.

A câmera segue o corpo com molas amortecidas. Os testes de obstrução contra paredes, teto e móveis grandes encurtam a distância antes de um obstáculo. O enquadramento se aproxima do agarrão e recua no impacto da Barrigada. Na vitória, a órbita mostra Bilili de barriga para cima ou Ziluzinha em esfinge com a cauda enrolada. A preferência de movimento reduzido atenua os efeitos.

### Som procedural

O primeiro gesto de toque, teclado ou ponteiro ativa a Web Audio API. O botão de som memoriza a escolha. Passos e pousos variam conforme peso, velocidade e superfície, com respostas próprias para cerâmica, madeira e tecidos. A distância e a posição da barata modulam o volume e o panorama dos passos e das asas. Quedas de louça, plástico e papel têm timbres distintos. Miados, golpes, mastigação, cura, escavação, Zoomies, ronronado e fanfarra também são sintetizados durante a partida.

---

## 8. Arquitetura e desempenho

- `src/core/game.js` coordena os estados da partida, tempo e apresentação. `player.js` aplica os comandos à gata e `combat.js` executa a mira, os golpes e os especiais. `physics.js` trata apoio, linha de visão e testes da câmera. `wasmSim.js` liga o jogo ao núcleo C++17 compilado para WebAssembly.
- `native/cpp/sim_core.cpp` resolve a busca de vizinhos em grade, a colisão AABB por eixo, a gravidade, a subida de degraus, a direção das baratas e os quiques. Uma grade de 16 × 12 células e o estado de 29 campos de cada passo são reutilizados. O [contrato de memória](../native/cpp/README.md) descreve tipos, limites e compilação.
- `public/wasm/sim_core.wasm` é versionado e carregado a partir de `import.meta.env.BASE_URL`. Se a API, o download, a compilação ou o contrato de memória falharem, `simKernel.js` executa os mesmos cálculos com buffers tipados. A suíte de paridade compara os campos após cada passo.
- `src/loaders/modelLoader.js` carrega e prepara os materiais dos GLBs. `src/entities/` guarda atributos, poses, IA, itens e objetos. `src/levels/` constrói a casa e os colisores. `src/shaders/` reúne materiais e efeitos. `src/ui/` cuida da interface e dos gestos.
- A renderização agrupa superfícies estáticas por material, elimina o andar oculto quando o vão sai do campo de visão e usa instâncias nas baratas, itens e sombras de contato. As variantes de menor detalhe reduzem o custo à distância. O espelho só entra em cena perto do banheiro. O aquecimento prepara os programas de sombreamento antes da seleção.
- Em **Alta**, o alvo é 60 FPS, com sombras de 2.048 × 2.048 e antisserrilhamento no alvo HDR. Em **Mobile**, a referência de ajuste é 45 FPS, com sombras de 1.024 × 1.024 e menor custo de reflexos e partículas. A resolução da cena responde a janelas de tempo de quadro e preserva a interface. O resultado depende da GPU.
- `npm test`, `npm run test:browser` e `npm run benchmark` verificam a simulação, a integração e o desempenho. Os [comandos de verificação](../README.md#verificação) incluem desenvolvimento e a base publicada.

---

## 9. Roadmap de Evolução

1. **Fase 2 — Quintal à Noite (`level2_quintal_noite`):** já registrada em `levelManager.js`; ambiente externo com muro, varal escalável, jardim, lanternas e foco em baratas aladas noturnas.
2. **Fase 3 — Cozinha Industrial / Padaria Mineira:** desafio de tempo com novas variações de inimigos e bônus de queijo Canastra.
3. **Modo Cooperativo / Revezamento:** alternar entre Bilili e Ziluzinha no meio da caçada para explorar tanto saltos altos quanto golpes em área.
4. **Outras plataformas**. Avaliar uma versão nativa reaproveitando o núcleo C++17 e os testes de paridade.
