# Referência de scripts

No fim você tem todos os gatilhos, passos, tipos de entrada e variáveis num lugar só, com os nomes que o app mostra. Você precisa do Sonare aberto em **Scripts** para acompanhar.

## Gatilhos

O primeiro passo do script é o gatilho. Tudo que não é manual precisa da chave **Ativo** ligada e do Sonare aberto. Roda um script por vez: uma chamada que chega durante outra execução não inicia uma segunda.

| Modo                                  | Campos                                          |
| ------------------------------------- | ----------------------------------------------- |
| Manual: só pelo botão                 | -                                               |
| Cron: em horários fixos               | Cron                                            |
| Intervalo: a cada N minutos           | A cada (min)                                    |
| Chamada recebida                      | Chamada de, Comparar, Na conta                  |
| Registro: quando a conta registrar    | Na conta                                        |
| Depois de: outro script ou a abertura | Depois do script, Esperar (s), Só se ele passou |

| Campo              | Começa como         | Observações                                          |
| ------------------ | ------------------- | ---------------------------------------------------- |
| Cron               | `*/15 8-18 * * 1-5` | minuto hora dia mês dia-da-semana                    |
| A cada (min)       | `15`                |                                                      |
| Chamada de         | vazio               | O número de quem liga; vazio aceita qualquer um      |
| Comparar           | Contém o número     | Opções: Contém o número, Número exato.               |
| Na conta           | vazio               | Vazio: qualquer conta                                |
| Depois do script   | vazio               | O nome do script; vazio espera o Sonare abrir        |
| Esperar (s)        | `0`                 |                                                      |
| Só se ele passou   | ligado              | Desligado, roda também quando o outro script falha   |
| Se falhar, repetir | `0`                 | Roda o script de novo até N vezes antes de dar falha |

## Passos

### Número

#### Número

Define o número discado. Com Repetir para cada número, uma lista roda os passos seguintes uma vez por número.

| Campo                    | Começa como | Observações                                         |
| ------------------------ | ----------- | --------------------------------------------------- |
| Número                   | `${number}` | Texto, `${var}` ou lista separada por vírgula       |
| Repetir para cada número | ligado      | Desligado, uma lista com mais de um número dá falha |

### Chamada

#### Ligar

Disca o número atual e espera a resposta final.

| Campo             | Começa como | Observações                                  |
| ----------------- | ----------- | -------------------------------------------- |
| Conta             | vazio       | Vazio usa a conta do script. Aceita `${var}` |
| Resposta esperada | `200`       | 200 = atendida                               |
| Esperar (s)       | `30`        | Aceita `${var}`                              |
| Headers           | vazio       | Um por linha, Nome: valor (aceita `${var}`)  |

#### Atender

Atende a chamada recebida (gatilho Chamada recebida).

| Campo         | Começa como | Observações |
| ------------- | ----------- | ----------- |
| Código        | `200`       |             |
| Depois de (s) | `0`         |             |

#### Espera

Põe a chamada em espera e tira depois.

| Campo    | Começa como | Observações       |
| -------- | ----------- | ----------------- |
| Segundos | `5`         | 0 deixa em espera |

#### SIP INFO / MESSAGE

Envia uma requisição dentro da chamada e confere a resposta.

| Campo             | Começa como               | Observações            |
| ----------------- | ------------------------- | ---------------------- |
| Método            | INFO                      | Opções: INFO, MESSAGE. |
| Content-Type      | `application/dtmf-relay`  |                        |
| Corpo             | `Signal=1 / Duration=160` | Aceita `${var}`        |
| Resposta esperada | `200`                     |                        |

#### Desligar

Encerra a chamada.

| Campo        | Começa como | Observações               |
| ------------ | ----------- | ------------------------- |
| Fim esperado | vazio       | Vazio aceita qualquer fim |

#### Transferir

Transferência cega (REFER) da chamada.

| Campo | Começa como | Observações           |
| ----- | ----------- | --------------------- |
| Para  | vazio       | Número, ramal ou sip: |

### Áudio

#### Falar

Fala um texto na chamada com a voz do Piper escolhida em Ajustes.

Precisa do extra de voz e de uma voz ou modelo configurado em Ajustes.

| Campo | Começa como             | Observações     |
| ----- | ----------------------- | --------------- |
| Texto | `Olá, este é um teste.` | Aceita `${var}` |

#### Ouvir

Transcreve a próxima fala do outro lado (Whisper local) e guarda numa variável.

Precisa do extra de voz e de uma voz ou modelo configurado em Ajustes.

| Campo                  | Começa como | Observações                                                  |
| ---------------------- | ----------- | ------------------------------------------------------------ |
| Esperar (s)            | `10`        | De 1 a 60. Aceita `${var}`                                   |
| Deve conter            | vazio       | Vazio só guarda. Sem maiúsculas nem acentos. Aceita `${var}` |
| Se não conter, ir para | vazio       | Rótulo do passo; vazio falha o passo                         |
| Guardar em             | `fala`      | Variável com o texto ouvido                                  |

#### Enviar DTMF

Envia dígitos na chamada.

| Campo   | Começa como | Observações                          |
| ------- | ----------- | ------------------------------------ |
| Dígitos | `1`         | 0-9 \* \#, aceita `${var}`           |
| Método  | RFC 4733    | Opções: RFC 4733, SIP INFO, In-band. |

#### Tocar áudio

Envia um WAV (8 kHz mono) para o outro lado.

| Campo       | Começa como | Observações |
| ----------- | ----------- | ----------- |
| Arquivo WAV | vazio       |             |

#### Menu (URA)

Toca o áudio e lê o dígito. Cada opção leva ao passo com aquele rótulo. Dígitos durante o áudio já contam.

| Campo                 | Começa como                     | Observações                                            |
| --------------------- | ------------------------------- | ------------------------------------------------------ |
| Áudio                 | vazio                           | WAV 8 kHz mono. Vazio toca dois bipes.                 |
| Opções                | `1:vendas, 2:suporte, 9:inicio` | dígito:rótulo, separados por vírgula                   |
| Dígitos               | `1`                             | Quantos dígitos ler (\# encerra antes)                 |
| Esperar (s)           | `5`                             | Depois do áudio                                        |
| Tentativas            | `3`                             | Repete o menu se não digitar ou digitar opção inválida |
| Sem resposta vai para | vazio                           | Rótulo depois das tentativas; vazio falha o script     |
| Guardar em            | `option`                        | Variável com o dígito                                  |

#### Esperar áudio

Passa quando o outro lado fala ou toca algo (anúncio da URA) por um tempo mínimo.

| Campo             | Começa como | Observações |
| ----------------- | ----------- | ----------- |
| Áudio mínimo (ms) | `600`       |             |
| Esperar (s)       | `8`         |             |
| Nível             | `500`       | 0 a 32767   |

### Verificar

#### Esperar DTMF

Falha se os dígitos recebidos forem outros.

| Campo       | Começa como | Observações                 |
| ----------- | ----------- | --------------------------- |
| Esperado    | `1`         | Vazio aceita qualquer coisa |
| Esperar (s) | `10`        |                             |
| Termina com | `#`         |                             |

#### AMD

Classifica quem atendeu e compara com o esperado. O resultado é medido e aparece no Resumo e no CSV.

| Campo       | Começa como | Observações                                                   |
| ----------- | ----------- | ------------------------------------------------------------- |
| Esperado    | human       | Opções: human, machine, voicemail, ivr, sit, silence, unsure. |
| Esperar (s) | `10`        |                                                               |

#### Qualidade

Confere o RTP da chamada até aqui. O RTP atualiza o Resumo ao vivo e o CSV.

| Campo          | Começa como | Observações     |
| -------------- | ----------- | --------------- |
| MOS mínimo     | `3.8`       | Aceita `${var}` |
| Perda máx. (%) | `2`         | Aceita `${var}` |

### Fluxo

#### Aguardar

Pausa com a chamada aberta.

| Campo    | Começa como | Observações     |
| -------- | ----------- | --------------- |
| Segundos | `2`         | Aceita `${var}` |

#### Para cada

Repete os passos até o Fim do bloco para cada item da lista. Em paralelo, cada item tem a sua chamada.

| Campo                     | Começa como   | Observações                                                 |
| ------------------------- | ------------- | ----------------------------------------------------------- |
| Lista                     | `${destinos}` | Itens separados por vírgula, ou uma variável lista          |
| Discar cada item          | ligado        | Ligado, cada item vira `${number}` e o Ligar disca ele      |
| Variável                  | `number`      | Cada volta vai para `${var}`                                |
| Em paralelo               | `1`           | Quantos itens ao mesmo tempo. Aceita `${var}`               |
| Chamadas por segundo      | `0`           | 0: sem limite. Aceita `${var}`                              |
| Seguir se um item falhar  | desligado     | O bloco só dá falha no fim, com a conta de quantas falharam |

#### Se

Roda os passos até o Fim do bloco só se a condição valer.

| Campo        | Começa como | Observações                                                                     |
| ------------ | ----------- | ------------------------------------------------------------------------------- |
| Valor        | `${option}` | Aceita `${var}`                                                                 |
| Condição     | igual       | maior e menor comparam números. Opções: igual, diferente, contém, maior, menor. |
| Comparar com | `1`         |                                                                                 |

#### Repetir

Repete os passos até o Fim do bloco. `${i}` tem a volta atual (1, 2, 3…). Em paralelo, cada volta tem a sua chamada.

| Campo                      | Começa como | Observações                                                 |
| -------------------------- | ----------- | ----------------------------------------------------------- |
| Vezes                      | `3`         | Aceita `${var}`                                             |
| Variável                   | `i`         | Cada volta vai para `${var}`                                |
| Em paralelo                | `1`         | Quantas voltas ao mesmo tempo. Aceita `${var}`              |
| Chamadas por segundo       | `0`         | 0: sem limite. Aceita `${var}`                              |
| Seguir se uma volta falhar | desligado   | O bloco só dá falha no fim, com a conta de quantas falharam |

#### Fim do bloco

Fecha o Para cada, Se ou Repetir acima.

#### Definir variável

Guarda um valor para os passos seguintes, como `${name}`.

| Campo | Começa como | Observações     |
| ----- | ----------- | --------------- |
| Nome  | `resultado` |                 |
| Valor | vazio       | Aceita `${var}` |

#### Notificar

Mostra uma notificação do sistema. No modo navegador fica só no registro da execução.

| Campo  | Começa como | Observações     |
| ------ | ----------- | --------------- |
| Título | `Sonare`    | Aceita `${var}` |
| Texto  | `${number}` | Aceita `${var}` |

#### Webhook

Envia um POST com JSON (script, número e texto). Falha se a resposta não for 2xx.

| Campo   | Começa como | Observações                                                            |
| ------- | ----------- | ---------------------------------------------------------------------- |
| URL     | `https://`  | Só http:// ou https://                                                 |
| Texto   | vazio       | Aceita `${var}`                                                        |
| Segredo | vazio       | Uma variável segredo, como `${webhook_secret}`; assina com HMAC-SHA256 |

#### Ir para

Pula para o passo com o rótulo (laços e menus).

| Campo  | Começa como | Observações |
| ------ | ----------- | ----------- |
| Rótulo | `inicio`    |             |

## Tipos de entrada

As entradas são perguntadas quando o script roda. Crie em **Entradas** > **Adicionar entrada**; cada uma tem **Pergunta**, **Tipo**, **Variável** e **Padrão**, e números podem ser **Vários números** e **Exigido**.

| Tipo       | O que você informa                                |
| ---------- | ------------------------------------------------- |
| Números    | Um número, ou um por linha com **Vários números** |
| Contas     | Contas deste Sonare                               |
| Quantidade | Uma quantidade                                    |
| Texto      | Texto livre                                       |

## Variáveis

Escreva `${nome}` em qualquer campo que aceite. O script conhece estas:

| Variável                                                    | Valor                                                          |
| ----------------------------------------------------------- | -------------------------------------------------------------- |
| `${number}`                                                 | O número do item atual ou do passo Número                      |
| `${i}`                                                      | A volta de um bloco Repetir: 1, 2, 3                           |
| `${option}`                                                 | O dígito lido pelo Menu (URA); troque o nome em **Guardar em** |
| `${nome}` de uma entrada                                    | O que você respondeu                                           |
| `${nome}` do Definir variável ou de um campo **Guardar em** | O que o passo guardou                                          |

## Limites

| Limite                             | Valor |
| ---------------------------------- | ----- |
| Passos num script                  | 100   |
| Entradas                           | 10    |
| Chamadas em paralelo               | 10    |
| Chamadas por segundo               | 10    |
| Chamadas por execução              | 100   |
| Repetições de um script que falhou | 3     |

Um script novo para depois de 600 segundos e 10 chamadas. Mude os dois no passo do gatilho, em **Limites da execução**.
