---
description: Um softphone SIP de código aberto para Windows, macOS e Linux. Faça chamadas e descubra por que elas falharam.
template: home.html
home:
  buttons:
    - { label: Começar, href: installation/, icon: lucide/rocket }
    - { label: GitHub, href: "https://github.com/fabiohcsouza/sonare", icon: fontawesome/brands/github }
  highlights:
    - { icon: lucide/phone, title: "Softphone", text: "Chamadas em várias contas ao mesmo tempo: espera, transferência, conferência e gravação." }
    - { icon: lucide/activity, title: "Por que a chamada falhou", text: "Cada chamada guarda a escada SIP, os logs e o relatório RTP, com a causa provável do erro." }
    - { icon: lucide/workflow, title: "Scripts e URA", text: "Scripts que ligam e atendem sozinhos, montados num fluxo que você arrasta e solta." }
    - { icon: lucide/network, title: "Ferramentas de rede", text: "Testes de OPTIONS, DNS, TCP, TLS, STUN, SIP ALG e MTU, trace e leitor de .pcap." }
    - { icon: lucide/shield-check, title: "Privado por padrão", text: "Senhas no cofre do sistema, sem telemetria, verificação de versão desligada." }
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
  screens:
    - { name: Início, image: home, alt: "Início do Sonare", line: "As chamadas do dia, o keep alive e as suas contas." }
    - { name: Discador, image: dialpad, alt: "Contatos com o discador aberto ao lado", line: "O discador fica aberto ao lado de qualquer tela, aqui Contatos com BLF." }
    - { name: Contas, image: accounts, alt: "A lista de contas", line: "Várias contas ao mesmo tempo, cada uma com seu estado." }
    - { name: Mensagens, image: messages, alt: "Uma conversa em Mensagens", line: "Mensagens SIP, uma conversa por contato." }
    - { name: Histórico, image: history, alt: "Uma chamada no Histórico, com a escada SIP", line: "Cada chamada guarda a escada SIP, o log e o relatório RTP." }
    - { name: Ferramentas, image: tools, alt: "Os testes de rede em Ferramentas", line: "Testes de rede: DNS, TCP, TLS, SIP ALG e NAT." }
    - { name: Scripts, image: scripts, alt: "Um script aberto no editor", line: "Chamadas de teste em fluxos: arraste um passo para reordenar." }
    - { name: Logs, image: logs, alt: "A tela de Logs", line: "Linhas SIP, RTP e DTMF, com a causa provável dos erros." }
---

<!-- rumdl-disable MD041 -->
Os [exemplos](examples.md) mostram os scripts em uso: uma URA, uma lista de números, uma rota vigiada, uma chamada que falhou.
A lista completa do que o Sonare faz está em [recursos](features.md).
