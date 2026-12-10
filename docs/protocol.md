# FileDrop Ecosystem Protocol

**Status:** describes the current implementation in the regular server, BitTorrent server, and Electron desktop client. Source inspection confirms matching discovery metadata and HTTP health-check behavior; live end-to-end discovery/connect tests on a LAN have not yet been run.

## Participants

- `filedrop`: folder-sharing HTTP server.
- `filedrop-bittorrent-server`: HTTP file index/download server that also generates torrent files and may register content with qBittorrent for seeding.
- `Filedrop-client`: Electron desktop discovery launcher shared by both servers.

The client is not a BitTorrent peer or transfer manager. It discovers the BitTorrent-enabled server and opens its HTTP interface in the system browser. Torrent downloads, peer connections, and seeding are handled by torrent software and the server/qBittorrent integration.

## Discovery: mDNS / DNS-SD

Both server implementations currently advertise:

- **Service type:** `_filedrop._tcp.local.`
- **Transport:** TCP
- **Address records:** IPv4 addresses discovered by the server
- **Port:** the configured HTTP listener port (defaults to `1080`)
- **TXT properties:**

| Property | Meaning | Current behavior |
| --- | --- | --- |
| `id` | Persistent server identity | UUID stored in local `settings.json`; survives normal restarts |
| `name` | Friendly display name | `FILEDROP_NAME` when configured, otherwise a hostname-based FileDrop name |
| `path` | Root web path | Currently `/` |

The DNS-SD instance label includes a short ID suffix to help distinguish similarly named servers. The client reads `id` and `name`; if absent, it falls back to the service FQDN/name. It chooses a valid service address, preferring IPv4, and requires a port in the TCP range 1–65535.

**Identity note:** the persistent ID is an identifier, not a credential. It is not cryptographically authenticated and can be copied or spoofed.

## Connection and health check

After the user selects a discovered entry, the client:

1. Looks up that server in its current discovery map.
2. Sends an HTTP GET to `http://<advertised-address>:<port>/healthz`.
3. Uses a 2.5-second request timeout.
4. Accepts only HTTP status `200` and a response body whose trimmed text is exactly `ok`.
5. On success, opens `http://<address>:<port>/` in the operating system's default browser.

Both current server implementations expose `GET /healthz` returning plain-text `ok` with HTTP 200, and both provide a browser UI at `/`. Therefore, **the current BitTorrent server is protocol-compatible with the current desktop client's discovery and connect flow by source inspection**.

The health endpoint checks basic HTTP availability only. It does not negotiate capabilities, identify server software, prove the service is safe, or confirm that torrent generation/qBittorrent seeding is operational.

## What the browser UI offers

### Regular server

- `GET /`: recursive file listing and browser downloads page
- `GET /download/<path>`: download a shared file
- `GET /checksum/<path>`: JSON SHA-256 checksum
- `GET /healthz`: plain-text health response

### BitTorrent server

- `GET /`: recursive file listing; listing may trigger torrent sidecar generation for eligible files
- `GET /download/<path>`: direct HTTP download
- `GET /torrent/<path>`: generated or existing `.torrent` sidecar download
- `GET /checksum/<path>`: JSON SHA-256 checksum
- `GET /healthz`: plain-text health response

The desktop client does not call the torrent route or parse torrent metadata. The browser page is the handoff surface for the BitTorrent server's additional functionality.

## Compatibility matrix

| Contract | Regular server | BitTorrent server | Current client expects | Source-level status |
| --- | --- | --- | --- | --- |
| DNS-SD type `_filedrop._tcp.local.` | Yes | Yes | `filedrop` TCP service | Match |
| TXT `id` | Persistent server ID | Persistent server ID | Reads `id`, with fallback | Match |
| TXT `name` | Friendly name | Friendly name | Reads `name`, with fallback | Match |
| Advertised TCP port | HTTP port | HTTP port | Uses service port | Match |
| IPv4 address | Advertised | Advertised | Validates and prefers IPv4 | Match |
| `GET /healthz` → HTTP 200, body `ok` | Yes | Yes | Exact response check | Match |
| `GET /` browser UI | Yes | Yes | Opens root URL in browser | Match |
| Torrent route / peer transfer | No | Server offers `/torrent/<path>` | Not used by client | Separate concern |

## Network and security boundaries

- mDNS discovery requires multicast DNS to pass on the local network. Guest Wi-Fi, VLANs, client isolation, VPNs, and firewalls can block discovery while direct HTTP remains reachable.
- Discovery is not authentication. The client currently trusts the discovered address enough to make an HTTP health request and open it after a simple response check.
- HTTP is unencrypted and neither server provides user authentication. Keep services on trusted networks; do not expose or port-forward them to the public internet.
- The BitTorrent server's optional qBittorrent Web UI is a separate local integration. Its credentials and management endpoint are not advertised to the client.
- mDNS discovery of the HTTP server does not discover BitTorrent peers or create a swarm. Torrent peer discovery/tracker configuration is independent.

## Compatibility test checklist

Source inspection currently supports the expected contract, but these runtime checks remain to be performed:

- [ ] Start regular server and confirm it appears in the Electron client with expected name, ID, address, and port.
- [ ] Connect to regular server and confirm health passes and browser opens `/`.
- [ ] Start BitTorrent server and confirm it appears in the same client.
- [ ] Connect to BitTorrent server and confirm health passes and browser opens `/`.
- [ ] Confirm the BitTorrent browser page exposes working direct-download and `/torrent/<path>` links.
- [ ] Verify discovery removal/error behavior when a server stops or the network changes.
- [ ] Test across Windows, Linux, and macOS hosts; platform CI packaging is not a substitute for network integration tests.

## Future protocol evolution

The current protocol has no explicit version or capability TXT field. If clients need to distinguish server generations or present server-specific features natively, add a documented version/capabilities field and define backward-compatible behavior before changing the client. Do not treat the current health endpoint as capability negotiation.

## Source locations

- Regular server: `discovery.py`, `app.py`, `config.py`
- BitTorrent server: `discovery.py`, `app.py`, `config.py`, `torrent_manager.py`
- Desktop client: `src/main.js`

This document is mirrored in the three repositories so each project carries the same integration contract. Keep the copies synchronized when the protocol changes.
