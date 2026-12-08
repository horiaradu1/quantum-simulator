#!/bin/bash
# Installs the exported QuikQuak bundle on Ubuntu 24.04 x86_64 and starts 10 sessions over HTTPS.
# Run from the extracted folder: sudo bash install.sh <hostname> <email>
# Running it again after extracting a newer bundle here keeps .env, the password and the certificate.
set -euo pipefail
PUBLIC_HOST=${1:?Usage: sudo bash install.sh <hostname> <email>}
EMAIL=${2:?Usage: sudo bash install.sh <hostname> <email>}
BUNDLE=$(cd "$(dirname "$0")" && pwd)
MULTIUSER=$BUNDLE/deployment/multiuser
GATEWAY=quikquak-multiuser-gateway-1
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo." >&2; exit 1; }

command -v docker >/dev/null || curl -fsSL https://get.docker.com | sh

echo "Loading images..."
docker load -i "$BUNDLE/images/quikquak-images.tar"

# "sudo quikquak <compose command>" runs Compose with the bundle's files, e.g. ps, logs -f, restart, down.
cat > /usr/local/bin/quikquak <<WRAPPER
#!/bin/sh
exec docker compose -f "$MULTIUSER/docker-compose.yml" -f "$MULTIUSER/docker-compose.aws.yml" -f "$MULTIUSER/docker-compose.bundle.yml" "\$@"
WRAPPER
chmod 0755 /usr/local/bin/quikquak

install -m 0755 "$MULTIUSER/aws/simulator-firewall.sh" /usr/local/sbin/quikquak-simulator-firewall
install -m 0644 "$MULTIUSER/aws/quikquak-firewall.service" /etc/systemd/system/quikquak-firewall.service
systemctl daemon-reload
systemctl enable quikquak-firewall
systemctl restart quikquak-firewall

if [ ! -f "$MULTIUSER/.env" ]; then
    sed -e 's/^SESSIONS=.*/SESSIONS=10/' -e 's/^# PUBLIC_HOSTNAME=.*/PUBLIC_HOSTNAME=/' "$MULTIUSER/example.env" > "$MULTIUSER/.env"
fi
sed -i "s/^PUBLIC_HOSTNAME=.*/PUBLIC_HOSTNAME=$PUBLIC_HOST/" "$MULTIUSER/.env"
chmod 0600 "$MULTIUSER/.env"

NEW_PASSWORD=false
if [ ! -s "$MULTIUSER/secrets/password_hash" ]; then
    NEW_PASSWORD=true
    docker run --rm -it --user 0 --network none -v "$MULTIUSER:/multiuser" quikquak-session-manager \
        python /multiuser/session-manager/set_password.py
fi

install -m 0755 "$MULTIUSER/aws/install-certificate.sh" /usr/local/sbin/quikquak-install-certificate
if [ ! -f /etc/quikquak/certs/fullchain.pem ]; then
    command -v certbot >/dev/null || snap install --classic certbot
    certbot certonly --standalone --non-interactive -d "$PUBLIC_HOST" -m "$EMAIL" --agree-tos --no-eff-email \
        --deploy-hook /usr/local/sbin/quikquak-install-certificate \
        --pre-hook "docker stop $GATEWAY || true" \
        --post-hook "docker start $GATEWAY || true"
fi

quikquak up -d --no-build --pull never --remove-orphans
# Compose does not notice a changed secret file, so a new password needs a restart.
[ "$NEW_PASSWORD" = false ] || quikquak restart session-manager
quikquak ps
echo "QuikQuak is starting at https://$PUBLIC_HOST/"
