# Laboratório de treino

No fim você tem um PBX no seu computador: ramais 1001, 1002 e 1003, um eco, uma URA pequena e um número sempre ocupado. Você precisa do Docker com Compose, do Sonare e das portas 5060 e 10000 a 10039 livres.

> **Deixe fora da internet.** As senhas daqui são exemplos que qualquer um lê. O laboratório escuta só em `127.0.0.1`, então só o seu computador chega nele. Não abra essas portas no roteador e troque as senhas antes de deixar outra máquina entrar.

## Subir

1. Crie uma pasta chamada `sonare-lab` e salve nela os quatro arquivos abaixo.

2. Dentro da pasta, execute:

    ```bash
    docker compose -p sonare-lab up -d
    ```

3. Confira que o PBX tem os três ramais:

```bash
docker compose -p sonare-lab exec asterisk asterisk -rx "pjsip show endpoints"
```

Eles aparecem como `Unavailable` até alguém registrar.

Para parar e remover o laboratório:

```bash
docker compose -p sonare-lab down -v
```

## Quem atende

| Número         | Senha            | O que faz                                                             |
| -------------- | ---------------- | --------------------------------------------------------------------- |
| 1001           | `change-me-1001` | Um ramal                                                              |
| 1002           | `change-me-1002` | Um ramal                                                              |
| 1003           | `change-me-1003` | Um ramal                                                              |
| 600            |                  | Eco: você se ouve                                                     |
| 700            |                  | Toca um tom; aperte 1 e ele devolve `11`, aperte 2 e ele devolve `22` |
| 486            |                  | Sempre ocupado: `486 Busy Here`                                       |
| qualquer outro |                  | `404 Not Found`                                                       |

O servidor da conta é `127.0.0.1`, porta `5060`.

## Os arquivos

### compose.yml

[Baixar compose.yml](/sonare/tutorials/lab-files/compose.yml)

```yaml
services:
  asterisk:
    image: andrius/asterisk@sha256:9dd770172add68dd06eaf62396d74890b0df427906619c1cf0813afe0c5e4421  # 23.5.0
    ports:  # only this computer reaches them
      - "127.0.0.1:5060:5060/udp"
      - "127.0.0.1:5060:5060/tcp"
      - "127.0.0.1:10000-10039:10000-10039/udp"
    volumes:
      - ./pjsip.conf:/etc/asterisk/pjsip.conf:ro
      - ./extensions.conf:/etc/asterisk/extensions.conf:ro
      - ./rtp.conf:/etc/asterisk/rtp.conf:ro
```

### pjsip.conf

[Baixar pjsip.conf](/sonare/tutorials/lab-files/pjsip.conf)

```ini
; Practice PBX. The passwords are examples: change them.
[udp]
type = transport
protocol = udp
bind = 0.0.0.0:5060
external_signaling_address = 127.0.0.1
external_media_address = 127.0.0.1

[tcp]
type = transport
protocol = tcp
bind = 0.0.0.0:5060
external_signaling_address = 127.0.0.1
external_media_address = 127.0.0.1

[phone](!)
type = endpoint
context = lab
disallow = all
allow = alaw,ulaw
direct_media = no
rtp_symmetric = yes
force_rport = yes
rewrite_contact = yes

[login](!)
type = auth
auth_type = userpass

[line](!)
type = aor
max_contacts = 3
remove_existing = yes

[1001](phone)
auth = 1001
aors = 1001
[1001](login)
username = 1001
password = change-me-1001
[1001](line)

[1002](phone)
auth = 1002
aors = 1002
[1002](login)
username = 1002
password = change-me-1002
[1002](line)

[1003](phone)
auth = 1003
aors = 1003
[1003](login)
username = 1003
password = change-me-1003
[1003](line)
```

### extensions.conf

[Baixar extensions.conf](/sonare/tutorials/lab-files/extensions.conf)

```ini
[lab]
; the extensions call each other
exten => _100[123],1,Dial(PJSIP/${EXTEN},30)
 same => n,Hangup()

; echo: you hear yourself
exten => 600,1,Answer()
 same => n,Echo()
 same => n,Hangup()

; IVR: a tone, then press 1 or 2
exten => 700,1,Goto(ivr,s,1)

; a number that always fails: busy (486)
exten => 486,1,Hangup(17)

[ivr]
exten => s,1,Answer()
 same => n,Wait(1)
 same => n,Playtones(425)
 same => n,WaitExten(10)
 same => n,Hangup()

; option 1 answers with the digits 11, option 2 with 22
exten => 1,1,StopPlaytones()
 same => n,Wait(1)
 same => n,SendDTMF(11)
 same => n,Wait(3)
 same => n,Hangup()

exten => 2,1,StopPlaytones()
 same => n,Wait(1)
 same => n,SendDTMF(22)
 same => n,Wait(3)
 same => n,Hangup()
```

### rtp.conf

[Baixar rtp.conf](/sonare/tutorials/lab-files/rtp.conf)

```ini
[general]
rtpstart = 10000
rtpend = 10039
```

## Usar de outro computador

Só na sua própria rede:

1. Troque as senhas no `pjsip.conf`.
2. Troque `127.0.0.1` pelo endereço do computador que roda o Docker, no `compose.yml` (três linhas) e no `pjsip.conf` (quatro linhas).
3. Execute `docker compose -p sonare-lab up -d --force-recreate`.

A seguir: [Primeira chamada](first-call.md).
