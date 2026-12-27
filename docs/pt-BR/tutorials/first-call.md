# Primeira chamada

No fim você tem um ramal registrado, uma chamada para o eco e, na tela, a escada SIP e a qualidade dela. Você precisa do [laboratório](lab.md) no ar.

## Adicionar a conta

1. Abra **Contas** e clique em **Nova conta**.
2. Deixe **Registro** selecionado.
3. Preencha **Nome** `Lab 1001`, **Servidor** `127.0.0.1`, **Porta** `5060`, **Usuário (ramal)** `1001` e **Senha** `change-me-1001`.
4. Clique em **Criar conta**. A conta aparece como registrada.

## Ligar para o eco

1. Clique no botão redondo do canto, ou aperte Ctrl+D, para abrir o telefone.
2. Digite `600` e ligue.
3. Fale alguma coisa: você se ouve de volta.
4. Espere uns segundos e desligue.

## Ler a chamada

Abra **Histórico** e clique na chamada.

![Uma chamada para o eco no Histórico: qualidade em cima, escada SIP embaixo (app em inglês)](../../assets/images/tutorials/echo-ladder.png)

- **SIP** `200 OK`: a chamada foi atendida.
- **MOS**, de 1 a 5, é a qualidade da voz. No laboratório fica perto de 4,4. Abaixo de 3,8 dá para notar.
- **Jitter** e **Perda** dizem se os pacotes de áudio chegaram no ritmo e quantos não chegaram.
- **Ladder SIP** mostra as mensagens em ordem. O `401 Unauthorized` depois do primeiro `INVITE` é normal: o PBX pede a senha, e o Sonare manda o `INVITE` de novo com ela.

Clique numa mensagem para ler inteira. **SDP** mostra o codec que os dois lados combinaram.

A seguir: [Por que a chamada falhou](why-it-failed.md).
