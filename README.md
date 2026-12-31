# My Little Terminal (`mylt`)

**My Little Terminal** is a lightweight cross-platform terminal SSH manager with custom remote aliases & functions.

`mylt` is a small, fast terminal app for **Linux, macOS, and Windows** to manage and launch SSH connections without a bloated GUI — following the **KISS principle**.

<img width="852" height="616" alt="mylt-v0 6" src="https://github.com/user-attachments/assets/5ef30eb9-00a4-477b-ab28-75ee50946811" />

---

## Features

- **Host & Favorite Management:** Save your hosts, mark favorites, and connect instantly from the main menu using a single number or the host's name.
- **SSH Key Handling:** Generate 4096-bit RSA keys and deploy your public key to any host with a single selection.
- **Aliases & Functions (Built-in):** Store frequently used commands or simple shell functions directly inside the app and take them with you to every host.
- **Custom `user_rc` (Power Users):** Drop your own `user_rc` (or `user_rc.txt`) into `~/.mylt/` and use it just like a `.bashrc` — bringing your personal toolbox to every server without touching permanent files on the remote system.
- **Zero-Trace Remote Injection:** Combines your saved aliases and `user_rc` into `/tmp/.mylt_rc_$$` on connect, supporting both `bash` and BusyBox `ash`/`sh` (ideal for Dreambox/Enigma2, Raspberry Pi, and Linux servers).
- **Smart SSH Troubleshooting:** Automatically detects changed remote host keys (offering one-click `ssh-keygen -R` cleanup) and enables legacy `ssh-rsa` support per host when connecting to older devices.
- **Portable Plain-Text Config:** All settings (`hosts.json`, `aliases.json`, `user_rc`) live in `~/.mylt/` for easy backup or transfer across machines.

---

## Installation & Update

**macOS & Linux:**
```bash
curl -fsSL https://raw.githubusercontent.com/d4n13l13/mylt/main/install.sh | bash
```

**Windows (PowerShell):**
```powershell
irm https://raw.githubusercontent.com/d4n13l13/mylt/main/install.ps1 | iex
```

To update to the latest release, simply run the same command again.

*(Alternatively, download the standalone binaries manually from the [Releases](https://github.com/d4n13l13/mylt/releases) page.)*

---

## Quick Start

- Launch `mylt` in your terminal (or double-click the app) to open the main menu.
- Press `[h]` to add your first host, or `[k]` to create and deploy an SSH key.
- Connect directly from anywhere in your terminal:
  - `mylt <hostname>` — connect directly to a saved host
  - `mylt <number>` — connect directly to a favorite by its list number

---

## Custom `user_rc` Example

Create `~/.mylt/user_rc` to load your own functions on every connected host:

```bash
upd() {
  if [ -d /etc/enigma2 ]; then
    apt-get update && apt-get dist-upgrade && apt-get autoremove && apt-get autoclean
  elif [ "$(id -u)" -eq 0 ]; then
    apt-get update && apt-get full-upgrade -y && apt-get autoremove --purge -y && apt-get autoclean
  else
    sudo apt-get update && sudo apt-get full-upgrade -y && sudo apt-get autoremove --purge -y && sudo apt-get autoclean
  fi
}
```

---

## Uninstall

Not for you? You can completely remove `mylt` and its configuration (`~/.mylt/`) from your system at any time.

**macOS & Linux:**
```bash
curl -fsSL https://raw.githubusercontent.com/d4n13l13/mylt/main/uninstall.sh | bash
```
**Windows (PowerShell):**
```powershell
irm https://raw.githubusercontent.com/d4n13l13/mylt/main/uninstall.ps1 | iex
```

---

## Support & Feedback

Questions, ideas, or feedback? Join the discussion in the [BoxPirates Support Forum](https://www.boxpirates.to/index.php?thread/215005-my-little-terminal-mylt-%E2%80%93-schlanker-ssh-manager-f%C3%BCr-das-terminal-linux-macos-win/).
