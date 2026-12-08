#!/bin/sh
# Certbot deploy hook, also run by install.sh: copy the certificate where the unprivileged gateway
# (uid and gid 101) can read it, then reload the gateway. A reload keeps open streams.
# RENEWED_LINEAGE is the certificate folder, such as /etc/letsencrypt/live/quikquak.
set -eu
install -d -m 0750 -o root -g 101 /etc/quikquak/certs
install -m 0644 "$RENEWED_LINEAGE/fullchain.pem" /etc/quikquak/certs/fullchain.pem
install -m 0640 -o root -g 101 "$RENEWED_LINEAGE/privkey.pem" /etc/quikquak/certs/privkey.pem
docker kill --signal HUP quikquak-multiuser-gateway-1 >/dev/null 2>&1 || true
