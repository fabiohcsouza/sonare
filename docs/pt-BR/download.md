---
description: Instaladores para Windows, macOS e Linux, e outros jeitos de conseguir o app.
tokens: true
---

# Baixar

Versão %%VERSION%%. As anteriores e as notas de cada uma estão no [GitHub](https://github.com/fabiohcsouza/sonare/releases); confira o arquivo com o
[`SHA256SUMS`](https://github.com/fabiohcsouza/sonare/releases/download/v%%VERSION%%/SHA256SUMS).

## Instaladores

<div class="grid cards cols-3" markdown>

-   :fontawesome-brands-windows: **Windows** <span class="folio-info" tabindex="0" role="note" aria-label="Windows x86_64. O ZIP portátil roda sem instalar: descompacte e execute o Sonare.exe." data-tip="Windows x86_64. O ZIP portátil roda sem instalar: descompacte e execute o Sonare.exe.">:lucide-info:</span>

    [Baixar .msi](https://github.com/fabiohcsouza/sonare/releases/download/v%%VERSION%%/Sonare-%%VERSION%%.msi){ .md-button .md-button--primary } [Portátil .zip](https://github.com/fabiohcsouza/sonare/releases/download/v%%VERSION%%/Sonare-%%VERSION%%.zip){ .md-button }

-   :fontawesome-brands-apple: **macOS** <span class="folio-info" tabindex="0" role="note" aria-label="Apple silicon (M1 ou mais novo)." data-tip="Apple silicon (M1 ou mais novo).">:lucide-info:</span>

    [Baixar .dmg](https://github.com/fabiohcsouza/sonare/releases/download/v%%VERSION%%/Sonare-%%VERSION%%-macos-apple-silicon.dmg){ .md-button .md-button--primary }

-   :fontawesome-brands-linux: **Linux** <span class="folio-info" tabindex="0" role="note" aria-label="Linux x86_64. Torne o arquivo executável antes de rodar: chmod +x Sonare-*.AppImage." data-tip="Linux x86_64. Torne o arquivo executável antes de rodar: chmod +x Sonare-*.AppImage.">:lucide-info:</span>

    [Baixar .AppImage](https://github.com/fabiohcsouza/sonare/releases/download/v%%VERSION%%/Sonare-%%VERSION%%-x86_64.AppImage){ .md-button .md-button--primary }

</div>

## Verificar

Compare o SHA256 do arquivo com o hash de mesmo nome no
[`SHA256SUMS`](https://github.com/fabiohcsouza/sonare/releases/download/v%%VERSION%%/SHA256SUMS).

=== "Linux"

    ```bash
    sha256sum --ignore-missing -c SHA256SUMS
    ```

=== "macOS"

    ```bash
    shasum -a 256 Sonare-%%VERSION%%-macos-apple-silicon.dmg
    ```

=== "Windows"

    ```powershell
    Get-FileHash .\Sonare-*.msi -Algorithm SHA256
    ```

Os arquivos não são assinados, então o sistema avisa na primeira vez: [Primeira vez](installation.md#primeira-vez).

## Outros jeitos

=== "uv"

    Com o [uv](https://docs.astral.sh/uv/) e Python 3.14 ou mais novo.

    Rode sem instalar:

    ```bash
    uvx sonare@latest
    ```

    Instale e mantenha instalado:

    ```bash
    uv tool install sonare@latest
    ```

    Depois, abra com `sonare`.

=== "Source"

    Clone o repositório e rode a partir dele:

    ```bash
    git clone https://github.com/fabiohcsouza/sonare
    cd sonare
    uv sync
    uv run sonare
    ```

=== "Arch"

    No Arch, o `PKGBUILD` do projeto instala o AppImage da versão:

    ```bash
    curl -fsSL --create-dirs -o ~/sonare-bin/PKGBUILD https://raw.githubusercontent.com/fabiohcsouza/sonare/dev/packaging/aur/PKGBUILD
    makepkg -si -D ~/sonare-bin
    ```

Próximo: [Instalação](installation.md) para Windows, Linux e o extra `voz`.
