# QuikQuak desktop app streamed to the browser by Selkies (WebSocket transport, software H.264).
# Build from the repository root: docker compose -f deployment/docker-compose.yml build

FROM ghcr.io/astral-sh/uv:0.13.9 AS uv

# Trixie: PySide6 6.12 wheels need glibc 2.34 (x86_64) or 2.39 (arm64).
FROM debian:trixie-slim

# Qt xcb platform libraries, fonts, the virtual X display, and libXss for the control agent's idle time.
RUN apt-get update \
    && apt-get install --yes --no-install-recommends \
        ca-certificates \
        fonts-dejavu-core \
        libdbus-1-3 \
        libegl1 \
        libfontconfig1 \
        libgl1 \
        libglib2.0-0t64 \
        libx11-xcb1 \
        libxcb-cursor0 \
        libxcb-icccm4 \
        libxcb-image0 \
        libxcb-keysyms1 \
        libxcb-randr0 \
        libxcb-render-util0 \
        libxcb-shape0 \
        libxcb-xfixes0 \
        libxcb-xinerama0 \
        libxcb-xkb1 \
        libxkbcommon-x11-0 \
        libxss1 \
        xvfb \
    && rm -rf /var/lib/apt/lists/*

COPY --from=uv /uv /usr/local/bin/uv

# Install the pinned Python outside /root so the non-root user can run it.
ENV UV_PYTHON_INSTALL_DIR=/opt/uv/python \
    UV_PYTHON_PREFERENCE=only-managed \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /app

# Dependencies first so source edits reuse this layer.
COPY pyproject.toml uv.lock .python-version ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-install-project --no-editable

# Selkies lives in its own environment so the project's lock file stays untouched.
# The wheel carries the server, its window manager, the encoders and the web client.
RUN --mount=type=cache,target=/root/.cache/uv \
    uv venv /opt/selkies \
    && uv pip install --python /opt/selkies/bin/python selkies==2.3.0

# Non-editable install: the venv holds the package, so no sync is needed at startup.
COPY src ./src
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-editable

COPY quikquak.toml ./
COPY deployment/start.sh /usr/local/bin/start.sh
# The Selkies window manager starts the application from the Openbox-format autostart file.
COPY deployment/autostart /etc/xdg/openbox/autostart
# Started only by the multi-user deployment, which sets QUIKQUAK_CONTROL_PORT.
COPY deployment/control_agent.py /usr/local/lib/quikquak/control_agent.py

# Strip CR in case the files were checked out on Windows with CRLF endings.
RUN sed -i 's/\r$//' /usr/local/bin/start.sh /etc/xdg/openbox/autostart /usr/local/lib/quikquak/control_agent.py \
    && chmod 755 /usr/local/bin/start.sh /etc/xdg/openbox/autostart \
    && useradd --create-home --uid 1000 quikquak \
    && mkdir -p /tmp/.X11-unix && chmod 1777 /tmp/.X11-unix \
    && install -d -o quikquak -g quikquak /app/data /data/imports /data/exports

USER quikquak

# The app reads quikquak.toml and saves under data/ relative to /app.
ENV DISPLAY=:20 \
    XDG_RUNTIME_DIR=/tmp/runtime-quikquak

# Selkies kiosk defaults, overridable per deployment. Values ending in |locked cannot be
# changed from the browser. The app runs alone, opened maximized but resizable, with only a
# maximize button and no window menus, key binds, dashboard or optional features.
ENV SELKIES_PUBLIC=true \
    SELKIES_PORT=8080 \
    SELKIES_WAYLAND=false \
    SELKIES_ENABLE_HTTPS=false \
    SELKIES_UI_TITLE=QuikQuak \
    SELKIES_WM=true \
    SELKIES_DESKTOP="false|locked" \
    SELKIES_SESSION_SWITCH=false \
    SELKIES_WM_MAXIMIZE=true \
    SELKIES_WM_BUTTONS=maximize \
    SELKIES_WM_MENUS=false \
    SELKIES_WM_KEYBINDS=false \
    SELKIES_APP_RESTART=true \
    SELKIES_UI_SHOW_SIDEBAR=false \
    SELKIES_KEYBOARD_SHORTCUTS="false|locked" \
    SELKIES_FILE_TRANSFERS=none \
    SELKIES_AUDIO_ENABLED=false \
    SELKIES_GAMEPAD_ENABLED=false \
    SELKIES_WEBCAM_ENABLED=false \
    SELKIES_PRINTING_ENABLED=false \
    SELKIES_ENABLE_SHARING=false \
    SELKIES_ENABLE_METRICS_HTTP=false

EXPOSE 8080

CMD ["/usr/local/bin/start.sh"]
