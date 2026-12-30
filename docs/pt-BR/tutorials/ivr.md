# Simular uma URA

No fim você tem o Sonare atendendo como uma URA (menu: 1 vendas, 2 suporte) e um segundo script que liga para ela e confere a resposta. Você precisa do [laboratório](lab.md) e das contas `1001` e `1002` em **Contas** (senha `change-me-1002` na segunda).

Prontos para **Scripts** > **Importar**: [ivr-answer.json](../assets/tutorials/scripts/ivr-answer.json) e [ivr-check.json](../assets/tutorials/scripts/ivr-check.json).

## A URA

Importe o `ivr-answer.json`. Ele faz isto:

![O script da URA no editor (app em inglês)](../../assets/images/tutorials/script-ivr.png)

1. **Gatilho** **Chamada recebida**: qualquer número, qualquer conta.
2. **Atender**.
3. **Menu (URA)**, com o rótulo `menu`: dois bipes e lê um dígito. As **Opções** `1:vendas, 2:suporte` pulam para o passo com aquele **Rótulo**. Sem dígito, vai para `fim`.
4. `vendas`: espera 1 s, envia `11` e vai para `fim`.
5. `suporte`: espera 1 s e envia `22`.
6. `fim`: espera 3 s e desliga.

Os dígitos devolvidos fazem o papel do que uma URA de verdade falaria. Para tocar o seu áudio, escolha um WAV (8 kHz mono) no campo **Áudio** do passo Menu.

Ligue a chave **Ativo** e clique em **Salvar**. O script passa a atender toda chamada enquanto o Sonare estiver aberto.

## Ligar na mão

1. Abra o telefone, escolha a conta `Lab 1001` e ligue para `1002`.
2. Depois dos bipes, aperte `1`.
3. A URA envia `11` e desliga poucos segundos depois. No **Histórico**, o **Log** da chamada mostra os dígitos, e a execução do script mostra `1 → vendas`.

## Ligar por um script

Um Sonare roda um script por vez, então enquanto ele atende não pode rodar quem liga. Use um segundo Sonare:

- em outro computador (com o laboratório aberto para a sua rede, como em [Laboratório](lab.md#usar-de-outro-computador)), ou
- no mesmo computador Linux, com outra pasta de dados: `XDG_DATA_HOME=~/sonare-caller sonare`.

No segundo Sonare:

1. Adicione a conta `1001`.
2. Em **Scripts**, autorize `1002` e `700` e importe o `ivr-check.json`.
3. Clique em **Executar** e preencha **Destino** `1002`, **Tecla a apertar** `1` e **Dígitos esperados de volta** `11`.

O script liga, espera os bipes (**Esperar áudio**, 200 ms), envia a tecla (**Enviar DTMF**) e compara a resposta (**Esperar DTMF**). Execute de novo com `2` e `22`. Se a URA responder outra coisa, a execução falha no passo **Esperar DTMF**, que mostra o que esperava e o que recebeu.

Não precisa de um segundo Sonare para testar o script de conferência: o `700` do laboratório se comporta do mesmo jeito e é o destino padrão.

A seguir: [Testar uma lista de números](test-numbers.md).
