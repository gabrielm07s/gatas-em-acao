# Gatas em Ação — Game Design Document (GDD)

**Versão:** 1.0  
**Plataformas:** Web Desktop (teclado + mouse) e Mobile (touch + joystick virtual), 100% gratuito (GitHub Pages / PWA)  
**Stack:** Vite 6 + Three.js (ES Modules) + WebGL2 / GLSL + Web Audio API  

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

A simulação física roda em passo fixo de **120 Hz** (`H = 1/120 s`), gravidade `g = 12,5 m/s²`, colisão AABB por eixos com subida automática de degraus (`step`) e sondas de focinho/traseiro para evitar penetração em paredes.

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

## 4. Combate, Inimigos e Interações

### 4.1 Ataques e Habilidades
- **Unhada (Clique Esq. / `J` / botão Unhada):** combo de 3 golpes alternando patas dianteiras (`paw_fl`/`paw_fr`), com arco GLSL aditivo, assistência suave de mira sem atravessar paredes e arremesso no 3º golpe.
- **Especial da Bilili — Barrigada (Clique Dir. / `K` / `Shift`, custo 20 de Pança):** salto vertical seguido de queda acelerada com impacto em área (`1,08 m`), causando **32 a 75 de dano** (abate baratas comuns em 1 golpe), onda de choque GLSL no piso + distorção radial em tela cheia, *squash & stretch*, arremesso de objetos próximos, *hitstop* (`55–80 ms`) e *screen shake*.
- **Especial da Ziluzinha — Coelhinho (Clique Dir. / `K` / `Shift`, custo 20 de fôlego):** bote teleguiado (`2,4 m`) que agarra a barata (se não houver alvo, vira um salto com giro reembolsando metade do custo). Ao agarrar, Ziluzinha rola de barriga para cima voltada para a câmera, segura o inseto com as patas dianteiras e desfere **7 chutes rápidos alternados** com as patas traseiras (`paw_bl`/`paw_br`), acompanhados de arranhões, cascas, faíscas e um chute final de nocaute (`+60` de dano) que lança a barata quicando de pernas para o ar.
- **Miado Radar (`M` / botão Miar):** sintetizado com formantes próprios por gata; gera onda sonora visual e revela baratas escondidas em um raio de `6,5 m` no mesmo andar durante `4,5 s`, fazendo-as sair dos esconderijos.

### 4.2 Inimigos (15 Baratas na Fase 1)
- **Barata Comum (`barata_comum.glb`, 12 unidades):** `30 HP`, patrulha superfícies sem cair de móveis, foge ao avistar a gata ou contra-ataca com investida rápida (`7` de dano).
- **Barata Alada (`barata_alada.glb`, 3 unidades):** `75 HP`, asas semitransparentes animadas (`wing_l`/`wing_r`), contra-ataca com voo rasante zumbindo em direção à gata (`15` de dano) ou investida terrestre (`12` de dano).
- **Animação de abate:** ao zerar o HP, a barata gira e cai de pernas para o ar com pernas encolhendo/tremendo (`legs_l`/`legs_r`) e desaparece suavemente após o abate.

### 4.3 Itens Interativos
- **Tigelas de Ração (`tigela.glb`, 3 unidades):** 2 na cozinha e 1 no quarto de solteiro. Interagir (`E`/`F` ou botão `Comer`) dispara animação de comer + crocância + ronronado, recupera **+40 HP** e **+55 Energia**; o nó `food` fica oculto por `35 s` até reabastecer.
- **Petiscos (`petisco.glb`, 16 unidades):** flutuam e giram pelo chão e móveis dos dois andares. Coleta automática ao encostar: **+15 HP** e **+30 Energia**.
- **Caixa de Areia Rosa (`caixa_areia.glb`, 1 unidade no banheiro do 2º andar):** interagir (`E`/`F` ou botão `Areia`) ativa animação de cavar com partículas de areia e vibração da pazinha (`scoop`), enche a energia para **100%** e concede o buff **Zoomies** por `10 s` (aumento de velocidade, altura de pulo e recarga rápida de energia, com rastro de estrelas; recarga de `25 s`).

---

## 5. Fase 1 — Casa de Dois Andares (Área 2 de Araxá)

Planta arquitetônica em metros (`12,0 m × 7,0 m`, pé-direito `2,90 m` no térreo e teto em `5,60 m`):

### 1º Andar (`Y = 0,00 m`)
- **Sala de Estar (`X: 0–6,6 m`):** sofá azul-petróleo, poltrona de couro caramelo, tapete geométrico, mesinha de centro (palco 3D da tela inicial), rack com TV aquário, luminária de chão, plantas, quadros temáticos (Bilili e a serra de Araxá) e a **mureta da entrada** (palco da vitória da Ziluzinha).
- **Cozinha (`X: 6,6–12,0 m`):** bancadas de granito, armários superiores/inferiores, fogão 4 bocas, geladeira, pia com torneira, filtro de barro tradicional, mesa de jantar com 5 cadeiras e **queijo Canastra** na tábua, além do cantinho com duas `tigela.glb`.
- **Escada Central (`X: 1,6–5,65 m`, `Z: 0–1,15 m`):** 15 degraus de cerâmica marrom-bege (`0,27 m` de piso × `0,181 m` de espelho) com **frisos escuros emborrachados** e corrimão de madeira — totalmente navegável degrau por degrau.

### 2º Andar (`Y = 2,90 m`)
- **Corredor (`Z: 0–2,4 m`):** guarda-corpo de madeira, passadeira, cômoda e quadros.
- **Quarto 1 — Casal (`X: 0–4,6 m`):** cama de casal com manta canelada verde-acinzentada, criados-mudos com abajur, guarda-roupa 4 portas e cômoda.
- **Banheiro (`X: 4,6–7,3 m`):** azulejos com faixa decorativa, vaso sanitário, gabinete com cuba e espelho, box de vidro com chuveiro e a **`caixa_areia.glb` rosa**.
- **Quarto 2 — Solteiro (`X: 7,3–12,0 m`):** cama de solteiro com manta floral de corações, escrivaninha com computador, cadeira, guarda-roupa, cômoda, arranhador de dois andares e uma `tigela.glb`.

### Iluminação, Shaders e Objetos Soltos
- **Volume 3D pré-calculado de GI + AO** (luz indireta difusa de céu + rebote solar + abajures + oclusão ambiente volumétrica).
- **Shaders GLSL dedicados:**
  - `tileShader.js`: piso cerâmico procedural com rejunte, variação por peça, normal de borda e reflexo analítico das janelas.
  - `sunShaftShader.js`: feixes volumétricos de sol com interseção analítica de prisma e poeira flutuante.
  - `shockwaveShader.js`: anel de impacto da Barrigada (com recorte nas bordas dos móveis), ondas de miado, arco de unhada e sistema de 520 partículas.
  - `fresnelRimShader.js`: Fresnel/*rim-light* calibrado para os `.GLB`, preservando o pelo fosco das gatas e destacando a silhueta em cena noturna.
  - `postProcess.js`: renderização HDR, *bloom*, distorção radial da Barrigada, vinheta e *tone mapping* ACES.
- **14 objetos soltos interativos:** canecas, copos, almofadas, novelos de lã, rolo de papel, frasco, porta-lápis e vaso que rolam, quicam e emitem som ao serem empurrados ou atingidos.

---

## 6. Ficha Técnica dos 7 Modelos `.GLB` (Alta vs. Mobile)

Os 7 modelos originais ficam intactos em `public/assets/models/`. As variantes otimizadas para celular são geradas em `public/assets/models/mobile/` via `npm run optimize:mobile` (usando `meshoptimizer` + `sharp`), preservando **100% da hierarquia de nós, pivôs, vertex colors e base em `Y = 0`**.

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
| **Total GLBs ativos em cena** | — | **741.348** | — | **128.555** | — | **-82,7%** | 36 instâncias ativas |

> No celular, o jogo carrega automaticamente o perfil **Mobile** (`devicePixelRatio` limitado e sombras `1024²`). No HUD há o botão **Qualidade: Alta / Mobile** para alternar em tempo real sem perder o progresso da partida.

---

## 7. Controles e Áudio

### Controles
- **Desktop:** `W A S D` ou Setas (mover), Mouse arrastado ou `Q`/`E` (câmera), Roda do mouse (zoom), `Espaço` (pular), Clique Esq. ou `J` (unhada), Clique Dir. / `K` / `Shift` (Barrigada / Coelhinho), `M` (miar), `E` ou `F` (comer ração / usar caixa de areia), `Esc` ou `P` (pausar).
- **Celular (Touch):** joystick virtual dinâmico na metade esquerda, arrasto na metade direita para câmera, botões táteis adaptativos (`Barrigada` / `Coelhinho`, `Unhada`, `Pular`, `Miar` e contextual `Comer`/`Areia`), gesto lateral na tela inicial para trocar de gata.

### Áudio Interativo (100% Web Audio API)
Sem arquivos `.mp3`/`.wav` externos: todos os efeitos são sintetizados no navegador com desbloqueio automático no primeiro toque iOS/Android:
- Miados com síntese por 3 formantes + vibrato + trinado `"prrt"` específico da Ziluzinha.
- Passos, pulos e pousos calibrados pelo peso da gata e tipo de superfície (liso vs. macio).
- Pancada grave elástica na Barrigada; sequência percussiva de 7 chutes/arranhões + nocaute no Coelhinho.
- Patinhas das baratas com espacialização estéreo pela distância e ângulo da câmera + zumbido das asas.
- Crocância de ração/petisco, ronronado modulado a 26 Hz, escavação na areia, fanfarra de Zoomies e fanfarra de vitória em **viola caipira** (Karplus-Strong em terças).

---

## 8. Arquitetura Modular do Código

Estruturada em ES Modules desacoplados para facilitar a criação de novas fases e eventual port para C++ / engine nativa:

```text
src/
├── main.js                   # Ponto de entrada e ponte UI <-> Game
├── loaders/
│   └── modelLoader.js        # Carregamento único GLTFLoader, cache Alta/Mobile, clonagem inteligente
├── core/
│   ├── math.js               # Utilitários matemáticos e PRNG determinístico
│   ├── game.js               # Loop principal, máquina de estados, combate e iluminação
│   ├── physics.js            # Física AABB 120 Hz, degraus, linha de visão e raycast
│   ├── camera.js             # Câmera 3ª pessoa com colisão em paredes, close-up e vitória
│   └── audio.js              # Sintetizador completo Web Audio API
├── entities/
│   ├── bilili.js             # Atributos e animação hierárquica dos 13 nós da Bilili
│   ├── ziluzinha.js          # Atributos e animação hierárquica dos 12 nós da Ziluzinha
│   ├── cockroach.js          # IA, voo, animação de nós e abate das baratas comuns/aladas
│   └── items.js              # Caixa de areia, tigelas de ração e petiscos (.GLB reais)
├── levels/
│   ├── levelManager.js       # Registro e ciclo de vida de fases (pronto para Fase 2+)
│   └── level1_casa_araxa.js  # Sobrado 2 andares, texturas PBR, bake GI/AO e props soltos
├── shaders/
│   ├── materialPatch.js      # Injeção de GI 3D, AO volumétrico e sombra de contato da gata
│   ├── tileShader.js         # Piso cerâmico procedural com rejunte e reflexo de janelas
│   ├── sunShaftShader.js     # Feixes volumétricos de sol e poeira flutuante
│   ├── shockwaveShader.js    # Onda de choque da Barrigada, miado, arco de unhada e partículas
│   ├── fresnelRimShader.js   # Fresnel / rim-light calibrado para os .GLB
│   └── postProcess.js        # HDR, bloom, distorção radial e tone mapping ACES
└── ui/
    ├── styles.css            # Estilos responsivos Desktop + Mobile (safe-area / fullscreen)
    ├── titleScreen.js        # Tela inicial dinâmica Bilili vs. Ziluzinha
    ├── hud.js                # HUD, bússola, placar, pausa e alternância de qualidade
    └── touchControls.js      # Teclado, mouse, joystick virtual e botões táteis
```

---

## 9. Roadmap de Evolução

1. **Fase 2 — Quintal à Noite (`level2_quintal_noite`):** já registrada em `levelManager.js`; ambiente externo com muro, varal escalável, jardim, lanternas e foco em baratas aladas noturnas.
2. **Fase 3 — Cozinha Industrial / Padaria Mineira:** desafio de tempo com novas variações de inimigos e bônus de queijo Canastra.
3. **Modo Cooperativo / Revezamento:** alternar entre Bilili e Ziluzinha no meio da caçada para explorar tanto saltos altos quanto golpes em área.
4. **Port futuro (C++ / Godot / Unreal):** a separação estrita entre simulação pura (`core/physics.js`, `entities/*`, `levels/*`) e camada de apresentação (`shaders/*`, `loaders/*`, `ui/*`) permite portar regras de física, IA e tabelas de atributos diretamente.
