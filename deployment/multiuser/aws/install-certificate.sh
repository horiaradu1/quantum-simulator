#!/bin/sh
# Certbot deploy hook: copy a new certificate where the unprivileged gateway (uid and gid 101) can read it.
set -eu
install -d -m 0750 -o root -g 101 /etc/quikquak/certs
install -m 0644 "$RENEWED_LINEAGE/fullchain.pem" /etc/quikquak/certs/fullchain.pem
install -m 0640 -o root -g 101 "$RENEWED_LINEAGE/privkey.pem" /etc/quikquak/certs/privkey.pem
