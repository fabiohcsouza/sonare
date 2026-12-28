# Instalação

## Baixar { #pacotes }

Pegue o arquivo do seu sistema na
[release mais recente](https://github.com/fabiohcsouza/sonare/releases/latest), que também traz o `SHA256SUMS`.

| Sistema               | Arquivo                                                        |
| --------------------- | -------------------------------------------------------------- |
| Windows x86_64        | instalador `.msi` (oferece abrir o Sonare) ou `.zip` portátil  |
| macOS com chip Apple  | `.dmg` (ainda sem versão para Intel)                           |
| Linux x86_64          | `.AppImage`                                                    |
| Arch Linux            | o `PKGBUILD` do projeto, [abaixo](#arch)                       |
| PyPI                  | `uvx sonare`, [abaixo](#pypi)                                  |

<div class="systems" markdown>

![Sonare no Windows](../assets/images/windows.png)
![Sonare no macOS](../assets/images/macos.png)
![Sonare no Linux](../assets/images/linux.png)

</div>

### No Arch { #arch }

O `PKGBUILD` instala o AppImage da release:

```bash
curl -fsSL --create-dirs -o ~/sonare-bin/PKGBUILD https://raw.githubusercontent.com/fabiohcsouza/sonare/dev/packaging/aur/PKGBUILD
```

```bash
makepkg -si -D ~/sonare-bin
```

## Primeira vez { #primeira-vez }

Nada é assinado ainda, então o sistema avisa na primeira vez.

- **Windows:** no aviso do SmartScreen, escolha "Mais informações" e depois "Executar assim mesmo".
- **macOS:** abra o `.dmg` e arraste o Sonare para Aplicativos. Abra uma vez e feche o aviso; depois vá em
  Ajustes do Sistema › Privacidade e Segurança e escolha "Abrir Mesmo Assim". Permita o microfone quando o
  Sonare pedir: sem ele, o outro lado não ouve nada. Para mudar depois: Privacidade e Segurança › Microfone.
- **Linux:** torne o arquivo executável: `chmod +x Sonare-*.AppImage`.

## Pelo PyPI { #pypi }

Com o [uv](https://docs.astral.sh/uv/) e Python 3.14 ou mais novo:

```bash
uvx sonare                # abre
uv tool install sonare    # ou deixa instalado
uvx sonare@latest         # a versão mais nova
uvx --from git+https://github.com/fabiohcsouza/sonare@dev sonare    # ainda não lançado, para testar
```

No Windows, o Sonare instalado com `uv tool install` entra no menu Iniciar na primeira vez que abre, e
o `sonarew` abre sem janela de console. O `uv tool uninstall sonare` deixa essa entrada para trás:
apague-a pelo menu.

No Linux, o `uv` compila o evdev (os atalhos globais) e precisa de um compilador C. No Debian e no Ubuntu:

```bash
sudo apt install build-essential
```

## A partir do código

```bash
uv sync
uv run sonare
```

## Falar e Ouvir (extra `voz`)

```bash
uv sync --extra voz
```

Instala `simple-phone[stt,tts]`: Piper e faster-whisper com o ONNX Runtime, cerca de 400 MB. No Python
3.15 o extra instala sem os motores (o ONNX Runtime ainda não publica wheel): use o 3.14. Nenhum modelo
vem junto: baixe você mesmo uma voz do Piper (`.onnx` e `.onnx.json`) e um modelo faster-whisper, e
escolha os dois em Ajustes › Voz.

## Abrir links `sip:` e `tel:` (Linux)

Copie `packaging/sonare.desktop` para `~/.local/share/applications/` e `packaging/sonare.svg`
para `~/.local/share/icons/hicolor/scalable/apps/`, e então:

```bash
xdg-mime default sonare.desktop x-scheme-handler/sip x-scheme-handler/tel
```

## Onde ficam os dados

| Sistema | Pasta                                  |
| ------- | -------------------------------------- |
| Linux   | `~/.local/share/sonare`                |
| macOS   | `~/Library/Application Support/sonare` |
| Windows | `%APPDATA%\sonare`                     |

Lá ficam `sonare.db` (contas sem senha, histórico, contatos, mensagens, automações) e
`recordings/`.

## Requisitos

- Linux x86_64, Windows x86_64 ou macOS arm64: são as plataformas com wheel do simple-phone. O PJSIP vem
  dentro desse wheel, com TLS e SRTP no Linux.
- Python 3.14 ou mais novo e o uv, para rodar pelo PyPI ou pelo código.
- Um cofre de senhas do sistema (Secret Service no Linux, Credential Manager no Windows, Keychain no
  macOS). Sem ele, as senhas valem só até fechar o Sonare.
- No Linux, as bibliotecas de X11 ou Wayland (para o Qt WebEngine) e ALSA ou PulseAudio/PipeWire. O macOS
  usa CoreAudio; o Windows, WASAPI.

## Licença

O Sonare é GPL-2.0-or-later, porque embute o PJSIP pelo simple-phone.
