# Testar uma lista de números

No fim você tem uma execução que liga para todos os números de uma lista, mostra quais falharam e por quê, e gera um CSV. Você precisa do [laboratório](lab.md) e da conta `1001`.

Importe o [test-numbers.json](../assets/tutorials/scripts/test-numbers.json) em **Scripts** > **Importar**.

## O que ele faz

**Para cada** número de `${numeros}`: **Ligar**, **Aguardar** `${segundos}`, **Qualidade**, **Desligar**, **Fim do bloco**. A opção de seguir quando um item falha está ligada, então um número ocupado não para a lista.

## Executar

1. Em **Destinos autorizados**, autorize `600`, `700` e `486` (ou coloque-os na caixa de execução, que os autoriza nessa execução).
2. Clique em **Executar**. **Números** recebe um por linha e já vem com `600`, `700` e `486`. **Segundos na linha** é `5`.
3. Clique em **Executar**.

![A execução da lista: a chamada para 486 falhou (app em inglês)](../../assets/images/tutorials/script-numbers.png)

A execução falha com `1 de 3 falharam` e aponta o `486` com `486 Busy Here, esperava 200`: dois números atenderam e um estava ocupado.

Um número fora da lista autorizada não é discado: a linha diz `destino fora da lista autorizada`.

## Resumo e CSV

- **Chamadas** tem uma linha por número. **Resumo** tem as médias (atendidas, MOS, jitter, perda), e **Ver gráficos** desenha os gráficos. As linhas e o CSV também mostram AMD quando a execução mede.
- **Exportar CSV** salva as linhas: número, conta, início, resultado, código SIP, duração, MOS, jitter, perda e mais. Numa chamada não atendida, o motivo está em **Passos** e no **Histórico**.

## Comparar duas execuções

Execute a lista de novo, abra a aba **Comparar** e escolha a execução anterior. Ela mostra o que mudou entre as duas.

Com este script, uma execução faz no máximo 50 chamadas. Mude no passo do gatilho, em **Limites da execução**.

A seguir: [Monitorar uma rota](monitor-route.md).
