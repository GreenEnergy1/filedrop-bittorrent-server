#!/usr/bin/env python3
"""Install or remove FileDrop using the host OS service manager."""
import os
import plistlib
import subprocess
import sys
from pathlib import Path

from config import Config

ROOT = Path(__file__).resolve().parent
PYTHON = Path(sys.executable).resolve()
IS_TORRENT = (ROOT / "torrent_manager.py").exists()
SERVICE_FILE = "filedrop-bittorrent.service" if IS_TORRENT else "filedrop.service"
LABEL = "local.filedrop.bittorrent-server" if IS_TORRENT else "local.filedrop.server"
LOG_PREFIX = "filedrop-bittorrent" if IS_TORRENT else "filedrop"
PORT = str(Config.PORT)


def run(*args, check=True):
    return subprocess.run(args, check=check)


def systemd_unit():
    def quote(value):
        value = str(value).replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%")
        return '"' + value + '"'

    lines = [
        "[Unit]",
        "Description=FileDrop background file server",
        "After=network-online.target",
        "Wants=network-online.target",
        "",
        "[Service]",
        "Type=simple",
        "WorkingDirectory=" + quote(ROOT),
        "ExecStart=" + quote(PYTHON) + " " + quote(ROOT / "app.py"),
        "Environment=FILEDROP_PORT=" + PORT,
        "Restart=on-failure",
        "RestartSec=5",
        "",
        "[Install]",
        "WantedBy=default.target",
        "",
    ]
    return "\n".join(lines)


def install_linux():
    unit_dir = Path.home() / ".config/systemd/user"
    unit_dir.mkdir(parents=True, exist_ok=True)
    (unit_dir / SERVICE_FILE).write_text(systemd_unit(), encoding="utf-8")
    run("systemctl", "--user", "daemon-reload")
    run("systemctl", "--user", "enable", "--now", SERVICE_FILE)
    print("Installed " + SERVICE_FILE + " as a systemd user service.")
    print('For startup without login, enable lingering: sudo loginctl enable-linger "$USER".')


def uninstall_linux():
    run("systemctl", "--user", "disable", "--now", SERVICE_FILE, check=False)
    (Path.home() / ".config/systemd/user" / SERVICE_FILE).unlink(missing_ok=True)
    run("systemctl", "--user", "daemon-reload", check=False)
    print("Removed " + SERVICE_FILE + ".")


def install_macos():
    agents = Path.home() / "Library/LaunchAgents"
    agents.mkdir(parents=True, exist_ok=True)
    logs = Path.home() / "Library/Logs"
    logs.mkdir(parents=True, exist_ok=True)
    plist_path = agents / (LABEL + ".plist")
    config = {
        "Label": LABEL,
        "ProgramArguments": [str(PYTHON), str(ROOT / "app.py")],
        "WorkingDirectory": str(ROOT),
        "EnvironmentVariables": {"FILEDROP_PORT": PORT},
        "RunAtLoad": True,
        "KeepAlive": True,
        "StandardOutPath": str(logs / (LOG_PREFIX + ".log")),
        "StandardErrorPath": str(logs / (LOG_PREFIX + "-error.log")),
    }
    with plist_path.open("wb") as handle:
        plistlib.dump(config, handle)
    uid = os.getuid()
    target = "gui/" + str(uid) + "/" + LABEL
    run("launchctl", "bootout", target, check=False)
    run("launchctl", "bootstrap", "gui/" + str(uid), str(plist_path))
    run("launchctl", "enable", target, check=False)
    print("Installed LaunchAgent " + LABEL + ".")


def uninstall_macos():
    uid = os.getuid()
    target = "gui/" + str(uid) + "/" + LABEL
    run("launchctl", "bootout", target, check=False)
    (Path.home() / "Library/LaunchAgents" / (LABEL + ".plist")).unlink(missing_ok=True)
    print("Removed LaunchAgent " + LABEL + ".")


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ("install", "uninstall"):
        print("Usage: python service.py install|uninstall")
        return 2

    action = sys.argv[1]
    if sys.platform.startswith("linux"):
        (install_linux if action == "install" else uninstall_linux)()
    elif sys.platform == "darwin":
        (install_macos if action == "install" else uninstall_macos)()
    elif os.name == "nt":
        print("On Windows, use install_service.bat or uninstall_service.bat (NSSM).")
        return 2
    else:
        print("Unsupported operating system: " + sys.platform)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
