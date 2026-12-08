#!/bin/bash
# Installs or updates the exported QuikQuak bundle on Ubuntu 24.04 x86_64 and serves it over HTTPS.
# Run from the extracted folder: sudo bash install.sh <public-ip-or-hostname> [email] [sessions]
#   <public-ip-or-hostname>  public IPv4 address (6-day Let's Encrypt IP certificate) or DNS name
#   [sessions]               simulators in the pool; fresh installs default to 10, updates keep theirs
# Updates keep .env, the password and the certificate, and recreate every container from the loaded images.
# A new session count also sets the per-simulator memory limit to fit the host.
set -euo pipefail
USAGE="Usage: sudo bash install.sh <public-ip-or-hostname> [email] [sessions]"
BUNDLE=$(cd "$(dirname "$0")" && pwd)
MULTIUSER=$BUNDLE/deployment/multiuser
ENV_FILE=$MULTIUSER/.env
DEFAULT_SESSIONS=10
CERT_NAME=quikquak
LINEAGE=/etc/letsencrypt/live/$CERT_NAME
ACME_ROOT=/var/lib/quikquak/acme
CERTS=/etc/quikquak/certs
# The snap is the certbot new enough for IP certificates (5.4 or later with webroot).
CERTBOT=/snap/bin/certbot
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo." >&2; exit 1; }

env_value() {
    sed -n "s/^$1=//p" "$ENV_FILE" | tail -n 1
}

set_env() {
    if grep -q "^$1=" "$ENV_FILE"; then
        sed -i "s|^$1=.*|$1=$2|" "$ENV_FILE"
    else
        echo "$1=$2" >> "$ENV_FILE"
    fi
}

memory_mib() {
    awk -v limit="$1" 'BEGIN {
        unit = tolower(substr(limit, length(limit)))
        amount = limit + 0
        if (unit == "g") amount *= 1024
        else if (unit == "k") amount /= 1024
        else if (unit != "m") amount /= 1048576
        printf "%d", amount
    }'
}

# --- Settings: arguments first, then the values an existing .env already holds.
FRESH_INSTALL=true
[ ! -f "$ENV_FILE" ] || FRESH_INSTALL=false
PUBLIC_HOST=${1:-}
EMAIL=${2:-}
PREVIOUS_SESSIONS=
if [ "$FRESH_INSTALL" = false ]; then
    PUBLIC_HOST=${PUBLIC_HOST:-$(env_value PUBLIC_HOSTNAME)}
    PREVIOUS_SESSIONS=$(env_value SESSIONS)
fi
SESSIONS=${3:-${PREVIOUS_SESSIONS:-$DEFAULT_SESSIONS}}
[ -n "$PUBLIC_HOST" ] || { echo "$USAGE" >&2; exit 1; }

if [[ $PUBLIC_HOST =~ ^[0-9]{1,3}(\.[0-9]{1,3}){3}$ ]]; then
    HOST_IS_IP=true
    if [[ $PUBLIC_HOST =~ ^(10\.|127\.|169\.254\.|192\.168\.|172\.(1[6-9]|2[0-9]|3[01])\.) ]]; then
        echo "$PUBLIC_HOST is a private address. Use the instance's public or Elastic IP." >&2
        exit 1
    fi
elif [[ $PUBLIC_HOST =~ ^[A-Za-z0-9]([A-Za-z0-9.-]*[A-Za-z0-9])?$ ]]; then
    HOST_IS_IP=false
else
    echo "Use a public IPv4 address or a DNS name, not '$PUBLIC_HOST'." >&2
    exit 1
fi

MAX_SESSIONS=$(grep -cE '^  quikquak-[0-9]+:$' "$MULTIUSER/docker-compose.yml")
if ! [[ $SESSIONS =~ ^[0-9]+$ ]] || [ "$SESSIONS" -lt 1 ] || [ "$SESSIONS" -gt "$MAX_SESSIONS" ]; then
    echo "Sessions must be a number from 1 to $MAX_SESSIONS, not '$SESSIONS'." >&2
    exit 1
fi

# --- Docker, images and the host firewall.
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

# --- .env and password. Only the session count and public address are written into an existing .env.
[ "$FRESH_INSTALL" = false ] || install -m 0600 "$MULTIUSER/example.env" "$ENV_FILE"
set_env SESSIONS "$SESSIONS"
# shellcheck disable=SC2016 # Compose expands ${SESSIONS} when it reads .env.
set_env COMPOSE_PROFILES 'sessions-${SESSIONS}'
set_env PUBLIC_HOSTNAME "$PUBLIC_HOST"
chmod 0600 "$ENV_FILE"

# A new pool size gets an even share of the host's memory per simulator, after 1 GiB for the
# system, at most 2 GiB. Otherwise the limits in .env stay as they are.
HOST_MEMORY_MIB=$(awk '/^MemTotal:/ {printf "%d", $2 / 1024}' /proc/meminfo)
if [ "$SESSIONS" != "$PREVIOUS_SESSIONS" ]; then
    MEMORY_SHARE_MIB=$(( (HOST_MEMORY_MIB - 1024) / SESSIONS / 50 * 50 ))
    [ "$MEMORY_SHARE_MIB" -le 2048 ] || MEMORY_SHARE_MIB=2048
    set_env SESSION_MEMORY "${MEMORY_SHARE_MIB}m"
    echo "SESSION_MEMORY set to ${MEMORY_SHARE_MIB}m for $SESSIONS sessions on $HOST_MEMORY_MIB MiB."
    [ "$MEMORY_SHARE_MIB" -ge 900 ] || echo "Warning: below 900m a busy simulator may run out of memory."
fi

if [ ! -s "$MULTIUSER/secrets/password_hash" ]; then
    docker run --rm -it --user 0 --network none -v "$MULTIUSER:/multiuser" quikquak-session-manager \
        python /multiuser/session-manager/set_password.py
fi

# --- Start. Until the first real certificate arrives, a self-signed one lets the gateway start
# and answer Let's Encrypt on port 80.
install -d -m 0755 "$ACME_ROOT"
install -m 0755 "$MULTIUSER/aws/install-certificate.sh" /usr/local/sbin/quikquak-install-certificate
if [ ! -s "$CERTS/fullchain.pem" ]; then
    if [ "$HOST_IS_IP" = true ]; then SUBJECT_NAME="IP:$PUBLIC_HOST"; else SUBJECT_NAME="DNS:$PUBLIC_HOST"; fi
    install -d -m 0750 -o root -g 101 "$CERTS"
    openssl req -x509 -newkey rsa:2048 -nodes -days 7 -subj "/CN=$PUBLIC_HOST" \
        -addext "subjectAltName=$SUBJECT_NAME" -keyout "$CERTS/privkey.pem" -out "$CERTS/fullchain.pem" 2>/dev/null
    chown root:101 "$CERTS/privkey.pem"
    chmod 0640 "$CERTS/privkey.pem"
    chmod 0644 "$CERTS/fullchain.pem"
fi

# Recreating every container makes new images take effect and ends all sessions; the session
# manager then resets any slot its database still held.
quikquak up -d --no-build --pull never --force-recreate --remove-orphans
for _ in $(seq 30); do
    curl -s -o /dev/null http://127.0.0.1/ && break
    sleep 1
done

# --- Certificate. Renewals by certbot's timer use the same webroot and only reload the gateway.
if [ -x "$CERTBOT" ]; then
    snap refresh certbot || true
else
    snap install --classic certbot
fi
if [ "$HOST_IS_IP" = true ]; then
    CERTBOT_VERSION=$("$CERTBOT" --version | awk '{print $2}')
    if [ "$(printf '5.4\n%s\n' "$CERTBOT_VERSION" | sort -V | head -n 1)" != 5.4 ]; then
        echo "Certbot $CERTBOT_VERSION is too old for IP certificates; 5.4 or later is needed." >&2
        exit 1
    fi
    IDENTIFIER=(--ip-address "$PUBLIC_HOST" --preferred-profile shortlived)
    MATCH_CHECK=-checkip
else
    IDENTIFIER=(-d "$PUBLIC_HOST")
    MATCH_CHECK=-checkhost
fi
if [ -n "$EMAIL" ]; then ACCOUNT=(-m "$EMAIL" --no-eff-email); else ACCOUNT=(--register-unsafely-without-email); fi

if [ -s "$LINEAGE/cert.pem" ] \
    && ! grep -q "does match" <<< "$(openssl x509 -in "$LINEAGE/cert.pem" -noout "$MATCH_CHECK" "$PUBLIC_HOST")"; then
    echo "The certificate is for another address; requesting one for $PUBLIC_HOST."
    "$CERTBOT" delete --non-interactive --cert-name "$CERT_NAME"
fi
if ! "$CERTBOT" certonly --non-interactive --agree-tos "${ACCOUNT[@]}" --cert-name "$CERT_NAME" \
    --webroot -w "$ACME_ROOT" --keep-until-expiring \
    --deploy-hook /usr/local/sbin/quikquak-install-certificate "${IDENTIFIER[@]}"; then
    echo "No certificate for $PUBLIC_HOST. Check that it is this instance's public address and that" >&2
    echo "the security group allows TCP 80 from anywhere, then run install.sh again." >&2
    exit 1
fi
# Certbot runs the deploy hook only for a new certificate; copy the current one in any case.
RENEWED_LINEAGE=$LINEAGE /usr/local/sbin/quikquak-install-certificate

# Certificates from earlier bundles stop the gateway to renew on port 80. This one replaces them.
for renewal_config in /etc/letsencrypt/renewal/*.conf; do
    [ -e "$renewal_config" ] || continue
    lineage_name=$(basename "$renewal_config" .conf)
    if [ "$lineage_name" != "$CERT_NAME" ] && grep -q quikquak "$renewal_config"; then
        "$CERTBOT" delete --non-interactive --cert-name "$lineage_name"
    fi
done

# Images replaced by this bundle.
docker image prune -f >/dev/null

# --- Summary.
SESSION_CPUS=$(env_value SESSION_CPUS)
SESSION_MEMORY=$(env_value SESSION_MEMORY)
SESSION_CPUS=${SESSION_CPUS:-2}
SESSION_MEMORY=${SESSION_MEMORY:-2g}
MEMORY_AT_LIMITS_MIB=$((SESSIONS * $(memory_mib "$SESSION_MEMORY")))
quikquak ps
echo "Sessions: $SESSIONS of up to $MAX_SESSIONS. Each simulator is limited to $SESSION_CPUS vCPUs and $SESSION_MEMORY."
if [ "$MEMORY_AT_LIMITS_MIB" -gt $((HOST_MEMORY_MIB - 1024)) ]; then
    echo "Warning: $SESSIONS sessions at their memory limit would use $MEMORY_AT_LIMITS_MIB MiB of the host's" \
        "$HOST_MEMORY_MIB MiB. See 'Measure resource use' in AWS.md."
fi
echo "Certificate valid until $(openssl x509 -in "$CERTS/fullchain.pem" -noout -enddate | cut -d= -f2)."
echo "QuikQuak is starting at https://$PUBLIC_HOST/"
