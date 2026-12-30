# Seu primeiro script

No fim você tem um script que liga para um número, segura a linha, confere a qualidade do áudio e desliga, com o resultado de cada passo. Você precisa do [laboratório](lab.md) e da conta da [Primeira chamada](first-call.md).

Você pode montar abaixo ou importar o pronto: [first-script.json](../assets/tutorials/scripts/first-script.json) (**Scripts** > **Importar**).

## Autorizar o destino

Um script só disca o que você autoriza. Abra **Scripts**, clique em **Destinos autorizados**, digite `600` e clique em **Autorizar**. `10*` libera todo número que começa com 10. Números na caixa de execução ficam autorizados nessa execução e não precisam da lista.

## Montar

1. Clique em **Novo script** e escolha **Em branco**.

2. Clique em **Entradas** e em **Adicionar entrada**: **Pergunta** `Destino`, **Tipo** Números, **Variável** `destino`, **Padrão** `600`.

3. Adicione estes passos pela lista da esquerda. Um clique coloca o passo depois do selecionado.

    | Passo     | Preencha                                           |
    | --------- | -------------------------------------------------- |
    | Número    | **Número**: `${destino}`                           |
    | Ligar     | deixe como está (espera `200`, aguarda 30 s)       |
    | Aguardar  | **Segundos**: `5`                                  |
    | Qualidade | deixe como está (MOS mínimo 3.8, perda máxima 2 %) |
    | Desligar  | deixe como está                                    |

4. Clique em **Salvar**.

## Executar

Clique em **Executar**, deixe `600` e clique em **Executar** de novo. O painel de baixo mostra cada passo.

![O script depois de rodar: seis passos ok (app em inglês)](../../assets/images/tutorials/script-first.png)

**Passos** diz o que cada um viu, como o MOS e a perda. **Chamadas** tem uma linha por chamada e **Resumo** as médias. Se um passo falha, a execução para nele e a linha do alto diz por quê.

Execute de novo com `486` (autorize antes): o passo **Ligar** falha com `486 Busy Here, esperava 200`.

A seguir: [Simular uma URA](ivr.md).
