import os
import time
import shutil
import json
import subprocess
import urllib.request
import ssl
import webbrowser
import sys

try:
    import readline
except ImportError:
    pass

try:
    import certifi
except ImportError:
    certifi = None


VERSION = "0.9"
CONFIG_DIR = os.path.join(os.path.expanduser("~"), ".mylt")
os.makedirs(CONFIG_DIR, exist_ok=True)
HOSTS_FILE = os.path.join(CONFIG_DIR, "hosts.json")
SNIPPET_FILE = os.path.join(CONFIG_DIR, "aliases.json")
USERRC_FILE = os.path.join(CONFIG_DIR, "user_rc")
GREEN = "\033[92m"
MAGENTA = "\033[35m"
RED = "\033[31m"
CYAN = "\033[36m"
DIM = "\033[2m"
RESET = "\033[0m"

def clear_screen():
    os.system("cls" if os.name == "nt" else "clear")

def message(text, seconds=1):
    print(text)
    time.sleep(seconds)

def title(text):
    clear_screen()
    width = shutil.get_terminal_size().columns
    print(f"{DIM}{'=' * width}{RESET}")
    print(f"{CYAN}{text:^{width}}{RESET}")
    print(f"{DIM}{'=' * width}{RESET}")
    print()

def main_menu():
    while True:
        try:
            title(f"My Little Terminal v{VERSION} - Main Menu")
            hosts = load_hosts()
            favorites = [host for host in hosts if host.get("favorite", False)]
            host_names = {host["name"].lower(): host for host in hosts}

            if favorites:
                print("Favorites:")
                for idx, host in enumerate(favorites, start=1):
                    print(f" [{idx}] {host['name']} ({host['ip']})")
                print()
    
            print("Menu:")
            print(" [h] Hosts")
            print(" [k] Keys")
            print(" [a] Aliases & Functions")
            print(" [i] Info & Support")
            print(" [q] Quit")
            print()
            choice = input("> Enter your choice: ").strip().lower()

            if choice == 'h':
                host_menu()
            elif choice == 'k':
                key_menu()
            elif choice == 'a':
                snippet_menu()
            elif choice == 'i':
                update_menu()
            elif choice == 'q':
                message("Exiting the program.")
                sys.exit(0)
            elif choice.isdigit() and 1 <= int(choice) <= len(favorites):
                connect_host(favorites[int(choice) - 1])
            elif choice in host_names:
                connect_host(host_names[choice])
            elif "@" in choice:
                quick_connect(choice)
            else:
                message(f"{RED}Invalid choice. Please try again.{RESET}")
        except KeyboardInterrupt:
                print()
                message("Operation cancelled.")
                continue
        
def build_remote_cmd():
    snippets = load_snippets()
    user_rc = ""
    for candidate in (USERRC_FILE, f"{USERRC_FILE}.txt"):
        if os.path.exists(candidate):
            with open(candidate, "r", encoding="utf-8") as file:
                user_rc = file.read().replace("\r\n", "\n").strip()
            break

    if not snippets and not user_rc:
        return None

    alias_lines = []
    for s in snippets:
        if "()" in s["cmd"]:
            alias_lines.append(s["cmd"])
        else:
            safe_cmd = s["cmd"].replace("'", "'\\''")
            alias_lines.append(f"alias {s['name']}='{safe_cmd}'")

    if user_rc:
        alias_lines.append(user_rc)
    
    aliases_block = "\n".join(alias_lines)
    return (
        "export RC=\"/tmp/.mylt_rc_$$\"\n"
        "cat << 'EOF' > \"$RC\"\n"
        "[ -f /etc/profile ] && . /etc/profile\n"
        "[ -f ~/.profile ] && . ~/.profile\n"
        "[ -f ~/.bashrc ] && . ~/.bashrc\n"
        f"{aliases_block}\n"
        "trap 'rm -f \"$RC\"' 0\n"
        "EOF\n"
        "if command -v bash >/dev/null 2>&1 && bash --version 2>&1 | grep -qi 'GNU bash'; then "
        "exec bash --rcfile \"$RC\" -i; "
        "else ENV=\"$RC\" exec sh -i; fi"
    )


def build_ssh_args(host, extra_opts=None):
    args = [
        "ssh",
        "-p", str(host["port"]),
        "-o", "ConnectTimeout=10",
        "-o", "ConnectionAttempts=1",
    ]
    if host.get("legacy_ssh"):
        args.extend([
            "-o", "HostKeyAlgorithms=+ssh-rsa",
            "-o", "PubkeyAcceptedAlgorithms=+ssh-rsa"
        ])
    if extra_opts:
        args.extend(extra_opts)
    return args


def connect_host(host):
    if not host.get("user") or not host.get("ip"):
        message("Host information is incomplete. Please edit the host details.")
        return

    target = f"{host['user']}@{host['ip']}"
    port = str(host["port"])
    remote_cmd = build_remote_cmd()

    if remote_cmd:
        cmd = build_ssh_args(host, ["-t"]) + [target, remote_cmd]
    else:
        cmd = build_ssh_args(host) + [target]

    result = subprocess.run(cmd)

    if result.returncode == 255:
        check_cmd = build_ssh_args(host, ["-o", "BatchMode=yes", "-o", "ConnectTimeout=2"]) + [target, "exit"]
        err = subprocess.run(check_cmd, capture_output=True, text=True).stderr

        if "REMOTE HOST IDENTIFICATION HAS CHANGED" in err:
            print()
            if input("Do you want to remove the saved host key? (y/n): ").lower() == "y":
                rk_target = f"[{host['ip']}]:{port}" if port != "22" else host["ip"]
                res = subprocess.run(["ssh-keygen", "-R", rk_target])
                if res.returncode == 0:
                    hosts = load_hosts()
                    for h in hosts:
                        if h["ip"] == host["ip"] and h["port"] == host["port"] and h["user"] == host["user"]:
                            h["has_key"] = False
                    save_hosts(hosts)
                    host["has_key"] = False

                    if input("Connect now? (y/n): ").lower() == "y":
                        connect_host(host)
                        return

        elif not host.get("legacy_ssh") and (
            "no matching host key type found" in err
            or "no matching key exchange method" in err
        ):
            print()
            if input("Host requires legacy ssh-rsa support. Enable for this host and connect? (y/n): ").lower() == "y":
                host["legacy_ssh"] = True
                hosts = load_hosts()
                for h in hosts:
                    if h["ip"] == host["ip"] and h["port"] == host["port"] and h["user"] == host["user"]:
                        h["legacy_ssh"] = True
                save_hosts(hosts)
                connect_host(host)
                return

    message("Connection closed.")

def quick_connect(raw):
    try:
        parts = raw.split()
        port = parts[1] if len(parts) == 3 and parts[0] == "-p" else None
        target = parts[2] if port else raw
        user, rest = target.split("@", 1)
        ip, p = rest.split(":", 1) if ":" in rest else (rest, "22")
        if not user or not ip:
            raise ValueError
        connect_host({"name": target, "ip": ip, "user": user, "port": int(port or p)})
    except ValueError:
        message(f"{RED}Invalid choice. Please try again.{RESET}")



def host_menu():
    while True:
        title(f"My Little Terminal v{VERSION} - Hosts")
        hosts = load_hosts()
        quick_select = {}
        if not hosts:
            print("No hosts available. Please add a host first.")
        else:
            print("Hosts:")
            for idx, host in enumerate(hosts, start=1):
                fav_marker = f"{MAGENTA} *{RESET}" if host.get("favorite", False) else ""
                print(f" [{idx}]{fav_marker} {host['name']} ({host['ip']})")
                quick_select[str(idx)] = host
                quick_select[host["name"].lower()] = host

        print()
        print("Menu:")
        print(" [a] Add Host")
        print(" [e] Edit Host")
        print(" [f] Mark/Unmark Favorite")
        print(" [d] Delete Host")
        print(" [b] Back to Main Menu")
        print()
        choice = input("> Enter your choice: ").strip().lower()

        if choice == 'a':
            add_host()
        elif choice == 'e':
            edit_host()
        elif choice == 'f':
            mark_favorite()
        elif choice == 'd':
            delete_host()
        elif choice == 'b':
            return
        elif choice in quick_select:
            connect_host(quick_select[choice])
        else:
            message(f"{RED}Invalid choice. Please try again.{RESET}")

def load_hosts():
    try:
        with open(HOSTS_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return []

def save_hosts(hosts):
    with open(HOSTS_FILE, "w", encoding="utf-8") as file:
        json.dump(hosts, file, indent=4)

def add_host():
    title("Add Host or press CTRL+C for escape")
    try:
        name = input("Enter host name: ").strip()
        while True:
            ip = input("Enter host IP address: ").strip()
            if ip:
                break
            print("IP address cannot be empty!")
        while True:
            user = input("Enter username: ").strip()
            if user:
                break
            print("Username cannot be empty!")
        while True:
            port = input("Enter port (default 22): ").strip() or "22"
            if port.isdigit():
                break
            print("Invalid port. Please enter a valid port number.")
        favorite = input("Mark as favorite? (y/n): ").lower() == 'y'
    except KeyboardInterrupt:
        print()
        message("Operation cancelled.")
        return

    if not name:
        name = ip

    hosts = load_hosts()
    hosts.append({
        "name": name,
        "ip": ip,
        "user": user,
        "port": int(port),
        "favorite": favorite
    })
    save_hosts(hosts)
    message("Host saved!")

def edit_host():
    try:
        title("Edit Host or press CTRL+C for escape")
        hosts = load_hosts()
        if not hosts:
            message("No hosts available. Please add a host first.")
            return

        for idx, host in enumerate(hosts, start=1):
            print(f"[{idx}] {host['name']} ({host['ip']})")
        print("[b] Back")
        print()
        choice = input("> Enter the number of the host to edit: ").lower()
    
        if choice == 'b':
            return
        elif choice.isdigit() and 1 <= int(choice) <= len(hosts):
            selected_host = hosts[int(choice) - 1]
            name = input(f"Enter new name (current: {selected_host['name']}): ").strip() or selected_host['name']
            ip = input(f"Enter new IP (current: {selected_host['ip']}): ").strip() or selected_host['ip']
            user = input(f"Enter new username (current: {selected_host['user']}): ").strip() or selected_host['user']
            while True:
                port = input(f"Enter new port (current: {selected_host['port']}): ").strip() or str(selected_host['port'])
                if port.isdigit():
                    break
                print("Invalid port. Please enter a valid port number.")
        
            selected_host.update({
                "name": name,
                "ip": ip,
                "user": user,
                "port": int(port)
            })
            save_hosts(hosts)
            message("Host updated!")
        else:
            message(f"{RED}Invalid choice. Please try again.{RESET}")
    except KeyboardInterrupt:
            print()
            message("Operation cancelled.")
            return

def mark_favorite():
    title("Mark/Unmark Favorite")
    hosts = load_hosts()
    if not hosts:
        message("No hosts available. Please add a host first.")
        return
    else:
        for idx, host in enumerate(hosts, start=1):
            fav_marker = f"{MAGENTA} *{RESET}" if host.get("favorite", False) else ""
            print(f"[{idx}]{fav_marker} {host['name']} ({host['ip']})")

        print("[b] Back")
        print()
        choice = input("> Enter the number of the host to toggle favorite status: ").lower()

    if choice == 'b':
        return
    elif choice.isdigit() and 1 <= int(choice) <= len(hosts):
        selected_host = hosts[int(choice) - 1]
        selected_host["favorite"] = not selected_host.get("favorite", False)
        save_hosts(hosts)
        status = "marked as favorite" if selected_host["favorite"] else "unmarked as favorite"
        message(f"{selected_host['name']} has been {status}.")
    else:
        message(f"{RED}Invalid choice. Please try again.{RESET}")

def delete_host():
    title("Delete Host")
    hosts = load_hosts()
    if not hosts:
        message("No hosts available. Please add a host first.")
        return
    else:
        for idx, host in enumerate(hosts, start=1):
            print(f"[{idx}] {host['name']} ({host['ip']})")

        print("[b] Back")
        print()
        choice = input("> Enter the number of the host to delete: ").lower()

    if choice == 'b':
        return
    elif choice.isdigit() and 1 <= int(choice) <= len(hosts):
        selected_host = hosts[int(choice) - 1]
        confirm = input(f"Are you sure you want to delete {selected_host['name']}? (y/n): ").lower()
        if confirm == 'y':
            hosts.remove(selected_host)
            save_hosts(hosts)
            message("Host deleted!")
        else:
            message("Deletion canceled.")
    else:
        message(f"{RED}Invalid choice. Please try again.{RESET}")

def key_menu():
    key_path = os.path.expanduser("~/.ssh/id_rsa")

    while True:
        title(f"My Little Terminal v{VERSION} - Keys")
        key_status = f"{GREEN}Available{RESET}" if os.path.exists(f"{key_path}.pub") else "Not created yet"
        print(f"SSH Key: {key_status}")
        print()
        print("Menu:")
        print(" [c] Create SSH Key")
        print(" [s] Send Key to Host")
        print(" [b] Back to Main Menu")
        print()
        choice = input("> Enter your choice: ").lower()

        if choice == 'c':
            os.makedirs(os.path.dirname(key_path), exist_ok=True)
            result = subprocess.run(["ssh-keygen", "-t", "rsa", "-b", "4096", "-f", key_path])
            if result.returncode == 0:
                hosts = load_hosts()
                for h in hosts:
                    h["has_key"] = False
                save_hosts(hosts)
            print()
            input("Press Enter to continue...")
        elif choice == 's':
            send_key_menu()
        elif choice == 'b':
            return
        else:
            message(f"{RED}Invalid choice. Please try again.{RESET}")

def send_key_menu():
    key_path = os.path.expanduser("~/.ssh/id_rsa")

    if not os.path.exists(f"{key_path}.pub"):
        message("No SSH public key found. Please create one first.")
        return

    hosts = load_hosts()
    if not hosts:
        message("No hosts available. Please add a host first.")
        return

    while True:
        title("Send Key to Host")
        hosts = load_hosts()
        for idx, host in enumerate(hosts, start=1):
            mark = f"{GREEN}x{RESET}" if host.get("has_key") else " "
            print(f"[{idx}] [{mark}] {host['name']} ({host['ip']})")
        print("[b] Back")
        print()
        choice = input("> Enter the number of the host to send key: ").lower()

        if choice == 'b':
            return
        elif choice.isdigit() and 1 <= int(choice) <= len(hosts):
            h = hosts[int(choice) - 1]
            with open(f"{key_path}.pub", "r", encoding="utf-8") as file:
                pub_key = file.read().strip() + "\n"
            cmd = "mkdir -p ~/.ssh && chmod 700 ~/.ssh && cat >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys"
            result = subprocess.run(
                build_ssh_args(h) + [f"{h['user']}@{h['ip']}", cmd],
                input=pub_key,
                text=True
            )

            if result.returncode == 255 and not h.get("legacy_ssh"):
                if input("Connection failed. Retry with legacy ssh-rsa? (y/n):  ").lower() == "y":
                    h["legacy_ssh"] = True
                    save_hosts(hosts)
                    result = subprocess.run(
                        build_ssh_args(h) + [f"{h['user']}@{h['ip']}", cmd],
                        input=pub_key,
                        text=True
                    )           
            
            if result.returncode == 0:
                h["has_key"] = True
                save_hosts(hosts)
            print()
            input("Press Enter to continue...")
        else:
            message(f"{RED}Invalid choice. Please try again.{RESET}")

def load_snippets():
    try:
        with open(SNIPPET_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return []

def save_snippets(snippets):
    with open(SNIPPET_FILE, "w", encoding="utf-8") as file:
        json.dump(snippets, file, indent=4)

def snippet_menu():
    while True:
        title(f"My Little Terminal v{VERSION} - Aliases & Functions")
        snippets = load_snippets()
        if not snippets:
            print("No Aliases & Functions available. Please add Aliases & Functions first.")
        else:
            print("Aliases & Functions:")
            for idx, snippet in enumerate(snippets, start=1):
                print(f" [{idx}] {snippet['name']}")
        print()
        print("Menu:")
        print(" [a] Add Aliases & Functions")
        print(" [e] Edit Aliases & Functions")
        print(" [d] Delete Aliases & Functions")
        print(" [b] Back to Main Menu")
        print()
        choice = input("> Enter your choice: ").lower()

        if choice == 'a':
            add_snippet()
        elif choice == 'e':
            edit_snippet()
        elif choice == 'd':
            delete_snippet()
        elif choice == 'b':
            return
        elif choice.isdigit() and 1 <= int(choice) <= len(snippets):
            selected_snippet = snippets[int(choice) - 1]
            message(f"{selected_snippet['name']} -> {selected_snippet['cmd']}", seconds=2)
        else:
            message(f"{RED}Invalid choice. Please try again.{RESET}")

def add_snippet():
    title("Add Aliases & Functions or press CTRL+C for escape")
    try:
        while True:
            name = input("Enter Aliases & Functions name: ").strip()
            if name:
                break
            print("Aliases & Functions name cannot be empty!")
        while True:
            cmd = input("Enter command: ").strip()
            if cmd:
                break
            print("Command cannot be empty!")
    except KeyboardInterrupt:
        print()
        message("Operation cancelled.")
        return

    snippets = load_snippets()
    snippets.append({
        "name": name,
        "cmd": cmd
    })
    save_snippets(snippets)
    message("Aliases & Functions saved!")

def edit_snippet():
    title("Edit Aliases & Functions or press CTRL+C for escape")
    snippets = load_snippets()
    if not snippets:
        message("No Aliases & Functions available.")
        return

    for idx, snippet in enumerate(snippets, start=1):
        print(f"[{idx}] {snippet['name']} -> {snippet['cmd']}")

    print("[b] Back")
    print()

    try:
        while True:
            choice = input("Enter Aliases & Functions number to edit: ").strip()
            if choice == 'b':
                    return
            if choice.isdigit() and 1 <= int(choice) <= len(snippets):
                snippet = snippets[int(choice) - 1]
                break
            print(f"{RED}Invalid choice. Please try again.{RESET}")

        name = input(f"Enter Aliases & Functions name [{snippet['name']}]: ").strip() or snippet["name"]
        cmd = input(f"Enter command [{snippet['cmd']}]: ").strip() or snippet["cmd"]
    except KeyboardInterrupt:
        print()
        message("Operation cancelled.")
        return

    snippet["name"] = name
    snippet["cmd"] = cmd
    save_snippets(snippets)
    message("Aliases & Functions updated!")

def delete_snippet():
    title("Delete Aliases & Functions")
    snippets = load_snippets()
    if not snippets:
        message("No Aliases & Functions available. Please add Aliases & Functions first.")
        return
    else:
        for idx, snippet in enumerate(snippets, start=1):
            print(f"[{idx}] {snippet['name']} -> {snippet['cmd']}")

        print("[b] Back")
        print()
        choice = input("> Enter the number of the Aliases & Functions to delete: ").lower()

    if choice == 'b':
        return
    elif choice.isdigit() and 1 <= int(choice) <= len(snippets):
        selected_snippet = snippets[int(choice) - 1]
        confirm = input(f"Are you sure you want to delete {selected_snippet['name']}? (y/n): ").lower()
        if confirm == 'y':
            snippets.remove(selected_snippet)
            save_snippets(snippets)
            message("Aliases & Functions deleted!")
        else:
            message("Deletion canceled.")
    else:
        message(f"{RED}Invalid choice. Please try again.{RESET}")

def update_menu():
    while True:
        title(f"My Little Terminal v{VERSION} - Info & Support")
        snippets = load_snippets()
        has_user_rc = any(os.path.exists(p) for p in (USERRC_FILE, f"{USERRC_FILE}.txt"))

        print(f"Config:  {CONFIG_DIR}")
        print(f"Aliases: {len(snippets)} | user_rc: {'Yes' if has_user_rc else 'No'}")
        print()
        print("Menu:")
        print(" [c] Check for New Version")
        print(" [s] Open Support Forum")
        print(" [b] Back to Main Menu")
        print()
        choice = input("> Enter your choice: ").lower()

        if choice == 'c':
            check_updates()
        elif choice == 's':
            message(f"Opening {GREEN}https://www.boxpirates.to{RESET} in browser...")
            webbrowser.open("https://www.boxpirates.to")
        elif choice == 'b':
            return
        else:
            message(f"{RED}Invalid choice. Please try again.{RESET}")

    
def check_updates():
    title("Version Check")
    print(f"Installed version: v{VERSION}")
    print("Checking GitHub for latest release...")
    print()

    url = "https://api.github.com/repos/d4n13l13/mylt/releases/latest"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "mylt-updater"})
        context = ssl.create_default_context(cafile=certifi.where()) if certifi else None
        with urllib.request.urlopen(req, context=context, timeout=5) as response:
            data = json.loads(response.read().decode("utf-8"))
            latest = data.get("tag_name", "").lstrip("v")

            if not latest:
                print("Could not determine latest version.")
            elif latest == VERSION:
                print("You are already using the latest version!")
            else:
                download_url = data.get("html_url", "")
                print(f"New version available: v{latest}")
                if download_url:
                    print(f"Download: {GREEN}{download_url}{RESET}")
                    webbrowser.open(download_url)
    except Exception:
        print("Could not check for new version (offline or repository not published yet).")

    print()
    input("Press Enter to continue...")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        query = " ".join(sys.argv[1:]).strip().lower()
        hosts = load_hosts()
        favorites = [host for host in hosts if host.get("favorite", False)]
        host_names = {host["name"].lower(): host for host in hosts}

        try:
            if query.isdigit() and 1 <= int(query) <= len(favorites):
                connect_host(favorites[int(query) - 1])
            elif query in host_names:
                connect_host(host_names[query])
            elif "@" in query:
                quick_connect(query)
            else:
                print(f"{RED}Host '{query}' not found.{RESET}")
                sys.exit(1)
        except KeyboardInterrupt:
            print()
            message("Operation cancelled.")
    else:
        main_menu()
