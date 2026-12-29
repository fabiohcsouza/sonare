# Baixar

Versão 0.0.47. As anteriores e as notas de cada uma estão no [GitHub](https://github.com/fabiohcsouza/sonare/releases); confira o arquivo com o
[`SHA256SUMS`](https://github.com/fabiohcsouza/sonare/releases/download/v0.0.47/SHA256SUMS).

| Sistema                     | Arquivo                                                                                                                                           |
| --------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| Windows x86_64 (instalador) | [`Sonare-0.0.47.msi`](https://github.com/fabiohcsouza/sonare/releases/download/v0.0.47/Sonare-0.0.47.msi)                                         |
| Windows x86_64 (portátil)   | [`Sonare-0.0.47.zip`](https://github.com/fabiohcsouza/sonare/releases/download/v0.0.47/Sonare-0.0.47.zip)                                         |
| macOS com chip Apple        | [`Sonare-0.0.47-macos-apple-silicon.dmg`](https://github.com/fabiohcsouza/sonare/releases/download/v0.0.47/Sonare-0.0.47-macos-apple-silicon.dmg) |
| Linux x86_64                | [`Sonare-0.0.47-x86_64.AppImage`](https://github.com/fabiohcsouza/sonare/releases/download/v0.0.47/Sonare-0.0.47-x86_64.AppImage)                 |

## Outros jeitos

Com o [uv](https://docs.astral.sh/uv/) e Python 3.14 ou mais novo:

```bash
uvx sonare                # abre
uv tool install sonare    # ou deixa instalado
uvx sonare@latest         # a versão mais nova
uvx --from git+https://github.com/fabiohcsouza/sonare@dev sonare    # ainda não lançado, para testar
uv tool install --reinstall https://github.com/fabiohcsouza/sonare/archive/refs/heads/dev.zip    # o mesmo, instalado e sem git
```

A partir do código:

```bash
uv sync
uv run sonare
```

No Arch, o `PKGBUILD` do projeto instala o AppImage da versão:

```bash
curl -fsSL --create-dirs -o ~/sonare-bin/PKGBUILD https://raw.githubusercontent.com/fabiohcsouza/sonare/dev/packaging/aur/PKGBUILD
makepkg -si -D ~/sonare-bin
```

Mais notas em [Instalação](installation.md): Windows, Linux e o extra `voz`.

Os arquivos não são assinados, então o sistema avisa na primeira vez: [Primeira execução](installation.md#primeira-vez).
