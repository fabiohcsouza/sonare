# Practice lab

You end up with a PBX on your computer: extensions 1001, 1002 and 1003, an echo, a small IVR and a number that is always busy. You need Docker with Compose, Sonare, and ports 5060 and 10000 to 10039 free.

> **Keep it off the internet.** The passwords here are examples that anyone can read. The lab listens only on `127.0.0.1`, so only your computer reaches it. Do not open these ports on a router, and change the passwords before letting another machine in.

## Start it

1. Make a folder named `sonare-lab` and save the four files below in it.

2. In that folder, run:

    ```bash
    docker compose -p sonare-lab up -d
    ```

3. Check that the PBX has the three extensions:

```bash
docker compose -p sonare-lab exec asterisk asterisk -rx "pjsip show endpoints"
```

They show as `Unavailable` until something registers.

To stop and remove the lab:

```bash
docker compose -p sonare-lab down -v
```

## What answers

| Number        | Password         | What it does                                                                 |
| ------------- | ---------------- | ---------------------------------------------------------------------------- |
| 1001          | `change-me-1001` | An extension                                                                 |
| 1002          | `change-me-1002` | An extension                                                                 |
| 1003          | `change-me-1003` | An extension                                                                 |
| 600           |                  | Echo: you hear yourself                                                      |
| 700           |                  | Plays a tone; press 1 and it sends back `11`, press 2 and it sends back `22` |
| 486           |                  | Always busy: `486 Busy Here`                                                 |
| anything else |                  | `404 Not Found`                                                              |

The account server is `127.0.0.1`, port `5060`.

## The files

### compose.yml

[Download compose.yml](../assets/tutorials/lab-files/compose.yml)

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

[Download pjsip.conf](../assets/tutorials/lab-files/pjsip.conf)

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

[Download extensions.conf](../assets/tutorials/lab-files/extensions.conf)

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

[Download rtp.conf](../assets/tutorials/lab-files/rtp.conf)

```ini
[general]
rtpstart = 10000
rtpend = 10039
```

## Use it from another computer

Only on your own network:

1. Change the passwords in `pjsip.conf`.
2. Replace `127.0.0.1` with the address of the computer that runs Docker, in `compose.yml` (three lines) and in `pjsip.conf` (four lines).
3. Run `docker compose -p sonare-lab up -d --force-recreate`.

Next: [First call](first-call.md).
