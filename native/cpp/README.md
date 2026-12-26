# Simulação da casa

O jogo inclui o binário `public/wasm/sim_core.wasm`. O build do Vite o copia para a distribuição. Quem joga ou executa `npm run build` só precisa do ambiente JavaScript.

## Recompilar

Use Node.js 22, Clang com o alvo `wasm32` e o linker `wasm-ld` do LLVM. A implementação C++17 é independente de libc, de Emscripten e de componentes nativos no navegador.

```sh
npm ci
npm run build:wasm
npm test
npm run build
```

O script procura `WASM_CXX`, `clang++` e `clang` no PATH e os toolchains do Android NDK instalados no SDK. No Windows também procura o SDK em `%LOCALAPPDATA%\Android\Sdk`. Para indicar um executável específico no PowerShell, use um caminho local para o seu Clang.

```powershell
$env:WASM_CXX = 'C:\Program Files\LLVM\bin\clang++.exe'
npm run build:wasm
```

O comando verifica o alvo, compila com `-O3 -ffp-contract=off -nostdlib`, instancia o módulo e valida a ABI. O alvo não usa exceções, RTTI, imports, threads ou crescimento de memória. Mantenha fonte, binário e implementação JS sincronizados no mesmo commit.

## Contrato da ABI 1

O adaptador em [wasmSim.js](../../src/core/wasmSim.js) valida `abi()` ao iniciar a fase. As funções de acesso retornam deslocamentos em bytes dentro da memória linear de 256 KiB.

| Exportação | Acesso pelo navegador | Conteúdo |
| --- | --- | --- |
| `colliders()` | `Float32Array` | Até 384 caixas com mínimo XYZ, máximo XYZ, superfície macia e barreira |
| `grid()` | `Uint16Array` | 16 × 12 células de 1 m no plano XZ, cada uma com um contador e até 127 índices |
| `state()` | `Float32Array` | 29 campos de entrada e saída de um corpo por vez |
| `step()` | Chamada sem argumentos | Direção, gravidade, deslocamento nos eixos X/Z/Y, contatos e quique |

A grade é construída uma vez por carregamento, com 0,5 m de margem para largura e deslocamento dos corpos. Há verificação de capacidade para as caixas e para cada célula. O estado usa a base do corpo no eixo Y. O adaptador converte a posição central de objetos soltos antes e depois do passo.

A cada 1/120 s, a aplicação envia os corpos sequencialmente. As baratas testam piso e obstáculos à frente e nas laterais. Os objetos recebem restituição e atrito. O jogo mantém em JS a seleção de alvos, os estados de combate, o repouso dos objetos, a animação, a câmera e o áudio.

## Fallback e diagnóstico

O navegador busca o WASM na base do Vite. Se a API estiver ausente ou o download, a instanciação ou a ABI falharem, [simKernel.js](../../src/core/simKernel.js) usa o mesmo layout e os mesmos limites. Os dois caminhos reutilizam os buffers sem criar vetores ou arrays a cada passo.

No console do navegador, `window.__gatasGame.physics.sim.backend` retorna `wasm` ou `js`. O campo `reason` registra o motivo quando há uma exceção. O teste de paridade compara cada um dos 29 campos após 24 mil entradas determinísticas. O teste de navegador injeta uma resposta inválida numa aba isolada e percorre a escada e os móveis com o fallback.
