---
description: Installers for Windows, macOS and Linux, and other ways to get the app.
tokens: true
---

# Download

Version %%VERSION%%. Older ones and the release notes are on [GitHub](https://github.com/fabiohcsouza/sonare/releases); check a file against
[`SHA256SUMS`](https://github.com/fabiohcsouza/sonare/releases/download/v%%VERSION%%/SHA256SUMS).

## Installers

<div class="grid cards cols-3" markdown>

-   :fontawesome-brands-windows: **Windows** <span class="folio-info" tabindex="0" role="note" aria-label="Windows x86_64. The portable ZIP runs without installing: unpack it and run Sonare.exe." data-tip="Windows x86_64. The portable ZIP runs without installing: unpack it and run Sonare.exe.">:lucide-info:</span>

    [Download .msi](https://github.com/fabiohcsouza/sonare/releases/download/v%%VERSION%%/Sonare-%%VERSION%%.msi){ .md-button .md-button--primary } [Portable .zip](https://github.com/fabiohcsouza/sonare/releases/download/v%%VERSION%%/Sonare-%%VERSION%%.zip){ .md-button }

-   :fontawesome-brands-apple: **macOS** <span class="folio-info" tabindex="0" role="note" aria-label="Apple silicon (M1 or newer)." data-tip="Apple silicon (M1 or newer).">:lucide-info:</span>

    [Download .dmg](https://github.com/fabiohcsouza/sonare/releases/download/v%%VERSION%%/Sonare-%%VERSION%%-macos-apple-silicon.dmg){ .md-button .md-button--primary }

-   :fontawesome-brands-linux: **Linux** <span class="folio-info" tabindex="0" role="note" aria-label="Linux x86_64. Make the file executable before running it: chmod +x Sonare-*.AppImage." data-tip="Linux x86_64. Make the file executable before running it: chmod +x Sonare-*.AppImage.">:lucide-info:</span>

    [Download .AppImage](https://github.com/fabiohcsouza/sonare/releases/download/v%%VERSION%%/Sonare-%%VERSION%%-x86_64.AppImage){ .md-button .md-button--primary }

</div>

## Verify

Compare the file's SHA256 with the hash of the same name in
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

The files are not signed, so the system warns the first time: [First run](installation.md#first-run).

## Other ways

=== "uv"

    With [uv](https://docs.astral.sh/uv/) and Python 3.14 or newer.

    Run it without installing:

    ```bash
    uvx sonare@latest
    ```

    Install it and keep it:

    ```bash
    uv tool install sonare@latest
    ```

    After that, open it with `sonare`.

=== "Source"

    Clone the repository and run it from there:

    ```bash
    git clone https://github.com/fabiohcsouza/sonare
    cd sonare
    uv sync
    uv run sonare
    ```

=== "Arch"

    The project's `PKGBUILD` installs the AppImage of the release:

    ```bash
    curl -fsSL --create-dirs -o ~/sonare-bin/PKGBUILD https://raw.githubusercontent.com/fabiohcsouza/sonare/dev/packaging/aur/PKGBUILD
    makepkg -si -D ~/sonare-bin
    ```

Next: [Install](installation.md) for Windows, Linux and the `voz` extra.
