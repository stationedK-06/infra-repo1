# Cloudflare Tunnel Setup (worker01 and Droplet)

Both worker01 and the Droplet each run their own `cloudflared` tunnel.
Reused steps below — do this on each host, adjusting the tunnel name /
hostnames.

## Install

```bash
curl -L https://pkg.cloudflare.com/cloudflare-main.gpg | \
  sudo gpg --yes --dearmor -o /usr/share/keyrings/cloudflare-main.gpg
echo 'deb [signed-by=/usr/share/keyrings/cloudflare-main.gpg] https://pkg.cloudflare.com/cloudflared any main' | \
  sudo tee /etc/apt/sources.list.d/cloudflared.list
sudo apt update
sudo apt install cloudflared -y
```

## Authenticate + create tunnel

```bash
cloudflared tunnel login          # opens a URL — open in a browser, pick the zone
cloudflared tunnel create <tunnel-name>
```
Note the tunnel ID printed — you'll need it in `config.yml`.

## Config file — place under `/etc/cloudflared/`, not `~/.cloudflared/`

Running `cloudflared` under `sudo` resolves `~` to `/root`, which causes
"can't find config.yml" errors if the config only lives in your user's
home directory. Copy everything into the system path instead:

```bash
sudo mkdir -p /etc/cloudflared
sudo cp ~/.cloudflared/config.yml /etc/cloudflared/config.yml
sudo cp ~/.cloudflared/*.json /etc/cloudflared/
```

Then edit `/etc/cloudflared/config.yml` so `credentials-file` points at
the `/etc/cloudflared/<tunnel-id>.json` path (not the `~/.cloudflared/`
one). See `minipc/cloudflared/config.yml` and
`droplet/cloudflared/config.yml` for the actual templates used here.

## DNS routing — run without sudo

`cloudflared tunnel route dns` needs `~/.cloudflared/cert.pem`, which only
exists under your own user's home directory (not root's) — run this
**without** `sudo`:

```bash
cloudflared tunnel route dns <tunnel-name> <hostname>
```

## Install as a systemd service

```bash
sudo cloudflared service install
sudo systemctl enable --now cloudflared
sudo systemctl status cloudflared
```

> **Careful**: if you're SSH'd in *through* this same tunnel, restarting
> the `cloudflared` service will drop your current SSH session (expected —
> just reconnect a few seconds later once the service is back up).

## Raw TCP services (SSH, Redis) need a client-side proxy

Cloudflare's edge does not pass raw TCP through directly — only
HTTP(S) ingress works "for free". For `ssh://` or `tcp://` ingress
entries, the connecting side needs `cloudflared access tcp`:

```bash
cloudflared access tcp --hostname <hostname> --url localhost:<local-port>
```

This is what `macbook/launchd/` and `minipc/systemd/redis-tunnel.service`
keep running persistently, so RQ / redis-cli / etc. on each side just
talk to `localhost:<port>` as if Redis were local.

Note: worker01's SSH ingress is set up so `cloudflared service install`
handles the ingress server-side, so a plain `ssh joohan@ssh.<YOUR_DOMAIN>`
from the client works directly without a client-side `cloudflared access`
proxy in that particular case. Redis (`tcp://` ingress) is the one that
does need the client-side proxy, since there's no server that natively
speaks HTTP for it.
