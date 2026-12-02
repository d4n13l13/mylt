#!/bin/bash
set -e

REPO="d4n13l13/mylt"
OS="$(uname -s)"
ARCH="$(uname -m)"

mkdir -p "$HOME/.local/bin"

if [ "$OS" = "Darwin" ]; then
    [ "$ARCH" = "arm64" ] && ASSET="mylt-macos-arm64.zip" || ASSET="mylt-macos-intel.zip"
    curl -fsSL "https://github.com/$REPO/releases/latest/download/$ASSET" -o /tmp/mylt.zip
    rm -rf "/Applications/My Little Terminal.app"
    unzip -qo /tmp/mylt.zip -d /Applications/
    ln -sf "/Applications/My Little Terminal.app/Contents/MacOS/mylt-bin" "$HOME/.local/bin/mylt"
elif [ "$OS" = "Linux" ]; then
    if [ "$ARCH" = "aarch64" ] || [ "$ARCH" = "arm64" ]; then
        ASSET="mylt-linux-arm64.zip"
    else
        ASSET="mylt-linux.zip"
    fi
    curl -fsSL "https://github.com/$REPO/releases/latest/download/$ASSET" -o /tmp/mylt.zip
    unzip -qo /tmp/mylt.zip -d "$HOME/.local/bin/"
    [ -f "$HOME/.local/bin/My-Little-Terminal-x86_64.AppImage" ] && mv "$HOME/.local/bin/My-Little-Terminal-x86_64.AppImage" "$HOME/.local/bin/mylt"
    chmod +x "$HOME/.local/bin/mylt"
fi

rm -f /tmp/mylt.zip

if [[ ":$PATH:" != *":$HOME/.local/bin:"* ]]; then
    echo 'export PATH="$HOME/.local/bin:$PATH"' >> "$HOME/.zshrc" 2>/dev/null || true
    echo 'export PATH="$HOME/.local/bin:$PATH"' >> "$HOME/.bashrc" 2>/dev/null || true
    echo "mylt installed! Please open a new terminal window (or run 'source ~/.bashrc') to use 'mylt'."
else
    echo "mylt has been successfully installed!"
fi
