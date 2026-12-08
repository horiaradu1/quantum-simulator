# Multi-user browser deployment

Runs a fixed pool of QuikQuak simulators, one per signed-in user, behind a single URL with a shared password. Each simulator is the [single-user Selkies image](../README.md) in its own container. Deleting `deployment/` removes it. The single-user deployment and the desktop app are unaffected. To publish it over HTTPS, follow [AWS.md](AWS.md).

## How it works

```text
browser --> gateway (nginx, 127.0.0.1:8000) --auth--> session-manager (Flask + SQLite)
               |
               +--> quikquak-1 ... quikquak-N (Selkies + QuikQuak, one network each)
```

- **Sign-in**: [session-manager](session-manager/app.py) checks the password, reserves a free simulator in one atomic SQLite update and sets an HttpOnly cookie holding a random 256-bit token. Only the token's SHA-256 is stored.
- **Routing**: for every request, including WebSockets and file transfers, the [gateway](gateway/routes.conf) asks the session manager which simulator the cookie owns and proxies only there. Without a valid cookie it redirects to the sign-in page. A refresh keeps the same simulator.
- **Release and reset**: signing out, or no keyboard or mouse input for `IDLE_TIMEOUT_MINUTES`, ends the session. The simulator's [control agent](../control_agent.py) then stops its container, Docker restarts it from the read-only image with empty in-memory storage, and the slot is free again once Selkies answers.
- **Full pool**: the sign-in page shows active and maximum sessions, such as `3/15 active sessions`, and the next user sees "All N simulators are in use" until a slot frees.
- **Restart or update**: when the session manager starts, it ends every session its database still holds and resets those simulators, so no allocation survives recreated containers.
- **Open streams**: a reset restarts the container, which closes its WebSockets within a second. The released cookie is refused, so an old browser cannot reach the simulator once it is reassigned.

Selkies' `SUBFOLDER` option is not used. Routing by cookie keeps every simulator at `/`, so URLs cannot be guessed or shared between users.

## Set up

From the repository root:

1. Set the shared password, at least 12 characters. Only its scrypt hash is written, to `deployment/multiuser/secrets/password_hash`, which git ignores:

   ```sh
   uv run --no-project --with werkzeug python deployment/multiuser/session-manager/set_password.py
   ```

2. Optional: copy [example.env](example.env) to `deployment/multiuser/.env` and adjust it.

| Setting | Default | Use |
|---|---|---|
| `SESSIONS` | 2 | Simulators in the pool, 2-15. Keep `COMPOSE_PROFILES=sessions-${SESSIONS}` |
| `IDLE_TIMEOUT_MINUTES` | 30 | Minutes without input before a session ends |
| `SESSION_CPUS`, `SESSION_MEMORY`, `SESSION_STORAGE` | 2, 2g, 512m | Limits per simulator. Storage is the in-memory `/data` |
| `GATEWAY_PORT` | 8000 | Port on 127.0.0.1 |
| `UPLOAD_LIMIT` | 100m | Largest upload |
| `ALLOWED_ORIGINS` | localhost and 127.0.0.1 on the gateway port | Browser origins allowed to sign in and connect |
| `COOKIE_SECURE` | false | Secure `__Host-` cookie, for HTTPS |
| `PUBLIC_HOSTNAME` | none | AWS only, a DNS name or IPv4 address, see [AWS.md](AWS.md) |

App limits such as the maximum qubits come from [../quikquak.toml](../quikquak.toml), shared with the single-user deployment. Each simulator picks up changes at its next reset or after `docker compose -f deployment/multiuser/docker-compose.yml restart`.

## Start and stop

```sh
docker compose -f deployment/multiuser/docker-compose.yml up --build -d
docker compose -f deployment/multiuser/docker-compose.yml logs -f session-manager
docker compose -f deployment/multiuser/docker-compose.yml down
```

Open <http://localhost:8000/> and sign out at <http://localhost:8000/_session/logout>. After changing the password, run `docker compose -f deployment/multiuser/docker-compose.yml restart session-manager`, which also ends all sessions.

The pool can hold up to 15 simulators, `quikquak-1` to `quikquak-15` in [docker-compose.yml](docker-compose.yml). To allow more, add simulator services and networks there, add the networks to the gateway and session manager, and raise `MAX_SESSIONS`. The firewall already matches every `qq-sim-*` bridge.

## Files

The Selkies sidebar shows only file transfer, clipboard and fullscreen. Uploads land in `/data`, and the file browser lists `/data` for download. In the app's file dialogs, use `/data/imports/` and `/data/exports/`. All files are lost when the session ends.

## Security

Real controls:

- Every path except the sign-in pages needs a valid session cookie, and the gateway decides the destination from it. Clients cannot choose a simulator.
- Sign-in, sign-out and WebSocket handshakes from other origins get 403. The session cookie is HttpOnly, SameSite=Lax and never forwarded to Selkies. Over HTTPS it is also Secure with the `__Host-` prefix.
- Password attempts are limited per client address to a burst of 20, then 10 per minute (429). Each wrong password also waits 1 second.
- Selkies control endpoints (`/api/sessions`, `/api/apps`, `/api/tokens`, recording, metrics, WebRTC/TURN and similar) return 404 at the gateway.
- Only the gateway is published, on 127.0.0.1. Simulators have no published ports and each sits on its own network with only the gateway and session manager, so one simulator cannot reach another's stream or reset agent. The gateway proxies only Selkies' port, never the reset agent.
- On AWS, [aws/simulator-firewall.sh](aws/simulator-firewall.sh) also blocks connections from simulators to the host, instance metadata and private networks. [check_network.py](check_network.py) tries these connections from inside a simulator.
- Simulators run as uid 1000 with a read-only root filesystem, no capabilities, `no-new-privileges`, and CPU, memory, process and storage limits. They get no host volumes, Docker socket, credentials or `.env` files. A reset restores the image exactly.
- The session manager accepts only sign-in, sign-out and the gateway's authorization check. It reaches simulators only through fixed `/status` and `/reset` calls and runs no commands. It holds no Docker socket.
- Selkies confines uploads and downloads to `/data` and rejects path traversal.

Cosmetic only: the hidden sidebar sections, the maximize-only window button and the disabled window manager menus and key binds. A user who controls the app can still use whatever the app itself offers, such as its file dialogs inside the container.

## Known limitations

- **Outbound network**: simulators can reach the internet. Locally they can also reach the host and `host.docker.internal`, because the host firewall is installed only on AWS.
- **Shared password**: everyone uses the same password, and there is no per-user audit. Anyone with it can fill every slot.
- **Own reset agent**: a user who makes the app connect to `localhost:9000` can reset only their own simulator.
- **Closing the tab does not end a session.** The slot stays reserved until sign-out or the idle timeout.
- **CPU**: each active session encodes H.264 in software. See [measuring resource use](AWS.md#measure-resource-use).
- The [single-user limitations](../README.md#known-limitations) apply too: keys are not saved, and Ollama runs outside the container.

## Troubleshooting

- **`secrets/password_hash` not found**: run step 1 of the setup.
- **All simulators in use although nobody works**: a session lasts until the idle timeout. Check `logs session-manager` for `released` and `reset and free`.
- **403 at sign-in**: the browser origin is not in `ALLOWED_ORIGINS`.
