# AWS deployment: one bundle, any number of EC2 instances

Publishes the [multi-user deployment](README.md) at `https://<public-ip>` or `https://<hostname>` from Ubuntu EC2 instances with Docker Compose. Each instance is independent and runs the same exported bundle. Only its session count differs. The gateway serves HTTPS with a Let's Encrypt certificate. Port 80 only redirects to HTTPS and answers Let's Encrypt's checks. Simulator and session-manager ports stay private.

The images are built and exported on your Windows machine, then copied to each instance as one archive. The instances need no source code, Git checkout or image build. Nothing here creates AWS resources. In the commands, replace `<public-ip>`, `<email>`, `<instance-id>` and `<key>`. Use `<hostname>` instead of `<public-ip>` if you have a DNS name.

## 1. Instances

Create each instance in the AWS console or CLI:

- **Instance**: Ubuntu Server 24.04 LTS, x86_64, `c7i.2xlarge` (8 vCPUs, 16 GiB), 30 GB gp3 disk. One size runs 5, 10 or 15 sessions; see [resource limits](#resource-limits).
- **User data**: paste [aws/user-data.sh](aws/user-data.sh) unchanged, under *Advanced details*. At first boot it installs Docker and certbot and creates the folders the installer uses. It holds no secrets, so one copy serves every instance. `/var/lib/quikquak/host-ready` appears when it is done, and `/var/log/quikquak-user-data.log` shows its progress. Instances created without it still work, because `install.sh` installs what is missing.
- **IAM role**: none. The simulators need no AWS access.
- **Security group inbound**: TCP 443 and 80 from anywhere, and TCP 22 from your own address only. Let's Encrypt checks port 80 from several places, so it must stay open to everyone.
- **Instance metadata**: IMDSv2 only, with a hop limit of 1, so containers cannot get metadata tokens. In the console, set this under *Advanced details*. To use the CLI instead:

  ```sh
  aws ec2 modify-instance-metadata-options --instance-id <instance-id> \
    --http-tokens required --http-put-response-hop-limit 1 --http-endpoint enabled
  ```

- **Address**: an Elastic IP, so the address and its certificate survive a stop and start. A DNS `A` record is optional. Without one, the certificate is issued for the IP address itself.

## 2. Export the bundle (Windows)

From the repository root in PowerShell, with Docker Desktop running:

```powershell
powershell -ExecutionPolicy Bypass -File deployment\multiuser\export-bundle.ps1
```

[export-bundle.ps1](export-bundle.ps1) builds the simulator and session-manager images from the current working tree and checks that all three images are `linux/amd64`. It saves them with the runtime files to `deployment\multiuser\dist\quikquak-bundle.tar.gz`. It then checks the archive's contents, writes a `.sha256` checksum and verifies it. `VERSION.txt` in the bundle records the commit and when each image was built. The bundle holds no password, `.env`, certificate, session data or uploads.

Copy both files to each instance:

```powershell
scp -i $HOME\.ssh\<key>.pem deployment\multiuser\dist\quikquak-bundle.tar.gz deployment\multiuser\dist\quikquak-bundle.tar.gz.sha256 ubuntu@<public-ip>:~/
```

## 3. Install (new instance)

```sh
ssh -i ~/.ssh/<key>.pem ubuntu@<public-ip>      # from PowerShell: ssh -i $HOME\.ssh\<key>.pem ubuntu@<public-ip>
sha256sum -c quikquak-bundle.tar.gz.sha256
sudo mkdir -p /opt/quikquak
sudo tar -xzf quikquak-bundle.tar.gz -C /opt/quikquak --strip-components=1
sudo bash /opt/quikquak/install.sh <public-ip> <email> <sessions>
```

`<sessions>` is optional. A new instance gets 10 without it. For the three instances, the last line is:

```sh
sudo bash /opt/quikquak/install.sh <public-ip> <email> 15
sudo bash /opt/quikquak/install.sh <public-ip> <email> 10
sudo bash /opt/quikquak/install.sh <public-ip> <email> 5
```

[install-bundle.sh](aws/install-bundle.sh), copied as `install.sh`, does the following:

1. Checks the arguments. It accepts a public IPv4 address or a DNS name, and 1 to 15 sessions, the simulators defined in [docker-compose.yml](docker-compose.yml).
2. Installs Docker if it is missing and loads the exported images.
3. Installs the [simulator firewall](aws/simulator-firewall.sh) as a systemd unit that reapplies it after every boot and Docker restart. Simulators cannot open connections to the host, instance metadata or private addresses. Internet access stays open. The rules match every simulator bridge, `qq-sim-1` to `qq-sim-15`.
4. Creates `deployment/multiuser/.env` with the session count and `PUBLIC_HOSTNAME`, and sets each simulator's memory limit to fit the host.
5. Asks for the shared password, at least 12 characters, and stores only its hash in `deployment/multiuser/secrets/password_hash`.
6. Starts the deployment from the loaded images, without building or pulling. Until the first certificate arrives, the gateway uses a temporary self-signed one.
7. Gets a Let's Encrypt certificate through the running gateway on port 80. It copies the certificate to `/etc/quikquak/certs` and reloads the gateway.
8. Adds the `quikquak` command, which runs Docker Compose with the bundle's files.

| Setting in `.env` | Use |
|---|---|
| `PUBLIC_HOSTNAME` | Public IPv4 address or DNS name. Sets the redirect target, `ALLOWED_ORIGINS=https://<address>` and `COOKIE_SECURE=true` |
| `SESSIONS` | Simulators in the pool, 1-15. Change it with `install.sh`, see [change capacity](#change-capacity) |
| `IDLE_TIMEOUT_MINUTES` | Minutes without input before a session ends and its simulator resets |
| `SESSION_CPUS`, `SESSION_MEMORY`, `SESSION_STORAGE` | Limits per simulator, see [resource limits](#resource-limits) |
| `UPLOAD_LIMIT` | Largest file upload |

After editing `.env` by hand, run `sudo quikquak up -d`. No AWS, IBM or other API keys are needed.

## 4. Update

Export a new bundle on Windows and copy it with the same `scp` command. Then, on each instance:

```sh
sha256sum -c quikquak-bundle.tar.gz.sha256
sudo tar -xzf quikquak-bundle.tar.gz -C /opt/quikquak --strip-components=1
sudo bash /opt/quikquak/install.sh <public-ip> <email>
```

Without a session count, the instance keeps its own count, so the same three lines update all three instances. An update keeps `.env`, the password, the certificate and the public address. It recreates every container from the new images, which ends all sessions, and frees every slot after resetting its simulator. `cat /opt/quikquak/VERSION.txt` shows which build is installed.

The first update from a bundle older than this one does two more things. It requests one new certificate, named `quikquak`, and deletes the old one, which stopped the gateway to renew. Bundles before this one allowed at most 10 sessions, so to raise an instance to 15, add the count:

```sh
sudo bash /opt/quikquak/install.sh <public-ip> <email> 15
```

## Change capacity

```sh
sudo bash /opt/quikquak/install.sh <public-ip> <email> <sessions>
```

This sets `SESSIONS` and gives each simulator an equal share of the host's memory. It restarts everything, which ends all sessions. Other settings, the password and the certificate stay.

## Certificates

- **IP address**: Let's Encrypt issues IP address certificates only with its `shortlived` profile, valid for about 6 days. This needs certbot 5.4 or later, which the snap provides. The installer uses the snap at `/snap/bin/certbot`. Do not use Ubuntu's apt `certbot` package, which is too old.
- **DNS name**: a normal 90-day certificate.
- **Renewal**: the certbot snap's timer runs twice a day and renews the certificate before it expires, about every 4 days for an IP certificate. It writes the challenge to `/var/lib/quikquak/acme`, which the gateway serves on port 80. Its deploy hook, [install-certificate.sh](aws/install-certificate.sh), copies the new certificate and reloads the gateway, which keeps open streams.
- **New address**: run `install.sh` with the new address. A certificate that does not match is replaced.

```sh
sudo certbot certificates             # names, addresses and expiry
sudo certbot renew --dry-run          # test renewal against the staging server
```

## 5. Verify

```sh
curl -sI http://<public-ip>/ | head -3     # 301 to https://<public-ip>/
curl -sI https://<public-ip>/ | head -3    # 302 to /_session/login
curl -s https://<public-ip>/_session/login | grep active    # e.g. 0/15 active sessions
```

Try connections from simulator 1. Expect the gateway, session manager and internet to connect. Expect host SSH, instance metadata and simulator 2 to be blocked:

```sh
OTHER=$(sudo docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' quikquak-multiuser-quikquak-2-1)
sudo docker exec -i quikquak-multiuser-quikquak-1-1 /app/.venv/bin/python - "$OTHER" < /opt/quikquak/deployment/multiuser/check_network.py
```

Then sign in from two browsers and check that each gets its own simulator.

## Resource limits

`SESSION_CPUS` and `SESSION_MEMORY` cap each simulator. When `install.sh` sets a session count, it sets `SESSION_MEMORY` to the host's memory minus 1 GiB for the system, divided by the sessions, at most 2 GiB. Otherwise the limits in `.env` stay, and the installer warns if all sessions at their limit would not fit.

| Sessions on `c7i.2xlarge` | `SESSION_MEMORY` set | All sessions at their limit |
|---|---|---|
| 5 | 2048m | 10 GiB |
| 10 | about 1450m | about 14 GiB |
| 15 | about 950m | about 14 GiB |

Exact values depend on the memory the instance reports. Measured locally:

- **Idle**: about 205 MiB per simulator, at every pool size.
- **Heavy use**: every quantum SDK loaded, with a 14-qubit state-vector run and a 7-qubit density-matrix run, peaked at 894 MiB, including file cache the kernel can reclaim. The deployment limits in [../quikquak.toml](../quikquak.toml) keep simulations from growing past this.
- **Streaming**: about 0.15 vCPU per session with light mouse activity. Simulations and screen changes use more.

So 15 sessions fit in 16 GiB without overcommitting memory. Files in `/data` count against the memory limit, so at 950m a user who fills the 512m `SESSION_STORAGE` during a heavy run can hit it. Lower `SESSION_STORAGE` to 256m if that matters.

CPU is shared rather than reserved. `SESSION_CPUS=2` lets one session use 2 of the 8 vCPUs, and busy sessions split the host evenly. Resize the instance if total CPU stays above about 70%.

To measure while users work:

```sh
sudo docker stats --format "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}"
```

`CPUPerc` is the share of one vCPU, so 100% is one full vCPU.

## Operate

```sh
sudo quikquak ps                          # status
sudo quikquak logs -f session-manager     # sign-ins, releases and resets
sudo quikquak restart                     # restart everything; ends sessions
sudo quikquak down                        # stop
sudo quikquak up -d                       # start again
```

To change the password, delete `/opt/quikquak/deployment/multiuser/secrets/password_hash` and run `sudo bash /opt/quikquak/install.sh` again. It asks for a new password, keeps the other settings and the certificate, and restarts everything.

## Limitations

- An IP address certificate lasts about 6 days, so renewal must keep working. If port 80 is closed or the gateway is down for days, the certificate expires. Running `install.sh` again renews it.
- IPv6 addresses are not supported as the public address.
- Sign-in allows 20 quick password attempts per client address, then 10 per minute. Users behind one NAT share that allowance.
- Simulators can reach the internet. Integrations that need keys or a local service, such as IBM Quantum, Amazon Braket and Ollama, stay unconfigured and report that they are unavailable.
- A simulator can open connections to the gateway and session manager on its own network. These offer only the sign-in pages.
- Each instance has no redundancy. Updating, changing capacity or restarting ends all its sessions.
