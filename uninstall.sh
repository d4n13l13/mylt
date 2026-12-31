#!/bin/bash
set -e

if pgrep -x "mylt" >/dev/null 2>&1 || pgrep -x "mylt-bin" >/dev/null 2>&1; then
    echo "Please close mylt first."
    exit 1
fi

OS="$(uname -s)"

rm -f "$HOME/.local/bin/mylt"

if [ "$OS" = "Darwin" ]; then
    rm -rf "/Applications/My Little Terminal.app"
fi

rm -rf "$HOME/.mylt"

echo "mylt has been successfully uninstalled!"
