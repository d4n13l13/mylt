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
    SHELL_NAME="$(basename "$SHELL")"
    if [ "$SHELL_NAME" = "zsh" ]; then
        RC_FILE="$HOME/.zshrc"
    else
        RC_FILE="$HOME/.bashrc"
    fi

    if ! grep -qs '\.local/bin' "$RC_FILE" 2>/dev/null; then
        echo 'export PATH="$HOME/.local/bin:$PATH"' >> "$RC_FILE"
    fi
    echo "mylt installed! Please restart your terminal or run 'source $RC_FILE' to use 'mylt'."
else
    echo "mylt has been successfully installed!"
fi
