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

### uvx

Com o [uv](https://docs.astral.sh/uv/) e Python 3.14 ou mais novo, rode sem instalar:

```bash
uvx sonare@latest
```

### uv tool

Instale e mantenha instalado:

```bash
uv tool install sonare@latest
```

Depois, abra com `sonare`.

### Clonar o repositório

```bash
git clone https://github.com/fabiohcsouza/sonare
cd sonare
uv sync
uv run sonare
```

### Arch

No Arch, o `PKGBUILD` do projeto instala o AppImage da versão:

```bash
curl -fsSL --create-dirs -o ~/sonare-bin/PKGBUILD https://raw.githubusercontent.com/fabiohcsouza/sonare/dev/packaging/aur/PKGBUILD
makepkg -si -D ~/sonare-bin
```

Mais notas em [Instalação](installation.md): Windows, Linux e o extra `voz`.

Os arquivos não são assinados, então o sistema avisa na primeira vez: [Primeira execução](installation.md#primeira-vez).
