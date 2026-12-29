---
description: Um softphone SIP de código aberto para Windows, macOS e Linux. Faça chamadas e descubra por que elas falharam.
template: home.html
home:
  buttons:
    - { label: Começar, href: installation/, icon: lucide/rocket }
    - { label: Baixar, href: download/, icon: lucide/download }
    - { label: GitHub, href: "https://github.com/fabiohcsouza/sonare", icon: fontawesome/brands/github }
  highlights:
    - { icon: lucide/phone, title: "Softphone", text: "Chamadas em várias contas ao mesmo tempo: espera, transferência, conferência e gravação." }
    - { icon: lucide/activity, title: "Por que a chamada falhou", text: "Cada chamada guarda a escada SIP, os logs e o relatório RTP, com a causa provável do erro." }
    - { icon: lucide/workflow, title: "Scripts e URA", text: "Scripts que ligam e atendem sozinhos, montados num fluxo que você arrasta e solta." }
    - { icon: lucide/network, title: "Ferramentas de rede", text: "Testes de OPTIONS, DNS, TCP, TLS, STUN, SIP ALG e MTU, trace e leitor de .pcap." }
    - { icon: lucide/shield-check, title: "Privado por padrão", text: "Senhas no cofre do sistema, sem telemetria." }
    - { icon: lucide/monitor, title: "Windows, macOS e Linux", text: "O mesmo app nos três sistemas, em português e inglês." }
  install: uvx sonare
  app: O app
  ladder:
    label: >-
      Uma chamada de um softphone para um PABX: INVITE, 100 Trying, 180 Ringing, 200 OK, ACK, áudio RTP
      nos dois sentidos, depois BYE e 200 OK. MOS 4,38, jitter de 2,1 ms, sem perda. Escolha uma mensagem
      para ler o texto.
    calling: Chamando
    ringing: Tocando
    live: Em chamada
    ended: Encerrada
    message: Mensagem SIP
    jitter: jitter
    loss: perda
    replay: Repetir
  demo_title: Demonstração clicável do Sonare
  demo_note: "Clique à vontade: menu, chamadas, ferramentas. É o app com dados inventados: nada é salvo e nenhuma chamada é feita."
---

<!-- rumdl-disable MD041 -->
Os [exemplos](examples.md) mostram os scripts em uso: uma URA, uma lista de números, uma rota vigiada, uma chamada que falhou.
A lista completa do que o Sonare faz está em [recursos](features.md).
