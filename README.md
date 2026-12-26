# Gatas em Ação

[**Jogar no navegador**](https://gabrielm07s.github.io/gatas-em-acao/)

Escolha Bilili ou Ziluzinha e cace as 15 baratas do sobrado em Araxá. Bilili acerta várias com a Barrigada. Ziluzinha segura uma junto ao peito e dá sete chutes no Coelhinho. Corra pela escada, salte nos móveis e explore os dois andares.

- **Faro de Bigodes**. Ao miar, siga as pegadas por 4,5 segundos. A bússola indica a distância ou o andar da barata mais próxima. Com até três baratas restantes, o Faro fica ativo.
- **16 objetos soltos**. Empurre uma caneca, o controle do sofá, o livro da cômoda ou o rolo de papel. O barulho da queda assusta e revela baratas escondidas por perto.
- **Comida e areia**. Petiscos e tigelas recuperam vida e energia para os especiais. Cave na caixa do banheiro para ganhar 10 segundos de Zoomies.

## Controles

| Ação | Teclado e mouse | Celular |
| --- | --- | --- |
| Mover e pular | WASD ou setas e Espaço | Analógico esquerdo e Pular |
| Girar a câmera | Arrastar ou Q/E. A roda ajusta o zoom | Arrastar à direita |
| Unhada | J ou clique esquerdo | Unhada |
| Especial | K, Shift ou clique direito | Barrigada ou Coelhinho |
| Ativar o Faro | M | Miar |
| Comer ou cavar | F ou E perto do item | Botão contextual |
| Pausar | Esc ou P | Botão de pausa |

O primeiro gesto libera o áudio procedural. Use os botões no canto superior direito para silenciar ou trocar a qualidade sem reiniciar a fase.

## Execução local

Use Node.js 22 e um navegador com WebGL 2.

```sh
npm ci
npm run dev
```

Abra [localhost:5173](http://localhost:5173/). No telefone conectado à mesma rede, use o endereço de rede exibido pelo Vite.

```sh
npm run build
npm run preview
```

O [preview](http://localhost:4173/gatas-em-acao/) serve `dist/` com a mesma base do GitHub Pages. O Vite resolve fontes e módulos. GLBs e WASM usam `import.meta.env.BASE_URL`. A página usa `%BASE_URL%` para o manifesto e o ícone. Um push para `main` dispara a publicação.

## Simulação e renderização

- A cada 1/120 s, [sim_core.cpp](native/cpp/sim_core.cpp) consulta a grade espacial e resolve colisões, direção das baratas e movimento dos objetos. O navegador carrega [sim_core.wasm](public/wasm/sim_core.wasm) e usa o [núcleo JS](src/core/simKernel.js) se o módulo estiver indisponível. Ambos reutilizam a memória dos corpos. Confira o backend em `window.__gatasGame.physics.sim.backend`.
- O binário acompanha o projeto. Só é preciso rodar `npm run build:wasm` ao recompilar o C++17. Consulte os [pré-requisitos, a ABI e os testes](native/cpp/README.md).
- A casa combina móveis curvos, tecidos, ferragens, plantas, espelho planar e mapas procedurais de cor, rugosidade e relevo. A iluminação usa reflexos de ambiente, luz solar filtrada, sombras de contato, poeira e pós-processamento HDR com ACES.
- O Three.js agrupa a geometria estática e desenha elementos repetidos por instâncias. Limita a geometria enviada à GPU por andar, campo de visão e distância. O perfil Alta usa sombras de 2.048² e o Mobile, 1.024². A resolução interna se adapta à carga. A interface HTML permanece na resolução da tela.
- Os sete GLBs originais somam 317.788 triângulos e 8,93 MiB. As sete variantes Mobile somam 77.390 e 2,35 MiB. Os dois conjuntos preservam os 50 nós, os pivôs e a base em Y = 0. Os ajustes de aparência e pose acontecem em tempo de execução. O utilitário de oficina `optimize:mobile` regrava as variantes e fica fora do fluxo de build e testes.

## Verificação

```sh
npm test
npm run test:browser -- http://localhost:5173/
npm run test:browser -- http://localhost:4173/gatas-em-acao/
npm run benchmark -- http://localhost:4173/gatas-em-acao/
```

Para os comandos de navegador, mantenha o servidor indicado em execução e tenha o Chrome instalado. Para usar o Edge, defina `BROWSER_CHANNEL=msedge`. Defina `SHOTS=.cache/capturas` para guardar imagens dos testes ou `FULL_HD=1` para medir a janela de desktop em 1920 × 1080.

Os testes comparam o estado de JS e WASM e verificam controles, câmera, apoios, ataques, interação com objetos, troca de perfil, vitória, caminhos de rede e fallback. O benchmark mede a sala, a subida da escada, o quarto e o banheiro com espelho. Conta as chamadas de todos os passes por quadro. O Chrome roda sem limite de quadros. A emulação Mobile usa o mesmo computador e não indica o FPS de um aparelho físico.

## Referências

- [FPS, chamadas de desenho e resultados dos testes](docs/VALIDACAO.md)
- [Design da fase e arquitetura](docs/GDD.md) e [contrato dos modelos](docs/MODELS.md)
- [Prévias dos modelos](docs/renders/) e [fontes da oficina 3D](tools/oficina-3d/)
- [Licenças das fontes locais](public/font-licenses.txt)
- [GDD diagramado](docs/GDD.html), [PDF](docs/GDD.pdf) e [protótipo](legacy/index.html) das versões anteriores
