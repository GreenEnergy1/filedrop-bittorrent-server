# BitTorrent Server Architecture

This document describes the implementation in this repository. It distinguishes current behavior from ecosystem plans and does not assume that a tracker, authentication layer, or standalone desktop client exists.

## 1. Runtime overview

The server is a Flask application served by Waitress. Its main responsibilities are:

1. Resolve the configured share directory.
2. Enumerate visible files recursively.
3. Generate torrent metadata for shared files.
4. Optionally register those torrents with qBittorrent.
5. Serve the file index, direct downloads, torrent files, and checksums.
6. Advertise the service through mDNS/DNS-SD while running.

The main entry point is `app.py`. Configuration is centralized in `config.py`, and torrent-specific operations are isolated in `torrent_manager.py`.

## 2. Request routes

| Route | Behavior |
| --- | --- |
| `/` | Builds the file listing and renders the index page. |
| `/download/<path>` | Sends the selected shared file as an attachment. |
| `/torrent/<path>` | Generates a torrent if needed, then sends the sidecar `.torrent` file. |
| `/checksum/<path>` | Returns a JSON SHA-256 checksum, computed in 1 MiB chunks and cached by path, modification time, and size. |
| `/healthz` | Returns `ok` for client health checks. |

The listing excludes hidden paths and generated `.torrent` sidecars. Files are sorted newest first.

## 3. Torrent generation

`torrent_manager.generate_torrent()` invokes the configured torrent-creation executable, defaulting to `py3createtorrent`.

- A sidecar named `<filename>.torrent` is stored beside the source file.
- An existing sidecar is reused while its modification time is at least as recent as the source file's modification time.
- If a tracker URL is configured, it is passed to the creator as an announce URL.
- The default tracker setting is empty. The application does not provide or operate a tracker.

Torrent generation currently happens as part of building the file listing, not only when a user clicks a torrent link. Opening the index can trigger generation work for every eligible file.

## 4. Optional qBittorrent integration

When configured, `add_to_qbittorrent()` uses the qBittorrent Web API:

1. It authenticates against `api/v2/auth/login`.
2. It uploads the generated torrent to `api/v2/torrents/add`.
3. It supplies the source file's parent directory as the save path, allowing qBittorrent to verify and seed the existing content rather than downloading a second copy.
4. It treats an already-present torrent response as a successful registration.

The integration is optional. If qBittorrent is unavailable or authentication fails, the generated torrent can still be downloaded, but automatic seeding is unavailable. Registration state is cached in process memory; after a server restart, the server may attempt registration again.

The qBittorrent Web UI should remain private, preferably bound to localhost. Its credentials must not be committed to the repository.

## 5. Peer discovery and tracker assumptions

The server advertises the same mDNS/DNS-SD service type used by the regular FileDrop server: `_filedrop._tcp.local.`. The shared discovery module advertises a friendly name, port, and stable server ID.

mDNS only helps clients find the HTTP server on a local network. It is not BitTorrent peer discovery and does not make a torrent swarm reachable by itself.

DHT, Peer Exchange, and Local Peer Discovery may provide peer-discovery mechanisms depending on client settings and network policy. A tracker URL is optional and must refer to a tracker that the operator actually runs. A qBittorrent Web UI URL is not a tracker URL.

## 6. File safety and access control

The application rejects absolute paths, hidden paths, missing files, and resolved paths outside the configured share directory. It also excludes hidden files and generated torrent sidecars from the normal listing.

The current service has no login and no TLS. Anyone who can reach its HTTP port can browse and download the shared files. The intended deployment is a trusted local network. Discovery is not an access-control mechanism.

## 7. Configuration

Configuration is read from environment variables and a local `.env` file. The main settings are:

- `FILEDROP_DIR`: shared directory (or the saved setup choice).
- `FILEDROP_HOST` and `FILEDROP_PORT`: bind address and HTTP port.
- `FILEDROP_TITLE` and `FILEDROP_NAME`: page title and discovery name.
- `FILEDROP_TORRENT_CREATOR`: torrent-generation executable.
- `FILEDROP_TRACKER_URL`: optional announce URL.
- `FILEDROP_QBITTORRENT_URL`, `FILEDROP_QBITTORRENT_USERNAME`, and `FILEDROP_QBITTORRENT_PASSWORD`: qBittorrent Web UI connection details.

See [the root README](../README.md) for setup instructions and defaults.

## 8. Repository boundaries

The server source lives at the repository root. The Electron discovery client is a separate application and is not included in this repository.

The intended ecosystem has three independently maintained repositories:

- `filedrop`: ordinary HTTP server.
- `filedrop-bittorrent-server`: this BitTorrent-enabled server.
- `Filedrop-client`: shared discovery and connection client.

The standalone client repository is the intended home for all Electron source, Node dependencies, and packaging configuration. The user will populate that repository separately; do not treat its contents or build as verified until uploaded and inspected.

## Shared protocol specification

The shared discovery and HTTP health-check contract, current desktop-client compatibility, and runtime test gaps are detailed in [protocol.md](protocol.md).
