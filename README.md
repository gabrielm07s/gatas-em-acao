# Gatas em Ação

Jogo 3D em terceira pessoa estrelado por **Bilili** e **Ziluzinha** contra baratas comuns e aladas em **Vite + Three.js** (Desktop e Celular, 100% gratuito), com os 7 modelos `.GLB` articulados reais, cenário de sobrado 2 andares em Araxá, áudio 100% Web Audio API e deploy automático no GitHub Pages.

## Como rodar localmente (PC e Celular)

```bash
npm install
npm run dev
```

- **PC:** acesse `http://localhost:5173/`
- **Celular (mesma rede Wi-Fi):** use o endereço `Network` exibido pelo Vite (`http://<SEU-IP-LOCAL>:5173/`)
- **Build de produção:** `npm run build` (gera `dist/` configurado com `base: '/gatas-em-acao/'`)
- **Regerar modelos mobile leves:** `npm run optimize:mobile`

## Estrutura do projeto

```text
gatas-em-acao/
├── index.html                  # Entrada da aplicação + meta tags PWA/fullscreen
├── vite.config.js              # Configuração Vite (host na rede + base GitHub Pages)
├── .github/workflows/
│   └── deploy.yml              # Deploy automático no GitHub Pages
├── scripts/
│   └── optimize-mobile-models.mjs
├── src/
│   ├── main.js
│   ├── loaders/                # modelLoader.js (GLTFLoader + cache Alta/Mobile)
│   ├── core/                   # game.js, physics.js, camera.js, audio.js, math.js
│   ├── entities/               # bilili.js, ziluzinha.js, cockroach.js, items.js
│   ├── levels/                 # levelManager.js, level1_casa_araxa.js
│   ├── shaders/                # tile, sunShaft, shockwave, fresnelRim, postProcess
│   └── ui/                     # titleScreen.js, hud.js, touchControls.js, styles.css
├── public/
│   ├── manifest.webmanifest
│   ├── icon.svg
│   └── assets/
│       └── models/             # 7 .GLB originais + mobile/ (variantes leves)
├── tools/oficina-3d/           # Fontes procedurais originais (intactas)
├── docs/
│   ├── GDD.md                  # Game Design Document completo
│   ├── GDD.html                # Versão visual diagramada com renders
│   ├── GDD.pdf                 # Versão PDF pronta para leitura/compartilhamento
│   ├── MODELS.md               # Especificações técnicas e pivôs dos .GLB
│   └── renders/                # Folhas de prévia dos modelos
└── legacy/
    └── index.html              # Protótipo anterior (referência intacta)
```

## Otimização Mobile e Qualidade no HUD

- Os 7 `.GLB` originais (`317.788` triângulos únicos / `8,93 MiB`) permanecem intactos em `public/assets/models/`.
- As variantes otimizadas em `public/assets/models/mobile/` reduzem os 7 modelos para `77.390` triângulos únicos (`2,35 MiB`), derrubando os triângulos ativos de `.GLB` em cena de **741.348** para **128.555 (-82,7%)** com 100% dos nós e pivôs preservados.
- Dispositivos móveis carregam **Qualidade: Mobile** automaticamente, com botão no HUD para alternar **Qualidade: Alta / Mobile** em tempo real.
