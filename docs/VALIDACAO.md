# Validação da fase Casa de Araxá

Medições de 26 de dezembro de 2026 com Windows, Intel UHD Graphics 630, ANGLE D3D11, Chrome 159 headless, Node.js 22.23.4 e Vite 6.4.6. O navegador usou WebGL 2 e o núcleo WASM. O [README](../README.md#verificação) descreve os comandos para repetir os testes.

## Desempenho

O [benchmark](../scripts/benchmark.mjs) usa o build de produção servido em `/gatas-em-acao/`. Mede os intervalos de `requestAnimationFrame` com o limite de apresentação desativado para estimar a capacidade de renderização. Conta todos os passes que o Three.js registra, incluindo profundidade, sombras, reflexo e pós-processamento. Desconta 72 quadros iniciais em cada trecho. A escada usa movimento até o patamar. Os outros trechos têm 300 quadros medidos cada.

| Perfil e janela | Cena | Resolução 3D ao fim | Quadros | FPS | Chamadas por quadro | P95 em ms | Máximo em ms |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| Alta 1280 × 720 | Sala | 1280 × 720 | 300 | 65,7 | 92,0 | 31,4 | 33,7 |
| | Escada | 1131 × 636 | 144 | 64,6 | 97,6 | 31,7 | 33,6 |
| | Quarto | 1131 × 636 | 300 | 72,7 | 97,4 | 28,8 | 31,3 |
| | Banheiro | 1131 × 636 | 300 | 76,8 | 99,8 | 30,1 | 48,9 |
| Mobile 844 × 390 | Sala | 1055 × 487 | 300 | 106,2 | 91,0 | 10,5 | 26,6 |
| | Escada | 1055 × 487 | 244 | 109,7 | 97,1 | 13,6 | 26,6 |
| | Quarto | 1055 × 487 | 300 | 96,5 | 101,0 | 11,3 | 27,8 |
| | Banheiro | 1055 × 487 | 300 | 74,7 | 110,9 | 28,8 | 45,8 |
| Alta 1920 × 1080 | Sala | 1131 × 636 | 300 | 63,4 | 92,0 | 31,6 | 64,3 |
| | Escada | 1131 × 636 | 146 | 65,6 | 97,6 | 31,5 | 44,0 |
| | Quarto | 1131 × 636 | 300 | 65,7 | 100,3 | 30,3 | 33,2 |
| | Banheiro | 1131 × 636 | 300 | 70,3 | 97,6 | 32,3 | 45,0 |

O FPS combinado divide o número de quadros pelo tempo total dos quatro trechos. A média de chamadas é ponderada pela quantidade de quadros. Os resultados aproximados foram 70,4 FPS e 96,6 chamadas em Alta a 720p, 94,0 FPS e 100,1 chamadas no Mobile e 66,2 FPS e 96,8 chamadas em Alta na janela de 1080p.

O P95 é o intervalo dentro do qual ocorreram 95% dos quadros. As médias superaram 60 FPS, mas houve intervalos maiores que 16,7 ms. A resolução 3D se adaptou à GPU. O perfil Mobile foi emulado no computador, com toque e DPR 2. O desempenho em um telefone físico depende do aparelho. Com a sincronização padrão desse Chrome headless, um percurso separado ficou limitado a 32 FPS nos dois perfis.

## Integridade e comportamento

- Os 14 GLBs de `public/assets/models/` e suas cópias em `dist/` coincidiram por SHA-256 com os originais de `4ee18ab`.
- O Clang compilou o C++17 para WASM com 4.231 bytes e ABI 1. O teste comparou 24 mil passos entre os dois núcleos. O navegador também executou a alternativa JS diante de uma resposta WASM inválida.
- O build terminou sem avisos. Os dez testes de simulação e resolução passaram. Em desenvolvimento e no preview, Alta e Mobile passaram sem erros ou avisos no console, falhas de rede ou respostas HTTP de erro.
- A suíte de navegador verifica seleção, toque, pausa, troca de qualidade, os dois sentidos da escada, apoios em móveis, colisão de câmera, IA, comida, areia, objetos, Faro de Bigodes, contra-ataques, especiais e vitórias. Os testes posicionam personagens para reproduzir cada cenário e aceleram o fim da caçada para inspecionar as poses.
