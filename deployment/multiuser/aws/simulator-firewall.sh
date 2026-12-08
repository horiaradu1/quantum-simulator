#!/bin/sh
# Host firewall for the multi-user deployment. Run as root after Docker starts; running it again is safe.
# Simulators keep internet access but cannot open connections to this host, instance metadata
# (169.254.169.254) or private networks. docker-compose.yml names their bridges qq-sim-1, qq-sim-2 and so on.
set -eu
SIMULATOR_BRIDGES=qq-sim+

# Connections from simulators to services on this host, such as SSH.
iptables -N QQ-SIM-HOST 2>/dev/null || iptables -F QQ-SIM-HOST
iptables -A QQ-SIM-HOST -m conntrack --ctstate ESTABLISHED,RELATED -j RETURN
iptables -A QQ-SIM-HOST -j DROP
iptables -C INPUT -i "$SIMULATOR_BRIDGES" -j QQ-SIM-HOST 2>/dev/null \
    || iptables -I INPUT -i "$SIMULATOR_BRIDGES" -j QQ-SIM-HOST

# Connections from simulators through this host. Replies to the gateway and session manager,
# which share each simulator's bridge, stay allowed.
iptables -N QQ-SIM-FORWARD 2>/dev/null || iptables -F QQ-SIM-FORWARD
iptables -A QQ-SIM-FORWARD -m conntrack --ctstate ESTABLISHED,RELATED -j RETURN
iptables -A QQ-SIM-FORWARD -o "$SIMULATOR_BRIDGES" -j RETURN
for private_range in 169.254.0.0/16 10.0.0.0/8 172.16.0.0/12 192.168.0.0/16 100.64.0.0/10; do
    iptables -A QQ-SIM-FORWARD -d "$private_range" -j DROP
done
iptables -C DOCKER-USER -i "$SIMULATOR_BRIDGES" -j QQ-SIM-FORWARD 2>/dev/null \
    || iptables -I DOCKER-USER -i "$SIMULATOR_BRIDGES" -j QQ-SIM-FORWARD

echo "Simulator firewall rules installed."
