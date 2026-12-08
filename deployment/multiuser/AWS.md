# AWS deployment: one EC2 instance

Publishes the [multi-user deployment](README.md) at `https://<hostname>` from a single Ubuntu EC2 instance with Docker Compose. The gateway serves HTTPS with a Let's Encrypt certificate. Port 80 only redirects to HTTPS and lets certbot renew the certificate. Simulator and session-manager ports stay private.

The images are built and exported on your Windows machine, then copied to the instance as one archive. The instance needs no source code, Git checkout or image build. Nothing here creates AWS resources. Replace `<hostname>`, `<email>`, `<instance-id>`, `<key>` and `<public-ip>` in the commands.

## 1. Instance, network and DNS

Create these in the AWS console or CLI:

- **Instance**: Ubuntu Server 24.04 LTS, x86_64, 30 GB gp3 disk. Start with 8 vCPUs and 16 GiB for 10 sessions, such as `c7i.2xlarge`, and resize after [measuring](#measure-resource-use).
- **IAM role**: none. The simulators need no AWS access.
- **Security group inbound**: TCP 443 and 80 from anywhere, TCP 22 from your own address only. No other ports.
- **Instance metadata**: IMDSv2 only, with a hop limit of 1, so containers cannot get metadata tokens:

  ```sh
  aws ec2 modify-instance-metadata-options --instance-id <instance-id> \
    --http-tokens required --http-put-response-hop-limit 1 --http-endpoint enabled
  ```

- **Address**: an Elastic IP on the instance, and a DNS `A` record from `<hostname>` to it.

## 2. Export the bundle (Windows)

From the repository root in PowerShell, with Docker Desktop running:

```powershell
powershell -ExecutionPolicy Bypass -File deployment\multiuser\export-bundle.ps1
```

[export-bundle.ps1](export-bundle.ps1) builds the simulator and session-manager images and checks that all three images are `linux/amd64`. It saves them with the runtime files to `deployment\multiuser\dist\quikquak-bundle.tar.gz`, alongside a `.sha256` checksum. The bundle holds no password, `.env`, certificate, session data or uploads.

Copy both files to the instance:

```powershell
scp -i $HOME\.ssh\<key>.pem deployment\multiuser\dist\quikquak-bundle.tar.gz deployment\multiuser\dist\quikquak-bundle.tar.gz.sha256 ubuntu@<public-ip>:~/
```

## 3. Install and start (Ubuntu)

```sh
ssh -i ~/.ssh/<key>.pem ubuntu@<public-ip>      # from PowerShell: ssh -i $HOME\.ssh\<key>.pem ubuntu@<public-ip>
sha256sum -c quikquak-bundle.tar.gz.sha256
sudo mkdir -p /opt/quikquak
sudo tar -xzf quikquak-bundle.tar.gz -C /opt/quikquak --strip-components=1
sudo bash /opt/quikquak/install.sh <hostname> <email>
```

[install-bundle.sh](aws/install-bundle.sh), copied as `install.sh`, does the following:

1. Installs Docker if it is missing and loads the exported images.
2. Installs the [simulator firewall](aws/simulator-firewall.sh) as a systemd unit that reapplies it after every boot and Docker restart. Simulators cannot open connections to the host, instance metadata or private addresses. Internet access stays open.
3. Creates `deployment/multiuser/.env` with 10 sessions and `PUBLIC_HOSTNAME=<hostname>`.
4. Asks for the shared password, at least 12 characters, and stores only its hash in `deployment/multiuser/secrets/password_hash`.
5. Gets a Let's Encrypt certificate on port 80. Certbot's timer renews it. During renewal, its hooks stop the gateway for a few seconds and copy the certificate to `/etc/quikquak/certs`.
6. Starts the deployment from the loaded images, without building or pulling, and adds the `quikquak` command, which runs Docker Compose with the bundle's files.

| Setting in `.env` | Use |
|---|---|
| `PUBLIC_HOSTNAME` | Sets the redirect target, `ALLOWED_ORIGINS=https://<hostname>` and `COOKIE_SECURE=true` |
| `SESSIONS` | Simulators in the pool, up to 10 |
| `IDLE_TIMEOUT_MINUTES` | Minutes without input before a session ends and its simulator resets |
| `SESSION_CPUS`, `SESSION_MEMORY`, `SESSION_STORAGE` | Limits per simulator |
| `UPLOAD_LIMIT` | Largest file upload |

After editing `.env`, run `sudo quikquak up -d`. No AWS, IBM or other API keys are needed.

## 4. Verify

```sh
curl -sI http://<hostname>/ | head -3     # 301 to https://<hostname>/
curl -sI https://<hostname>/ | head -3    # 302 to /_session/login
```

Try connections from simulator 1. Expect the gateway, session manager and internet to connect. Expect host SSH, instance metadata and simulator 2 to be blocked:

```sh
OTHER=$(sudo docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' quikquak-multiuser-quikquak-2-1)
sudo docker exec -i quikquak-multiuser-quikquak-1-1 /app/.venv/bin/python - "$OTHER" < /opt/quikquak/deployment/multiuser/check_network.py
```

Then sign in from two browsers and check that each gets its own simulator. `sudo certbot renew --dry-run` checks certificate renewal.

## Measure resource use

While users work, run:

```sh
sudo docker stats --format "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}"
```

`CPUPerc` is the share of one vCPU, so 100% is one full vCPU. Locally, 10 streaming sessions with light mouse activity used about 15% each, 1.3 vCPUs in total, and about 215 MiB each. Simulations and screen changes use more. Each simulator is capped at `SESSION_CPUS` and `SESSION_MEMORY`. Resize the instance if total CPU stays above about 70% of its vCPUs.

## Operate

```sh
sudo quikquak ps                          # status
sudo quikquak logs -f session-manager     # sign-ins, releases and resets
sudo quikquak restart                     # restart everything; ends sessions
sudo quikquak down                        # stop
sudo quikquak up -d                       # start again
```

To change the password, delete `/opt/quikquak/deployment/multiuser/secrets/password_hash` and run `install.sh` again. It asks for a new password, keeps `.env` and the certificate, and restarts the session manager.

To update, export a new bundle on Windows and copy it over with the same `scp` command. Then run:

```sh
sha256sum -c quikquak-bundle.tar.gz.sha256
sudo tar -xzf quikquak-bundle.tar.gz -C /opt/quikquak --strip-components=1
sudo bash /opt/quikquak/install.sh <hostname> <email>
```

Extracting keeps `.env`, the password and the certificate. Containers whose image changed restart, which ends their sessions.

## Limitations

- Renewing the certificate stops the gateway for a few seconds about every 60 days. Open streams reconnect.
- Sign-in allows 20 quick password attempts per client address, then 10 per minute. Users behind one NAT share that allowance.
- Simulators can reach the internet. Integrations that need keys or a local service, such as IBM Quantum, Amazon Braket and Ollama, stay unconfigured and report that they are unavailable.
- A simulator can open connections to the gateway and session manager on its own network. These offer only the sign-in pages.
- One instance has no redundancy. Updating or restarting it ends all sessions.
- Each simulator is capped at 2 vCPUs and 2 GiB. Ten sessions at their caps would exceed 8 vCPUs and 16 GiB, but typical use is far lower. Watch `docker stats`.
