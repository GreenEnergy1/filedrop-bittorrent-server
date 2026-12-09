#!/usr/bin/env python3
"""Install or remove FileDrop as a native per-user background service."""
import os, plistlib, subprocess, sys
from pathlib import Path
from config import Config
ROOT = Path(__file__).resolve().parent
PYTHON = Path(sys.executable).resolve()
IS_TORRENT = (ROOT / "torrent_manager.py").exists()
SERVICE_FILE = "filedrop-bittorrent.service" if IS_TORRENT else SERVICE_FILE
LABEL = "local.filedrop.bittorrent-server" if IS_TORRENT else "local.filedrop.server"
PORT = str(Config.PORT)
def run(*args, check=True): return subprocess.run(args, check=check)
def unit_text():
    def q(value): return '"' + str(value).replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%") + '"'
    return "\n".join(["[Unit]", "Description=FileDrop local file sharing server", "After=network-online.target", "Wants=network-online.target", "", "[Service]", "Type=simple", "WorkingDirectory=" + q(ROOT), "ExecStart=" + q(PYTHON) + " " + q(ROOT / "app.py"), "Environment=FILEDROP_PORT=" + PORT, "Restart=on-failure", "RestartSec=5", "", "[Install]", "WantedBy=default.target", ""])
def install_linux():
    folder = Path.home() / ".config/systemd/user"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / SERVICE_FILE).write_text(unit_text(), encoding="utf-8")
    run("systemctl", "--user", "daemon-reload")
    run("systemctl", "--user", "enable", "--now", "SERVICE_FILE")
    print('Installed systemd user service. For startup without login: sudo loginctl enable-linger "$USER".')
def uninstall_linux():
    run("systemctl", "--user", "disable", "--now", "filedrop.service", check=False)
    (Path.home() / ".config/systemd/user/filedrop.service").unlink(missing_ok=True)
    run("systemctl", "--user", "daemon-reload", check=False)
    print("Removed FileDrop systemd user service.")
def install_macos():
    agents = Path.home() / "Library/LaunchAgents"
    agents.mkdir(parents=True, exist_ok=True)
    logs = Path.home() / "Library/Logs"
    logs.mkdir(parents=True, exist_ok=True)
    plist_path = agents / (LABEL + ".plist")
    config = {"Label": LABEL, "ProgramArguments": [str(PYTHON), str(ROOT / "app.py")], "WorkingDirectory": str(ROOT), "EnvironmentVariables": {"FILEDROP_PORT": PORT}, "RunAtLoad": True, "KeepAlive": True, "StandardOutPath": str(logs / "filedrop.log"), "StandardErrorPath": str(logs / "filedrop-error.log")}
    with plist_path.open("wb") as handle: plistlib.dump(config, handle)
    uid = os.getuid()
    run("launchctl", "bootout", "gui/" + str(uid) + "/" + LABEL, check=False)
    run("launchctl", "bootstrap", "gui/" + str(uid), str(plist_path))
    run("launchctl", "enable", "gui/" + str(uid) + "/" + LABEL, check=False)
    print("Installed FileDrop LaunchAgent at " + str(plist_path))
def uninstall_macos():
    uid = os.getuid()
    run("launchctl", "bootout", "gui/" + str(uid) + "/" + LABEL, check=False)
    (Path.home() / "Library/LaunchAgents" / (LABEL + ".plist")).unlink(missing_ok=True)
    print("Removed FileDrop LaunchAgent.")
def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ("install", "uninstall"):
        print("Usage: python service.py install|uninstall"); return 2
    action = sys.argv[1]
    if sys.platform.startswith("linux"): (install_linux if action == "install" else uninstall_linux)()
    elif sys.platform == "darwin": (install_macos if action == "install" else uninstall_macos)()
    elif os.name == "nt": print("On Windows, use install_service.bat or uninstall_service.bat (NSSM)."); return 2
    else: print("Unsupported operating system: " + sys.platform); return 2
    return 0
if __name__ == "__main__": raise SystemExit(main())
