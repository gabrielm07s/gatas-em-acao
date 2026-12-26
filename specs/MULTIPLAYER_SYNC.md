# Contrato multiplayer: solo com IA e co-op em rede local

Dois modos, um só código. **Solo + IA** é uma partida em que o segundo lugar está com a IA. **Co-op** é a mesma partida com esse lugar nas mãos de outra pessoa, em 2 celulares ou PC e celular, na mesma Wi-Fi e sem servidor.

## 1. Princípios

1. O **host decide tudo**: física, vida, inimigos, objetos, puzzles, tempo e Petiscos.
2. O convidado envia **comandos**, nunca resultados.
3. A gata nunca é recriada quando alguém entra ou sai. Só muda quem a controla.
4. No solo não se abre porta de rede. `OfflineMultiplayerPeer` mantém os mesmos caminhos de código.

## 2. Lugares e controle

Cada gata tem um `PlayerSlot` com um controlador:

| Controlador | Quem move |
| --- | --- |
| `LOCAL` | Pessoa neste aparelho |
| `REMOTE` | Pessoa no outro aparelho |
| `AI` | Parceira IA, sempre simulada no host |

| Situação | Slot da pessoa | Outro slot | Trocar de gata |
| --- | --- | --- | --- |
| Solo | `LOCAL` | `AI` | Instantâneo |
| Co-op | `LOCAL` no host | `REMOTE` | Pedido com aceite do outro em até 3 s |

## 3. Conexão

| Item | Valor |
| --- | --- |
| Transporte | `ENetMultiplayerPeer` (UDP) |
| Porta do jogo | 24560. Se ocupada, tenta até 24569 |
| Porta de descoberta | 24570, com `PacketPeerUDP` |
| Clientes | `create_server(porta, 1)` |
| Versão do protocolo | `1`, inteiro. Muda a cada quebra de compatibilidade |

### 3.1 Descoberta por broadcast

O host envia um anúncio por segundo para `255.255.255.255:24570`, com `set_broadcast_enabled(true)`, enquanto houver vaga.

```json
{ "magic": "GEA2", "protocol": 1, "data_hash": "9f2c…", "code": "00JQ", "port": 24560, "host": "Celular da sala", "level": "fase2_casa_da_vo", "slot_free": "bilili" }
```

- O convidado lista as salas ouvidas nos últimos 3 s e usa o IP de origem do pacote.
- `data_hash` é o SHA-256 dos 4 JSONs em ordem alfabética, com quebras de linha normalizadas para LF (o Git no Windows grava CRLF). Se for diferente, a tela pede para atualizar o jogo, em vez de deixar entrar.
- O anúncio não leva dado pessoal. O nome do host é editável.

### 3.2 Código curto de sala

São **4 caracteres** em Base32 de Crockford (sem I, L, O e U). Eles carregam os 16 bits finais do IPv4 do host e 4 bits de conferência:

```text
valor  = (octeto3 << 12) | (octeto4 << 4) | xor dos 4 nibbles dos dois octetos
código = valor em 4 dígitos Base32
192.168.0.37 -> 00JQ      192.168.43.1 -> 5C0R
```

Como o código contém o endereço, ele **também funciona quando o roteador bloqueia broadcast**: o convidado junta os dois primeiros octetos do próprio IP com os dois do código e tenta as portas 24560 a 24569. Digitar I ou L vale 1, O vale 0.

Ordem na tela de entrar: lista automática, código e, por último, IP completo.

**Limite:** o código identifica a sala, não a protege. Quem está na mesma Wi-Fi pode entrar. O host vê o aviso de entrada e pode remover o convidado.

### 3.3 Quando não conecta

| Causa | O que a tela diz |
| --- | --- |
| Rede de convidados ou isolamento entre aparelhos | Usar o roteador principal ou o hotspot de um dos celulares |
| Firewall do Windows no primeiro uso | Permitir em redes privadas |
| Um aparelho no 4G/5G | Entrar na mesma Wi-Fi |

### 3.4 Permissões no Android

| Permissão | Motivo |
| --- | --- |
| `INTERNET` | Abrir qualquer soquete |
| `ACCESS_NETWORK_STATE` e `ACCESS_WIFI_STATE` | Saber se há Wi-Fi e qual o IP |
| `CHANGE_WIFI_MULTICAST_STATE` | Alguns aparelhos só recebem broadcast com ela |
| `ACCESS_LOCAL_NETWORK` | **Só** se o app mirar o SDK 37 (Android 17) ou maior. Aí vira pedido em tempo de execução. A v2 mira o SDK 36 e não pede |

## 4. Sincronização

Taxa de simulação de 60 Hz no host. A autoridade dos nós de estado é **sempre 1** (host) e não muda durante a partida. Só o nó de comandos troca de autoridade.

| Nó | Autoridade | O que leva | Modo | Taxa |
| --- | --- | --- | --- | --- |
| `InputSync` da gata remota | Convidado | Direção, botões, giro da câmera, número do tick | `ALWAYS` (não confiável) | 60 Hz |
| `CatSync` (2) | Host | Posição, velocidade, giro, clip, vida, energia, último tick processado | `ALWAYS` | 30 Hz |
| `EnemySync` (por barata) | Host | Posição, giro, estado de IA | `ALWAYS` | 15 Hz |
| `EnemySync`, vida e estado de defesa | Host | Vida, `defense_state` | `ON_CHANGE` (confiável) | ao mudar |
| `PropSync` | Host | Transformação, só com o objeto acordado | `ALWAYS` | 20 Hz |
| `LevelSync` | Host | Contagem, tempo, puzzles, luzes, estágio e vida do chefão | `ON_CHANGE` | ao mudar |

- `MultiplayerSpawner` cria baratas invocadas e objetos quebrados. O que já nasce na cena não passa por ele.
- Eventos sem estado, como som, partícula, id de fala e tremor, vão por RPC não confiável do host. Falas, cutscenes, fim de fase e troca de controle usam RPC confiável.
- Baratas e objetos parados não enviam posição.
- Estimativa: abaixo de 30 KB/s por aparelho com 25 baratas. Medir na Etapa D.

### 4.1 Resposta imediata no convidado

1. O convidado aplica o próprio comando na hora, com o mesmo `PetController`, e guarda os últimos 60 ticks.
2. Ao receber o estado do host, compara a posição do tick correspondente.
3. Diferença até 5 cm: ignora. Até 50 cm: corrige em 100 ms. Acima disso: vai direto para a posição do host.
4. Animação e som do golpe tocam na hora. **Dano, agarrão e queda de objeto esperam o host.**
5. As outras entidades aparecem com 100 ms de atraso, interpoladas.

### 4.2 Validação no host

O host aplica velocidade, cooldown, energia e alcance do JSON ao comando recebido. Direção com módulo acima de 1 é normalizada. RPC de quem não controla o slot é descartado.

## 5. Entrar e sair sem reiniciar

```text
            aceita entrada               sai, cai ou 5 s sem resposta
  AI  ----------------------> REMOTE ----------------------------------> AI
```

**Entrar**

1. O convidado conecta e envia `hello(protocol, data_hash)`. O host responde `welcome` ou `reject(motivo)`.
2. O host envia o estado completo: fase, tempo, vidas, baratas vivas, objetos fora do lugar, puzzles, luzes e chefão.
3. O convidado carrega a fase e responde `ready`. A partida do host **não para** enquanto isso.
4. No próximo tick com a gata da IA no chão e sem golpe em curso, com espera de até 1 s, o host muda o slot para `REMOTE`, transfere a autoridade do `InputSync` por RPC confiável e mostra "Jogador 2 entrou".
5. A gata continua de onde estava, com a mesma vida, energia e efeitos.

A troca de autoridade precisa do RPC porque `set_multiplayer_authority` não se propaga sozinho.

**Sair ou cair**

1. Aviso de saída ou 5 s sem pacote.
2. O host devolve a autoridade do `InputSync` para si, zera os comandos e muda o slot para `AI`.
3. Se a gata estava agarrada, no ar ou em puzzle, a IA termina a ação atual antes de decidir a próxima.
4. O lugar fica reservado por 60 s para o mesmo aparelho. O anúncio volta a circular.

**Host sai:** a partida acaba para o convidado, que volta ao mapa com o progresso já salvo. Migração de host fica fora da v2.0.

**Celular em segundo plano:** no host, a partida pausa para os dois por até 30 s. No convidado, vale a regra de queda. A tela fica ligada durante a fase.

## 6. Regras de co-op

| Tema | Regra |
| --- | --- |
| Petiscos | Tempo e baratas são da dupla. O dano soma as gatas controladas por gente. O resultado vale nos dois aparelhos, para fases já abertas em cada um |
| Desmaio | Igual ao solo: volta em 4 s |
| Pausa | Qualquer um pausa. Só quem pausou ou o host retoma |
| Diálogo | O host escolhe a fala. Qualquer um avança. Pular pede os dois ou 5 s |
| Câmera | Uma por aparelho. Cutscene do chefão roda nos dois ao mesmo tempo |
| Distância | Sem limite dentro da fase. O puzzle mostra onde a parceira é esperada |

## 7. Caminho para jogar pela internet

`WebRTCMultiplayerPeer` usa a mesma API de alto nível, então sincronizadores, RPCs e regras deste contrato continuam valendo. Muda só a criação do peer, isolada em `LanSession`.

Falta para isso:

- A extensão nativa de WebRTC. O Godot 4.8 para PC e Android não traz uma: no teste local, o motor avisou "No default WebRTC extension configured".
- Um serviço de sinalização, pequeno, para trocar as ofertas pelo código de sala.
- STUN, com opções gratuitas, e TURN para redes fechadas, que costuma ter custo.

Por isso o online não entra na v2.0.

## 8. Testes de aceite

1. Duas instâncias no mesmo PC: entrar pela lista, pelo código e pelo IP.
2. Broadcast bloqueado no firewall: o código ainda conecta.
3. Entrar e sair 10 vezes na Fase 1: 2 gatas, 15 baratas no total e tempo contínuo.
4. Derrubar o convidado no meio do Coelhinho, no ar e em cada passo de puzzle.
5. 100 ms de atraso e 3% de perda simulados: sem salto visível na própria gata.
6. JSON diferente em um aparelho: entrada recusada com mensagem clara.
7. Dois Androids reais, com roteador e com hotspot.

## Fontes

- [MultiplayerSynchronizer](https://docs.godotengine.org/en/stable/classes/class_multiplayersynchronizer.html) e [SceneReplicationConfig](https://docs.godotengine.org/en/stable/classes/class_scenereplicationconfig.html)
- [ENetMultiplayerPeer](https://docs.godotengine.org/en/stable/classes/class_enetmultiplayerpeer.html) e [PacketPeerUDP](https://docs.godotengine.org/en/stable/classes/class_packetpeerudp.html)
- [Node.set_multiplayer_authority](https://docs.godotengine.org/en/stable/classes/class_node.html)
- [Permissão de rede local no Android](https://developer.android.com/privacy-and-security/local-network-permission)
