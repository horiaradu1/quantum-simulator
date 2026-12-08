#!/bin/bash
# EC2 User data for a QuikQuak instance (Ubuntu 24.04 x86_64). Paste it unchanged for every instance.
# It prepares the host at first boot: Docker, certbot and the folders install.sh uses. It holds no
# secrets and installs no application; copy the bundle and run install.sh over SSH afterwards (AWS.md).
# Progress: /var/log/quikquak-user-data.log. Done when /var/lib/quikquak/host-ready exists.
set -euxo pipefail
exec > >(tee -a /var/log/quikquak-user-data.log) 2>&1
export DEBIAN_FRONTEND=noninteractive

apt-get update
apt-get install --yes ca-certificates curl openssl

command -v docker >/dev/null || curl -fsSL https://get.docker.com | sh
systemctl enable --now docker

# The snap's certbot is new enough for IP address certificates; its timer renews them.
snap wait system seed.loaded
snap install --classic certbot

install -d -m 0755 /opt/quikquak /var/lib/quikquak /var/lib/quikquak/acme
touch /var/lib/quikquak/host-ready
