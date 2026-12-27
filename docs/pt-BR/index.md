---
template: home.html
hide:
  - navigation
  - toc
home:
  nav:
    - { name: Instalação, href: installation/ }
    - { name: Guia, href: user-guide/ }
    - { name: GitHub, href: "https://github.com/fabiohcsouza/sonare" }
  title:
    - Veja cada chamada,
    - mensagem por mensagem.
  lead: Um softphone SIP de código aberto para Windows, macOS e Linux.
  download: Baixar
  download_for: Baixar para {os}
  guide: Como instalar
  copy: Copiar o comando
  copied: Copiado
  ladder:
    label: >-
      Uma chamada de um softphone para um PABX: INVITE, 100 Trying, 180 Ringing, 200 OK e ACK, depois o
      áudio em RTP com MOS 4,38, jitter de 2,1 ms e nenhuma perda.
    calling: Chamando
    ringing: Tocando
    live: Em chamada
    jitter: jitter
    loss: perda
    replay: Repetir
  app: O app
  screens:
    - { name: Início, image: home, alt: Tela inicial do Sonare, line: "As chamadas do dia, a qualidade delas e as suas contas." }
    - { name: Histórico, image: history, alt: "Uma chamada no Histórico, com a escada SIP", line: "Cada chamada guarda a escada SIP, o log e o relatório RTP." }
    - { name: Ferramentas, image: tools, alt: "O leitor de trace mostrando por que a chamada falhou", line: "Cole um trace ou abra um .pcap e veja o que falhou." }
    - { name: Scripts, image: scripts, alt: A tela de Scripts, line: "Chamadas de teste montadas como fluxos, com resumo em gráficos." }
  more: O que mais ele faz
  facts:
    - { name: Contas, text: "Várias ao mesmo tempo: com registro, por IP ou locais. Importação em lote." }
    - { name: Chamadas, text: "Espera, DTMF, gravação, transferência direta e assistida, conferência." }
    - { name: Contatos, text: "Importação de CSV e vCard, BLF e mensagens SIP." }
    - { name: Testes de rede, text: "OPTIONS, DNS, certificado TLS, STUN, SIP ALG e MTU." }
    - { name: Calculadoras, text: "Banda, troncos (Erlang B), MOS, temporizadores SIP, digest, sub-rede." }
    - { name: Exportação, text: "Uma chamada como .pcap, cenário do SIPp ou .zip." }
    - { name: Automação, text: "Scripts com modelos, gatilhos e entradas; webhooks." }
    - { name: Privacidade, text: "As senhas ficam no cofre do sistema. Sem telemetria." }
    - { name: Desktop, text: "Temas, paleta de comandos, bandeja e atalhos globais." }
  footer: Links do projeto
  links:
    - { name: Changelog, href: "https://github.com/fabiohcsouza/sonare/blob/master/docs/pt-BR/CHANGELOG.md" }
    - { name: GitHub, href: "https://github.com/fabiohcsouza/sonare" }
    - { name: Segurança, href: security/ }
---
