---
template: home.html
hide:
  - navigation
  - toc
home:
  nav:
    - { name: Instalação, href: installation/ }
    - { name: Tutoriais, href: tutorials/ }
    - { name: Guia, href: user-guide/ }
    - { name: GitHub, href: "https://github.com/fabiohcsouza/sonare" }
  title:
    - Realize chamadas e faça troubleshooting em tempo real.
  lead: Um softphone SIP multiplataforma e de código aberto, para Windows, macOS e Linux.
  download: Baixar
  download_for: Baixar para {os}
  guide: Como instalar
  copy: Copiar o comando
  copied: Copiado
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
  app: O app
  screens:
    - { name: Início, image: home, alt: "Início do Sonare", line: "As chamadas do dia, o keep alive e as suas contas." }
    - { name: Discador, image: dialpad, alt: "Contatos com o discador aberto ao lado", line: "O discador fica aberto ao lado de qualquer tela, aqui Contatos com BLF." }
    - { name: Contas, image: accounts, alt: "A lista de contas", line: "Várias contas ao mesmo tempo, cada uma com seu estado." }
    - { name: Mensagens, image: messages, alt: "Uma conversa em Mensagens", line: "Mensagens SIP, uma conversa por contato." }
    - { name: Histórico, image: history, alt: "Uma chamada no Histórico, com a escada SIP", line: "Cada chamada guarda a escada SIP, o log e o relatório RTP." }
    - { name: Ferramentas, image: tools, alt: "Os testes de rede em Ferramentas", line: "Testes de rede: DNS, TCP, TLS, SIP ALG e NAT." }
    - { name: Scripts, image: scripts, alt: "Um script aberto no editor", line: "Chamadas de teste em fluxos: arraste um passo para reordenar." }
    - { name: Logs, image: logs, alt: "A tela de Logs", line: "Linhas SIP, RTP e DTMF, com a causa provável dos erros." }
  toolset:
    heading: Mais que um softphone
    lead: "Também é um conjunto de ferramentas SIP: scripts que ligam e atendem sozinhos e telas que mostram por que uma chamada falhou."
    tutorials: Tutoriais
    ivr: { title: Simule uma URA, line: "Atenda a chamada, toque o seu menu e siga o dígito." }
    steps: { trigger: Chamada recebida, answer: Atender, menu: Menu (URA), transfer: Transferir, play: Tocar áudio, goto: Ir para, back: o menu }
    uses:
      - { title: Teste números em lote, line: "Ligue várias vezes para cada número e veja MOS, jitter, PDD e tempo até atender em gráficos.", example: "2001, 2002, 2003 · 5 × 15 s" }
      - { title: Vigie uma rota, line: "Ligue a cada 15 minutos e receba um aviso quando falhar.", example: "a cada 15 min → Ligar → Qualidade" }
      - { title: Descubra por que falhou, line: "Cole um trace ou abra um .pcap e verifique cada mensagem.", example: "488 Not Acceptable Here" }
  features: Funcionalidades
  manual: Ler o guia de uso
  groups:
    - name: Chamadas
      items:
        - "Espera e mudo"
        - "Teclado e DTMF"
        - "Transferência direta"
        - "Transferência assistida"
        - "Conferência"
        - "Várias chamadas ao mesmo tempo"
        - "Gravação de chamadas"
        - "Tocar áudio na chamada"
        - "Texto em tempo real (RTT)"
        - "Mídia antecipada (183)"
        - "Recusar com 486 ou 480"
        - "Rediscar"
    - name: Contas
      items:
        - "Várias contas ao mesmo tempo"
        - "Registro, por IP, local"
        - "Ligação direta por URI"
        - "UDP, TCP e TLS"
        - "SRTP"
        - "DTMF: RFC 4733, INFO, in-band"
        - "Ordem dos codecs"
        - "Regras de dial plan"
        - "Atender automático"
        - "Não perturbe"
        - "Toque por conta"
        - "Keep alive por OPTIONS"
        - "Importar e editar em lote"
    - name: Contatos e mensagens
      items:
        - "Favoritos e notas"
        - "Importação de vCard e CSV"
        - "Livre ou ocupado (BLF)"
        - "Conversas por SIP MESSAGE"
        - "Status de entrega e reenvio"
        - "Aviso de digitação"
        - "Filtro e contador de não lidas"
    - name: Início
      items:
        - "Resumo do dia"
        - "MOS, jitter e perda"
        - "Avisos com botão de correção"
        - "Latência do keep alive"
        - "Gráficos por período"
        - "Scripts fixados"
        - "Cards que você organiza"
    - name: Histórico e diagnóstico
      items:
        - "Busca e filtros"
        - "Escada SIP"
        - "Oferta e resposta SDP"
        - "Diálogo e tempos"
        - "Relatório RTP"
        - "Logs: SIP, RTP, DTMF"
        - "Causa provável dos erros"
        - "Notas e tags"
        - "Comparar duas chamadas"
        - "Player de gravação, duas trilhas"
        - "Exportar .pcap, SIPp, .zip"
        - "Lista de chamadas em CSV"
    - name: Ferramentas
      items:
        - "OPTIONS"
        - "DNS e TCP"
        - "Certificado TLS"
        - "STUN, SIP ALG, MTU"
        - "Leitor de trace e .pcap"
        - "SIP-I (ISUP)"
        - "Verificação de mensagens"
        - "Inspetor de URI"
        - "Códigos SIP"
        - "Teste de discagem"
    - name: Calculadoras
      items:
        - "Banda por codec"
        - "Troncos (Erlang B)"
        - "MOS"
        - "Timers SIP"
        - "Resposta digest"
        - "Sub-redes"
    - name: Scripts e automação
      items:
        - "Editor de fluxos arrasta e solta"
        - "26 passos, 10 modelos"
        - "Manual, intervalo ou cron"
        - "Ao receber chamada"
        - "Ao registrar a conta"
        - "Falar e Ouvir (extra voz)"
        - "Entradas e variáveis"
        - "Resumo, gráficos e CSV"
        - "Comparar execuções"
        - "Webhooks e notificações"
        - "Só destinos autorizados"
    - name: Desktop e plataformas
      items:
        - "Windows, macOS, Linux"
        - "No PyPI: uvx sonare"
        - "Inglês e português"
        - "Temas e cores de destaque"
        - "Paleta de comandos (Ctrl+K)"
        - "Atalhos de teclado"
        - "Atalhos globais"
        - "Bandeja e notificações"
        - "Perfis"
        - "Layout para janela estreita"
        - "Links sip: e tel:"
    - name: Privacidade e dados
      items:
        - "Senhas no cofre do sistema"
        - "Sem telemetria"
        - "Variáveis e segredos"
        - "Configuração em .zip"
        - "Senhas cifradas na exportação"
        - "Editar config.toml"
        - "Aviso de versão desligado"
        - "Código aberto, GPL-2.0-or-later"
  footer: Links do projeto
  links:
    - { name: PyPI, href: "https://pypi.org/project/sonare/" }
    - { name: Releases, href: "https://github.com/fabiohcsouza/sonare/releases" }
    - { name: Changelog, href: "https://github.com/fabiohcsouza/sonare/blob/master/docs/pt-BR/CHANGELOG.md" }
    - { name: GitHub, href: "https://github.com/fabiohcsouza/sonare" }
    - { name: Segurança, href: security/ }
---
