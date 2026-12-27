---
description: "O que o Sonare faz além de ligar: scripts que ligam e atendem sozinhos e ferramentas que mostram por que uma chamada falhou."
---

# Exemplos

Cada exemplo é uma tarefa dos [tutoriais](tutorials/index.md), com o script para importar e o que você obtém no final. Eles precisam do [laboratório de treino](tutorials/lab.md).

## Simular uma URA

Um script atende a chamada recebida, toca um menu e segue o dígito: `1` vai para vendas, `2` toca o horário de atendimento, `9` volta ao menu. Um segundo script liga para ele e confere a resposta.

| Dígito | Passo        | Resultado                  |
| ------ | ------------ | -------------------------- |
| `1`    | Transferir   | para `2001` (vendas)       |
| `2`    | Tocar áudio  | `hours.wav`                |
| `9`    | Ir para      | o menu                     |

Importe `ivr-answer.json` e `ivr-check.json` em [Simular uma URA](tutorials/ivr.md).

## Testar uma lista de números

Uma execução liga para cada número da lista, diz quais falharam e por quê, e gera um CSV com MOS, jitter, PDD e o tempo até atender.

```text
2001, 2002, 2003 · 5 chamadas de 15 s cada
```

Veja [Testar uma lista de números](tutorials/test-numbers.md).

## Monitorar uma rota

Um script liga para o mesmo número a cada 15 minutos, confere a qualidade e avisa o seu sistema quando o teste falha.

```text
a cada 15 min → Ligar → Qualidade
```

Veja [Monitorar uma rota](tutorials/monitor-route.md).

## Descobrir por que uma chamada falhou

Abra a chamada no Histórico, ou cole um trace ou abra um `.pcap`: o Sonare lê cada mensagem e aponta a causa provável.

```text
488 Not Acceptable Here
```

Veja [Por que a chamada falhou](tutorials/why-it-failed.md).
