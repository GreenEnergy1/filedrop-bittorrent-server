# FileDrop BitTorrent Server

**A local-network file server with BitTorrent torrent generation and optional qBittorrent seeding.**

FileDrop BitTorrent Server combines a browser-based file index and direct downloads with the ability to create \`.torrent\` files for shared content. When configured, it can submit torrents to qBittorrent so existing files can be verified and seeded.

This is the **BitTorrent-enabled server** in the FileDrop ecosystem. The regular HTTP server is maintained separately in [FileDrop](https://github.com/GreenEnergy1/filedrop), and the shared desktop discovery launcher lives in [FileDrop Client](https://github.com/GreenEnergy1/filedrop-client).

> **Security notice:** The HTTP server has no user authentication or TLS. Keep it on a trusted network. Protect qBittorrent's Web UI and never commit its credentials.

<div align="center">

[Quick start](#quick-start) · [Features](#features) · [Configuration](#configuration) · [BitTorrent & qBittorrent](#bittorrent--qbittorrent) · [Architecture](docs/architecture.md) · [Contributing](#contributing) · [Issues](https://github.com/GreenEnergy1/filedrop-bittorrent-server/issues)

</div>

## Features

- Recursive file listing with hidden paths excluded.
- Browser-based downloads and generated torrent-file downloads.
- Optional qBittorrent Web API integration for seeding existing content.
- On-demand SHA-256 checksums.
- mDNS/DNS-SD advertisement using the shared FileDrop discovery contract.
- Health endpoint at \`/healthz\`.
- Background service installers for Windows (NSSM), Linux (systemd), and macOS (LaunchAgent).

## Quick start

### Requirements

- Python 3.10 or newer and packages in [requirements.txt](requirements.txt)
- \`py3createtorrent\` for torrent creation
- A folder of content to share
- Optional: qBittorrent with its Web UI enabled for automatic seeding

### Start the server

The launcher creates a virtual environment, installs dependencies, and starts the application. On first run, it asks which directory to share and saves the selection in \`settings.json\`. Run \`python setup.py\` to change it later.

**Windows**

\`\`\`bat
run.bat
\`\`\`

**Linux / macOS**

\`\`\`bash
./run.sh
\`\`\`

The server listens on \`0.0.0.0:1080\` by default. Open [http://localhost:1080](http://localhost:1080) locally or connect using the host's LAN address.

## Configuration

Set variables in a \`.env\` file beside \`app.py\` or in the process environment. Existing environment variables take precedence over values in \`.env\`.

| Variable | Default | Description |
| --- | --- | --- |
| \`FILEDROP_DIR\` | Saved setup choice, otherwise \`./files\` | Directory to share |
| \`FILEDROP_HOST\` | \`0.0.0.0\` | Interface to bind |
| \`FILEDROP_PORT\` | \`1080\` | HTTP port |
| \`FILEDROP_TITLE\` | \`FileDrop\` | Page heading |
| \`FILEDROP_NAME\` | Hostname-based name | Name advertised to clients |
| \`FILEDROP_TORRENT_CREATOR\` | \`py3createtorrent\` | Torrent creation executable |
| \`FILEDROP_TRACKER_URL\` | Empty | Optional announce URL for a tracker you operate |
| \`FILEDROP_QBITTORRENT_URL\` | \`http://127.0.0.1:8080\` | qBittorrent Web UI base URL |
| \`FILEDROP_QBITTORRENT_USERNAME\` | \`admin\` | qBittorrent Web UI username |
| \`FILEDROP_QBITTORRENT_PASSWORD\` | Empty | qBittorrent Web UI password |

## BitTorrent and qBittorrent

qBittorrent is optional. Without it, FileDrop can still generate and serve torrent files, but it will not seed content itself.

To enable automatic seeding:

1. Enable qBittorrent's Web UI.
2. Configure the \`FILEDROP_QBITTORRENT_*\` variables.
3. Keep the Web UI private, preferably bound to localhost, and use strong credentials.

The server submits the generated torrent using the existing content directory as its save path, allowing qBittorrent to verify and seed the files already there.

A tracker URL must refer to a real tracker that you operate; qBittorrent's Web UI on port 8080 is not a tracker. Without a configured tracker, peer discovery depends on DHT, Peer Exchange, and Local Peer Discovery where supported and permitted by the network.

**Current implementation note:** Torrent generation happens while building the file listing, so opening the index may trigger generation for each eligible file. Lazy or asynchronous generation could improve performance in a future iteration.

## Run as a background service

- **Windows:** Run \`install_service.bat\` as Administrator. NSSM must be on your \`PATH\` or beside the script.
- **Linux:** Run \`chmod +x install_service.sh && ./install_service.sh\` to install a systemd user service.
- **macOS:** Run \`chmod +x install_service.sh && ./install_service.sh\` to install a per-user LaunchAgent.

The Linux service starts with your user session. To keep it running after logout and start it at boot, enable lingering with \`sudo loginctl enable-linger "$USER"\`.

Remove the service using \`uninstall_service.bat\` on Windows or \`./uninstall_service.sh\` on Linux/macOS. These scripts do not remove shared files or settings.

## Network and security

- This project is intended for trusted local networks, not public hosting.
- There is no HTTP authentication or TLS; anyone who can reach the server can list and download shared files.
- mDNS discovery is not authentication.
- Do not expose the HTTP port to the public internet or forward it through your router.
- Keep qBittorrent's Web UI private and never commit credentials.

## Project boundaries and documentation

- This repository owns torrent generation and optional qBittorrent seeding.
- [FileDrop](https://github.com/GreenEnergy1/filedrop) is the regular HTTP-only server.
- [FileDrop Client](https://github.com/GreenEnergy1/filedrop-client) is the separate Electron discovery launcher. It checks server health and opens the selected server in the system browser; it is not an embedded file browser or transfer client.
- [Architecture](docs/architecture.md) — implementation details
- [Ecosystem architecture](https://github.com/GreenEnergy1/filedrop/blob/main/docs/ecosystem-architecture.md) — how the three projects fit together
- [Shared protocol](docs/protocol.md) — discovery metadata, health checks, browser handoff, and compatibility notes

## Contributing

Contributions and constructive feedback are welcome—whether that's a bug fix, documentation update, test, or a proposal for a better approach.

1. Browse the [open issues](https://github.com/GreenEnergy1/filedrop-bittorrent-server/issues) and check whether the topic is already being discussed.
2. For larger changes, open an issue before investing time in implementation.
3. Keep pull requests focused and describe the problem, the solution, and how you verified the change.
4. Update docs when changing configuration, torrent behavior, or the shared discovery contract.
5. Never include private tracker details, credentials, or personal files in commits.

New to the project? A clear bug report or a small documentation improvement is a welcome way to get involved.

## License

No root-level license file is currently present. Until a license is added, do not assume the code is licensed for reuse or redistribution.