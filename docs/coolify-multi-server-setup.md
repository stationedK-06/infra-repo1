# Coolify — Registering worker01 as a Second Server

Coolify already ran on the Droplet (pre-existing). This documents adding
worker01 as a second server under the same Coolify instance, so it can
build and/or host deployments too — rather than installing a second,
independent Coolify instance on worker01 (which would have meant two
separate dashboards, two separate accounts to secure, and no shared
control plane).

## Why not run a second independent Coolify on worker01

Considered and rejected in favor of the single-instance-with-multiple-servers
approach: keeping one control plane (Droplet) that manages multiple
execution targets (Droplet itself, worker01) is what Coolify is designed
for, and avoids duplicated dashboards/accounts/update cycles.

## Trust model — know what this grants

Registering worker01 as a Coolify server gives the Droplet's Coolify
**root-equivalent control over worker01**: passwordless sudo over SSH,
plus Docker-socket access via the `coolify-sentinel` container it
deploys (`-v /var/run/docker.sock:/var/run/docker.sock`, `--pid host`).
This is by design for how Coolify manages remote servers — see
`security-inventory.md` for the full trust-boundary implications. It was
evaluated and accepted as a reasonable tradeoff for this setup; if
tighter isolation is wanted later, running Coolify's remote agent inside
a dedicated VM (e.g. via KVM/libvirt) on worker01, rather than against
the bare host, would contain the blast radius to that VM.

## 1. Prerequisites

**On worker01**: Docker installed.
```bash
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker joohan
```

**On worker01**: passwordless sudo for the Coolify-controlled account
(Coolify's automation runs non-interactively over SSH and cannot answer
a sudo password prompt):
```bash
sudo visudo
```
```
joohan ALL=(ALL) NOPASSWD:ALL
```

## 2. Dedicated SSH key for Droplet → worker01

Don't reuse a general-purpose key. Generate one specifically for this
link, on the Droplet:
```bash
ssh-keygen -t ed25519 -C "coolify-to-worker01" -f ~/.ssh/coolify_worker01
```
Register the **public** half on worker01:
```bash
# on worker01
echo "<contents of coolify_worker01.pub>" >> ~/.ssh/authorized_keys
```
Register the **private** half in Coolify's UI: Keys & Tokens → Private
Keys → Add Private Key.

## 3. The raw-TCP-over-Tunnel problem

Cloudflare's edge does not pass raw TCP through for a `ssh://` hostname
the way it does for HTTP(S) — Coolify's "Add Server" form does a direct
SSH socket connection, which times out against a Tunnel-fronted hostname
directly. The fix: run a local SSH proxy **on the Droplet itself**,
pointed at the Tunnel, and have Coolify connect to that local proxy
instead of the Tunnel hostname directly.

`/etc/systemd/system/worker01-ssh-proxy.service` (on the Droplet):
```ini
[Unit]
Description=Cloudflare Access SSH proxy to worker01
After=network-online.target
Wants=network-online.target

[Service]
ExecStart=/usr/bin/cloudflared access ssh --hostname ssh.<YOUR_DOMAIN> --url 0.0.0.0:2222
Restart=always
RestartSec=5
User=root

[Install]
WantedBy=multi-user.target
```
```bash
sudo systemctl daemon-reload
sudo systemctl enable --now worker01-ssh-proxy
```

**Bind to `0.0.0.0`, not `127.0.0.1`** — Coolify itself runs inside a
Docker container, so "localhost" from its perspective is the container's
own network namespace, not the Droplet host's. The proxy needs to be
reachable from Coolify's Docker bridge network.

Find that bridge's gateway IP:
```bash
docker network inspect coolify | grep Gateway
```

Allow that specific subnet through ufw (don't open 2222 to the whole
internet):
```bash
sudo ufw allow from <bridge subnet, e.g. 10.0.1.0/24> to any port 2222
```

## 4. Coolify "Add Server" form values

- **User**: the non-root account with passwordless sudo (e.g. `joohan`) — **not** `root`, since worker01 has `PermitRootLogin no`
- **IP Address/Domain**: the Docker bridge gateway IP from step 3 (e.g. `10.0.1.1`), not `localhost` and not the Tunnel hostname directly
- **Port**: `2222`
- **Private Key**: the `coolify-to-worker01` key registered in step 2
- **Wildcard Domain**: leave blank — this setup manages hostnames
  manually via Cloudflare Tunnel ingress rather than relying on
  Coolify's automatic subdomain assignment, which assumes a directly
  internet-reachable server

Click **Validate Server & Install Docker Engine**.

## 5. Using worker01 as a build server

Server → General → check **"Use it as a build server?"**.

When creating a new project/resource in Coolify:
- **Build Server**: worker01
- **Destination Server**: either worker01 or the Droplet, chosen per
  project — the two are independent settings, so "build on worker01,
  deploy to the Droplet" and "build and deploy both on worker01" are
  both valid configurations

Rule of thumb for picking a destination:
- **Droplet**: anything that needs to be always-up and reliably reachable
  (production-facing services) — worker01 is more exposed to power/network
  interruptions than a cloud Droplet
- **worker01**: CPU/memory-heavy builds, experimental/dev services,
  anything that benefits from worker01's larger resources, and later,
  GPU-dependent workloads once a GPU machine joins this infra

## 6. After registering: re-check port exposure

Registering a server deploys Coolify's proxy (Traefik) and sentinel
containers to it, which can open ports beyond what's expected. Always
re-run the verification steps in `docker-ufw-hardening.md` after
registering a new server or deploying a new project.
