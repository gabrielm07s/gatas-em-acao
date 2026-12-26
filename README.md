# Gatas em Ação

Jogo 3D estrelado por **Bilili** e **Ziluzinha** contra baratas comuns e aladas, com modelos procedurais exportados em `.GLB` (glTF 2.0) prontos para animação hierárquica no **Three.js**.

## Estrutura de pastas

```text
gatas-em-acao/
├── public/
│   └── assets/
│       └── models/        # Os 7 modelos .GLB validados (prontos para o jogo)
├── tools/
│   └── oficina-3d/        # Fontes procedurais (SDF, UV/atlas, exportação .GLB e checagens)
├── docs/
│   ├── MODELS.md          # Especificações técnicas, pivôs e guia de otimização mobile
│   └── renders/           # Folhas de prévia e comparativos de escala dos modelos
├── legacy/
│   └── index.html         # Versão anterior do protótipo do jogo (referência)
├── .gitignore
└── README.md
```

## Assets 3D incluídos

Os 7 arquivos em `public/assets/models/` somam **9,35 MB** (todos muito abaixo do limite de 50 MB do GitHub), estão em **metros**, com **`+Y` para cima**, **frente em `+Z`** e base assentada em **`Y = 0`**:

- `bilili.glb` (3,15 MB — 92.612 triângulos)
- `ziluzinha.glb` (3,15 MB — 92.400 triângulos)
- `barata_comum.glb` (0,33 MB — 14.124 triângulos)
- `barata_alada.glb` (0,39 MB — 17.000 triângulos)
- `caixa_areia.glb` (1,06 MB — 44.304 triângulos)
- `tigela.glb` (0,92 MB — 41.048 triângulos)
- `petisco.glb` (0,36 MB — 16.300 triângulos)

Consulte [docs/MODELS.md](docs/MODELS.md) para dimensões exatas, hierarquia de nós/pivôs e instruções de exportação leve para mobile.

## Próximos passos

1. **Base do jogo em Three.js (Desktop + Mobile)**: criar aplicação modular (Vite + Three.js), carregar os 7 `.GLB` via `GLTFLoader` e implementar controles responsivos (teclado/mouse e touch/joystick).
2. **Animações procedurais por pivôs**: usar os nós articulados (`head`, `ear_l`/`ear_r`, `tail_base`/`tail_mid`/`tail_tip`, `paw_*`, `wing_*`, `antenna_*`, `legs_*`) para caminhada, bote, corrida e voo.
3. **Otimização para celular**: gerar variantes leves (redução de triângulos e atlas de pelagem) via `tools/oficina-3d/` e avaliar LOD/compressão se necessário.
4. **Novas fases e evolução**: cenários variados, progressão de ondas/inimigos, áudio, HUD e mecânicas adicionais com caixa de areia, tigela de ração e petiscos.
