# Conferir a rede

No fim você sabe se um servidor responde e o que existe entre você e ele. Você precisa do Sonare; os exemplos usam o [laboratório](lab.md).

## Ele responde? OPTIONS

1. Abra **Ferramentas** > **OPTIONS**.
2. Em **Destino**, digite `sip:127.0.0.1` e clique em **Enviar OPTIONS**.
3. Leia o resultado:

| Resultado      | O que significa                                                                                                                   |
| -------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| `200`          | O servidor está vivo                                                                                                              |
| `401` ou `407` | Vivo, e pede autenticação. O Sonare manda o OPTIONS sem senha, então um PBX costuma responder assim. O laboratório responde `401` |
| sem resposta   | Nada voltou: endereço ou porta errados, servidor fora do ar ou um firewall                                                        |

Clique num resultado para ver o que foi enviado e recebido.

## O que tem no caminho? Rede

1. Abra **Ferramentas** > **Rede**.
2. Preencha **Host** e **Porta**. No laboratório: `127.0.0.1` e `5060`.
3. Preencha **Servidor STUN (opcional)** para testar NAT e clique em **Testar**.

![Teste de rede do laboratório (app em inglês)](../../assets/images/tutorials/network-test.png)

| Cartão                     | O que ele conta                                                                                                               | No laboratório                              |
| -------------------------- | ----------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------- |
| Host e porta               | Os endereços do nome (A/AAAA) e se o TCP conecta, com o tempo                                                                 | `conectou em` poucos ms                     |
| Registros SRV              | Onde o domínio diz que ficam os servidores SIP. `nenhum registro` não é problema se você usa o endereço direto                | Não se aplica a um endereço IP              |
| TLS                        | Se o TLS responde, para quem é o certificado, quem emitiu e quantos dias faltam                                               | Conexão recusada: o laboratório não tem TLS |
| NAT (com um servidor STUN) | O seu endereço visto de fora. **Atrás de NAT: o endereço foi reescrito na saída** é comum e não é problema quando o PBX trata | Não aparece sem um servidor STUN            |
| SIP ALG                    | Se um roteador altera o SIP no caminho                                                                                        | Pede um servidor fora da sua rede           |
| MTU                        | O maior pacote que chega inteiro                                                                                              | Uma rede local comum leva 1500 bytes        |

O que fazer:

- **SIP ALG encontrado: algo no caminho reescreve o SIP**: desligue o SIP ALG no roteador, ou use TLS na conta. Teste com um servidor fora da sua rede. Um ALG que desfaz a própria alteração na resposta não aparece aqui.
- **Sem resposta a pacotes acima de** um tamanho, ou um limite menor que o esperado: use TCP ou TLS na conta para mensagens SIP grandes.
- Certificado vencido ou não aceito: renove no servidor.

A seguir: [Seu primeiro script](first-script.md).
