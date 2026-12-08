# Browser deployment (Docker + Selkies)

Runs the unchanged QuikQuak desktop app in a Linux container and streams it to the browser. Deleting this folder removes the deployment. The local desktop workflow in the [main README](../README.md) is unaffected.

For several users behind one password, see [multiuser/](multiuser/README.md).

## How it works

[start.sh](start.sh) starts a virtual X display (Xvfb) and [Selkies](https://selkies.io) 2.3.0. Selkies:

- streams the display as software H.264 over one WebSocket port, 8080, with no TURN server or GPU
- resizes the display to the browser window
- acts as the window manager, and launches QuikQuak from [autostart](autostart) as the non-root user `quikquak` from `/app`

Selkies is installed in its own environment, `/opt/selkies`, so the project's `uv.lock` stays untouched. The app uses the pinned Python from `.python-version` and the locked dependencies, installed with `uv sync --locked --no-dev --no-editable`, so startup does not sync. [Dockerfile.dockerignore](Dockerfile.dockerignore) sends only `pyproject.toml`, `uv.lock`, `.python-version`, `quikquak.toml`, `src/` and the deployment files to the build. `.venv`, `data/`, `.env` files and credentials stay out.

## Kiosk restrictions

Set by the `SELKIES_*` environment variables in the [Dockerfile](Dockerfile). Values ending in `|locked` cannot be changed from the browser.

- QuikQuak runs alone and opens maximized. Its only window button is maximize/restore, so it can be resized and moved but not closed or minimized. Window manager menus and key binds such as Alt+F4 are off.
- No Selkies dashboard, and the client's keyboard chords pass to the app.
- If the app exits, Selkies starts it again in the same session (`--app-restart`).
- File transfer, audio, microphone, webcam, gamepads, printing and sharing are off.
- Dialogs open floating, without title bar buttons. Close them with their own buttons or Escape.

These are interface restrictions, not security boundaries.

## Limits

[quikquak.toml](quikquak.toml) replaces the repository's `quikquak.toml` in both browser deployments. It lowers the qubit, matrix and shot limits so one session cannot exhaust a shared host. The root file documents each key. After editing it, restart the containers with `docker compose -f deployment/docker-compose.yml restart`. No rebuild is needed.

## Prerequisites

- Docker with Compose v2 and BuildKit. On Windows, install Docker Desktop with the WSL 2 backend and Linux containers.
- About 5 GB of free disk space for the image.

## Start

From the repository root:

```sh
docker compose -f deployment/docker-compose.yml up --build
```

Open <http://localhost:8080/>. The port is bound to `127.0.0.1`, so other machines cannot reach it. Add `-d` to run in the background.

## Stop, rebuild and logs

```sh
docker compose -f deployment/docker-compose.yml down             # stop and remove the container
docker compose -f deployment/docker-compose.yml up --build -d    # rebuild after source changes
docker compose -f deployment/docker-compose.yml build --no-cache # rebuild from scratch
docker compose -f deployment/docker-compose.yml logs -f          # follow Selkies and app logs
```

## Files

| Path | Use |
|---|---|
| `/app/data/` | The app's default folders: `circuits`, `gates`, `integration`, `hardware` |
| `/data/imports/` | Reserved for files uploaded from the browser (later milestone) |
| `/data/exports/` | Reserved for files downloaded to the browser (later milestone) |

All are writable by the app. In a file dialog, type the path, such as `/data/exports/bell.qasm`. Files survive a restart but are lost when `down` removes the container. Use `docker cp` to copy them out, for example:

```sh
docker compose -f deployment/docker-compose.yml cp quikquak:/data/exports ./exports
```

## Known limitations

- **No login.** `SELKIES_ENABLE_BASIC_AUTH` is `false` in [docker-compose.yml](docker-compose.yml) while the port is bound to localhost. Before exposing it, set it to `true` and set `SELKIES_BASIC_AUTH_PASSWORD`, or use the [multi-user deployment](multiuser/README.md).
- **Display size**: the screen follows the browser window at the monitor's native resolution, up to 3840x2160. On a monitor with Windows display scaling, such as 150%, the app is sharp but smaller than on the desktop, because Qt reads the DPI only at startup.
- **CPU use**: each session encodes H.264 in software at up to 60 fps. Measure it before sizing EC2 instances, see [resource limits](multiuser/AWS.md#resource-limits). `--framerate` and `--encoder=jpeg` are the main knobs.
- **IBM Quantum and Amazon Braket keys are not saved.** The container has no OS credential store, so **Connect** works but reports that the key was not saved. Enter the key again in each session.
- **Local AI assistant**: Ollama is not in the image. Run it on the host and set the server to `http://host.docker.internal:11434` in the assistant dialog. On Linux hosts, Ollama must listen on an address the container can reach (`OLLAMA_HOST=0.0.0.0`).
- A second browser tab joins the same session.

## Troubleshooting

- **Page does not load**: check `docker compose -f deployment/docker-compose.yml ps` and the logs. Another process may be using port 8080.
- **Black screen**: the app may be restarting after a crash. Look for a Python traceback in the logs.
- **Blurry picture**: the log shows `RandR resize ... failed` when the browser is larger than the Xvfb screen in [start.sh](start.sh). Increase its `-screen` size.
- **`start.sh: not found` or `\r` errors**: the image strips Windows line endings, so rebuild with `--no-cache`. [.gitattributes](.gitattributes) keeps LF in new checkouts.
- **Build fails on `uv sync --locked`**: `uv.lock` is out of date with `pyproject.toml`. Run `uv lock` locally and rebuild.
- Startup warnings about CUDA, the session bus, the system locale and `/dev/uinput` are harmless.
