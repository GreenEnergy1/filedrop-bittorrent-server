# FileDrop BitTorrent Server

The BitTorrent-enabled member of the FileDrop ecosystem. It provides a browser-based file index and direct downloads, generates BitTorrent `.torrent` files, and can optionally register shared files with qBittorrent for seeding.

## Features

- Recursive file listing, newest first, with hidden paths excluded.
- Direct downloads and generated BitTorrent torrent-file downloads.
- Optional qBittorrent Web API integration to seed existing shared files.
- On-demand SHA-256 checksums.
- mDNS/DNS-SD advertisement using `_filedrop._tcp.local.`.
- Health endpoint at `/healthz`.
- Native background service installation for Windows (NSSM), Linux (systemd), and macOS (LaunchAgent).
- Advertises the server over mDNS/DNS-SD for discovery by the separately maintained FileDrop desktop client.

## Run the server

**Windows**
```bat
run.bat
```

**Linux / macOS**
```bash
./run.sh
```

The launcher creates a virtual environment, installs dependencies, and starts the server. On first run, it asks which directory to share; the choice is saved in `settings.json`. Run `python setup.py` to change it later.

## Requirements

- Python 3.10+ and the packages in [requirements.txt](requirements.txt).
- `py3createtorrent` for torrent generation.
- Optional: qBittorrent with its Web UI enabled for automatic seeding.
- Optional: a tracker you operate, configured through `FILEDROP_TRACKER_URL`.

## Configuration

Set values in a `.env` file beside `app.py` or as environment variables. Existing process/system environment variables take precedence over `.env`.

| Variable | Default | Purpose |
| --- | --- | --- |
| `FILEDROP_DIR` | Saved setup choice, otherwise `./files` | Folder to share |
| `FILEDROP_HOST` | `0.0.0.0` | Interface to listen on |
| `FILEDROP_PORT` | `1080` | HTTP port |
| `FILEDROP_TITLE` | `FileDrop` | Heading shown on the page |
| `FILEDROP_NAME` | Hostname-based name | Friendly name advertised to discovery clients |
| `FILEDROP_TORRENT_CREATOR` | `py3createtorrent` | Torrent creation executable |
| `FILEDROP_TRACKER_URL` | Empty | Optional announce URL for a tracker you operate |
| `FILEDROP_QBITTORRENT_URL` | `http://127.0.0.1:8080` | qBittorrent Web UI base URL |
| `FILEDROP_QBITTORRENT_USERNAME` | `admin` | qBittorrent Web UI username |
| `FILEDROP_QBITTORRENT_PASSWORD` | Empty | qBittorrent Web UI password |

## BitTorrent and qBittorrent

qBittorrent is optional. Without it, the server can still generate and serve `.torrent` files, but it does not seed the content itself.

To enable automatic seeding, enable qBittorrent's Web UI and configure the `FILEDROP_QBITTORRENT_*` variables. Keep the Web UI private, preferably bound to localhost, and use strong credentials. The server submits the generated torrent with the existing file's directory as its save path so qBittorrent can verify and seed the existing content.

A tracker URL must point to a real tracker that you operate. The qBittorrent Web UI on port 8080 is not a tracker. With no tracker configured, peer discovery depends on DHT, Peer Exchange, and Local Peer Discovery where supported and permitted by the network.

The server currently generates torrents while building the file listing. Opening the index can therefore trigger work for every eligible file; lazy or asynchronous generation may be a future optimization.

## Desktop client

The shared Electron discovery client is maintained separately in [GreenEnergy1/Filedrop-client](https://github.com/GreenEnergy1/Filedrop-client). It discovers FileDrop servers over mDNS/DNS-SD, checks their health, and opens the chosen server in the system browser. It is a discovery launcher, not an embedded file browser or transfer client. Client dependencies and packaging instructions belong in that repository.

## Run as a background service

The server can run under each platform's native service manager:

- **Windows:** Run `install_service.bat` as Administrator. NSSM must be on `PATH` or beside the script.
- **Linux:** Run `chmod +x install_service.sh && ./install_service.sh`. This installs a systemd user service.
- **macOS:** Run `chmod +x install_service.sh && ./install_service.sh`. This installs a per-user LaunchAgent that starts when you log in.

The Linux service starts with your user session. To keep it running after logout and start it at boot, enable lingering with `sudo loginctl enable-linger "$USER"`. The Linux and macOS installer creates a virtual environment, installs dependencies, and performs first-run folder setup before registering the service.

Remove the service with `uninstall_service.bat` on Windows or `./uninstall_service.sh` on Linux/macOS. These scripts do not delete your shared files or settings.

## Security

This is intended for trusted local networks, not public hosting.

- There is no user authentication or TLS.
- Anyone who can reach the HTTP server can list and download shared files.
- mDNS discovery is not authentication.
- Do not expose the HTTP port to the public internet or forward it through your router.
- Keep the qBittorrent Web UI private and never commit its credentials.

## Repository layout

```text
.
├── app.py
├── config.py
├── discovery.py
├── torrent_manager.py
├── requirements.txt
├── templates/
├── static/
├── files/
├── run.bat
├── run.sh
├── install_service.bat
└── uninstall_service.bat
```

See [docs/architecture.md](docs/architecture.md) for implementation details and [the ecosystem architecture](https://github.com/GreenEnergy1/filedrop/blob/main/docs/ecosystem-architecture.md) for the relationship between the regular HTTP server, this BitTorrent server, and the shared client.

## Project boundaries

- This repository owns torrent generation and optional qBittorrent seeding.
- The regular HTTP FileDrop server remains a separate project.
- The shared Electron discovery client belongs in the standalone [Filedrop-client repository](https://github.com/GreenEnergy1/Filedrop-client), not in this server repository. Its source and build workflow are maintained there.

## Shared protocol

See [docs/protocol.md](docs/protocol.md) for the shared discovery contract, desktop-client compatibility, HTTP handoff, and outstanding LAN integration tests.
