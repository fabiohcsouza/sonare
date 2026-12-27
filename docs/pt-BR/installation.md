# Instalação

## Requisitos

- Python 3.14 ou mais novo e [uv](https://docs.astral.sh/uv/).
- Linux x86_64, Windows x86_64 ou macOS arm64: são as plataformas com wheel do simple-phone.
- Um cofre de senhas do sistema (Secret Service no Linux, Credential Manager no Windows, Keychain
  no macOS). Sem ele, as senhas valem só até fechar o Sonare.

## Dependências nativas

| Dependência  | De onde vem                         | Observação                                     |
| ------------ | ----------------------------------- | ---------------------------------------------- |
| PJSIP        | dentro do wheel do simple-phone     | Com TLS e SRTP no wheel de Linux               |
| Qt WebEngine | PySide6, instalado junto no Linux   | No Linux pede as bibliotecas de X11 ou Wayland |
| Áudio        | ALSA ou PulseAudio/PipeWire (Linux) | CoreAudio no macOS, WASAPI no Windows          |

## Pelo PyPI

```bash
uvx sonare                # abre
uv tool install sonare    # ou deixa instalado
```

No Linux, o `uv` compila o evdev (os atalhos globais) e precisa de um compilador C. No Debian e no Ubuntu:

```bash
sudo apt install build-essential
```

## A partir do código

```bash
uv sync
```

```bash
uv run sonare
```

### Falar e Ouvir (extra `voz`)

```bash
uv sync --extra voz
```

Instala `simple-phone[stt,tts]`: Piper e faster-whisper com o ONNX Runtime, cerca de 400 MB. No Python
3.15 o extra instala sem os motores (o ONNX Runtime ainda não publica wheel): use o 3.14. Nenhum modelo vem junto: baixe
você mesmo uma voz do Piper (`.onnx` e `.onnx.json`) e um modelo faster-whisper, e escolha os dois em
Ajustes › Voz.

## Abrir links `sip:` e `tel:` (Linux)

Copie `packaging/sonare.desktop` para `~/.local/share/applications/` e `packaging/sonare.svg`
para `~/.local/share/icons/hicolor/scalable/apps/`, e então:

```bash
xdg-mime default sonare.desktop x-scheme-handler/sip x-scheme-handler/tel
```

## Onde ficam os dados

| Sistema | Pasta                                   |
| ------- | --------------------------------------- |
| Linux   | `~/.local/share/sonare`                 |
| macOS   | `~/Library/Application Support/sonare`  |
| Windows | `%APPDATA%\sonare`                      |

Lá ficam `sonare.db` (contas sem senha, histórico, contatos, mensagens, automações) e
`recordings/`.

## Pacotes

Cada [release](https://github.com/fabiohcsouza/sonare/releases/latest) traz estes arquivos e o `SHA256SUMS`:

| Arquivo       | O que é                                                                        |
| ------------- | ------------------------------------------------------------------------------ |
| `.msi`        | Instalador de Windows (Briefcase). A última tela oferece abrir o Sonare        |
| `.zip`        | Windows portátil: descompacte e rode                                           |
| `.AppImage`   | Linux: um Python isolado com o Sonare instalado, empacotado com o appimagetool |
| `.dmg`        | macOS com chip Apple (Briefcase). Ainda sem versão para Intel                  |
| wheel e sdist | Saem de `uv build`                                                             |

O app empacotado em cada sistema, com dados inventados:

| Sistema | Janela                                      |
| ------- | ------------------------------------------- |
| Windows | ![Sonare no Windows](../images/windows.png) |
| macOS   | ![Sonare no macOS](../images/macos.png)     |
| Linux   | ![Sonare no Linux](../images/linux.png)     |

### Primeira vez

Nada é assinado ainda, então o sistema avisa na primeira vez.

- **Windows:** no aviso do SmartScreen, escolha "Mais informações" e depois "Executar assim mesmo".
- **macOS:** abra o `.dmg` e arraste o Sonare para Aplicativos. Abra uma vez e feche o aviso; depois vá em
  Ajustes do Sistema › Privacidade e Segurança e escolha "Abrir Mesmo Assim". Permita o microfone quando o
  Sonare pedir: sem ele, o outro lado não ouve nada. Para mudar depois: Privacidade e Segurança › Microfone.
- **Linux:** torne o arquivo executável: `chmod +x Sonare-*.AppImage`.

### No Arch

O `PKGBUILD` do projeto instala o AppImage da release:

```bash
curl -fsSL --create-dirs -o ~/sonare-bin/PKGBUILD https://raw.githubusercontent.com/fabiohcsouza/sonare/dev/packaging/aur/PKGBUILD
```

```bash
makepkg -si -D ~/sonare-bin
```

## Licença

O Sonare é GPL-2.0-or-later, porque embute o PJSIP pelo simple-phone. As outras dependências mantêm as
suas licenças; `uv tree` lista todas.
