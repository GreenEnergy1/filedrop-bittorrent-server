# FileDrop BitTorrent Server

The BitTorrent-enabled member of the FileDrop ecosystem. It provides a browser-based file index and direct downloads, while also generating BitTorrent `.torrent` files and optionally registering shared files with qBittorrent for seeding.

This repository currently keeps the application source under `filedrop-main/`. The documentation below reflects that layout; the source has not yet been moved to the repository root.

## What it does

- Shares files from a configured directory over HTTP.
- Generates a sidecar `.torrent` file for each shared file when the file index is built.
- Offers both direct-download and torrent-download links.
- Optionally asks a local qBittorrent instance to add the torrent and seed the existing file.
- Computes SHA-256 checksums on demand.
- Advertises the server on the local network using mDNS/DNS-SD.
- Provides a health endpoint at `/healthz`.
- Includes Windows service scripts using NSSM.

## How the pieces fit together

```text
Browser
  ├── /                  file index
  ├── /download/<path>   direct download
  ├── /torrent/<path>    .torrent download
  ├── /checksum/<path>   SHA-256 JSON response
  └── /healthz           health check

Flask + Waitress
  ├── torrent_manager.py
  │     ├── py3createtorrent
  │     └── optional qBittorrent Web API
  └── discovery.py       mDNS/DNS-SD advertisement
```

The qBittorrent integration is optional. Without it, the server can still generate and serve torrent files, but it does not seed the content itself. Torrent peers still need a viable discovery path: a configured tracker, or supported DHT/Peer Exchange/Local Peer Discovery behavior.

## Run it

From the application directory:

**Windows**
```bat
cd filedrop-main
run.bat
```

**Linux / macOS**
```bash
cd filedrop-main
./run.sh
```

The launcher installs the Python dependencies and starts the server. On first run, the setup flow asks which directory to share. See [the application README](filedrop-main/README.md) for the complete setup and configuration guide.

## Requirements

- Python (the application uses Flask and Waitress).
- Dependencies listed in [requirements.txt](filedrop-main/requirements.txt).
- `py3createtorrent` for generating torrent files.
- Optional: qBittorrent with its Web UI enabled for automatic seeding.
- Optional: a tracker that you operate, configured through `FILEDROP_TRACKER_URL`.

## Configuration

Configuration is documented in [filedrop-main/README.md](filedrop-main/README.md). Important settings include:

| Variable | Purpose |
| --- | --- |
| `FILEDROP_DIR` | Directory to share |
| `FILEDROP_HOST` | Bind interface; defaults to `0.0.0.0` |
| `FILEDROP_PORT` | HTTP port; defaults to `1080` |
| `FILEDROP_TORRENT_CREATOR` | Torrent-generation executable |
| `FILEDROP_TRACKER_URL` | Optional tracker announce URL |
| `FILEDROP_QBITTORRENT_URL` | qBittorrent Web UI base URL |
| `FILEDROP_QBITTORRENT_USERNAME` | qBittorrent Web UI username |
| `FILEDROP_QBITTORRENT_PASSWORD` | qBittorrent Web UI password |

## Security model

This is a trusted-network file-sharing service, not a public hosting platform.

- There is no user authentication or transport encryption in the current server.
- Anyone who can reach the HTTP server can list and download the shared files.
- Keep the qBittorrent Web UI private and preferably bound to localhost.
- Do not expose the server port to the public internet or forward it through your router.
- mDNS discovery makes a server easier to find; it does not authenticate clients.

## Repository layout

```text
.
├── README.md
└── filedrop-main/
    ├── app.py
    ├── config.py
    ├── discovery.py
    ├── torrent_manager.py
    ├── requirements.txt
    ├── templates/
    ├── static/
    ├── client/          # currently duplicated; planned extraction
    ├── run.bat
    ├── run.sh
    └── ...
```

See [docs/architecture.md](docs/architecture.md) for implementation details and [the ecosystem architecture](https://github.com/GreenEnergy1/filedrop/blob/main/docs/ecosystem-architecture.md) for how this server is intended to relate to the HTTP server and shared client.

## Current boundaries

- This repository owns torrent generation and optional qBittorrent seeding.
- The regular HTTP FileDrop server remains a separate project.
- The Electron discovery client is intended to become the standalone `Filedrop-client` repository. It has not yet been extracted from this repository.
- The client currently discovers servers and opens the selected server in the system browser; it is not an embedded torrent or file-transfer client.
