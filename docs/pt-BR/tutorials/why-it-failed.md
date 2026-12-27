# Por que a chamada falhou

No fim você sabe onde olhar quando uma chamada não completa: Histórico, causa provável, um trace que alguém mandou e um `.pcap`. Você precisa do [laboratório](lab.md) e da conta da [Primeira chamada](first-call.md).

## Faça duas chamadas que falham

Ligue para `486` e depois para `999`.

## Histórico

1. Abra **Histórico** e escolha **Falhas**.
2. Abra a chamada para `486`. No alto aparece **Falhou 486**, o cartão **SIP** mostra `486 Busy Here` e **Encerrada por** diz que o outro lado recusou.
3. A chamada para `999` mostra `404 Not Found`: o PBX não tem esse número.

## Causa provável

1. Abra **Logs** e clique na linha do erro.
2. **Causa provável** explica o código em palavras simples. No `486`, diz que o destino está ocupado.
3. **Ver a chamada** leva de volta para a chamada no Histórico.

## Um trace que alguém mandou

O Sonare também lê chamadas que ele não fez. Abra **Ferramentas** > **Trace** e cole isto em **Trace, mensagem ou SDP** (dados inventados):

```text
2026/12/20 10:15:02.000000 192.168.1.20:5070 -> 198.51.100.10:5060
INVITE sip:+15550100123@pbx.example.com SIP/2.0
Via: SIP/2.0/UDP 192.168.1.20:5070;rport;branch=z9hG4bK1a2b3c
From: <sip:1001@pbx.example.com>;tag=8f2a
To: <sip:+15550100123@pbx.example.com>
Call-ID: 7d1c4e9a@192.168.1.20
CSeq: 1 INVITE
Contact: <sip:1001@192.168.1.20:5070>
Content-Type: application/sdp

v=0
o=- 1 1 IN IP4 192.168.1.20
s=-
c=IN IP4 192.168.1.20
t=0 0
m=audio 4000 RTP/AVP 8 0
a=rtpmap:8 PCMA/8000
a=rtpmap:0 PCMU/8000

2026/12/20 10:15:02.040000 198.51.100.10:5060 -> 192.168.1.20:5070
SIP/2.0 488 Not Acceptable Here
Via: SIP/2.0/UDP 192.168.1.20:5070;received=203.0.113.7;rport=40112;branch=z9hG4bK1a2b3c
From: <sip:1001@pbx.example.com>;tag=8f2a
To: <sip:+15550100123@pbx.example.com>;tag=b7
Call-ID: 7d1c4e9a@192.168.1.20
CSeq: 1 INVITE
Content-Length: 0

2026/12/20 10:15:02.060000 192.168.1.20:5070 -> 198.51.100.10:5060
ACK sip:+15550100123@pbx.example.com SIP/2.0
Via: SIP/2.0/UDP 192.168.1.20:5070;rport;branch=z9hG4bK1a2b3c
From: <sip:1001@pbx.example.com>;tag=8f2a
To: <sip:+15550100123@pbx.example.com>;tag=b7
Call-ID: 7d1c4e9a@192.168.1.20
CSeq: 1 ACK
Content-Length: 0
```

![O trace colado, o problema encontrado e a escada (app em inglês)](../../assets/images/tutorials/trace-refused.png)

A caixa acima da escada diz **A chamada foi recusada com 488 Not Acceptable Here.** Um `488` costuma ser problema de mídia: os dois lados não têm codec ou criptografia em comum. Abra **SDP** para ver o que foi oferecido (`PCMA` e `PCMU`) e compare com o que o outro lado aceita. Mensagens com `!` têm uma observação: clique nelas.

## Um .pcap

1. No Histórico, abra a chamada, clique em **Exportar** e escolha **Exportar como PCAP (só SIP)**.
2. Para ler uma captura, sua ou recebida, abra **Ferramentas** > **Trace** e clique em **Abrir um .pcap...**.

Para mandar a alguém tudo sobre uma chamada, escolha **Exportar tudo em um .zip**.

A seguir: [Conferir a rede](check-network.md).
