# Docker vs ufw — Why Ports Were Open Despite ufw Denying Them

This was the single biggest finding from a port-scan security review of
this infrastructure (see `security-scan-findings.md`), and it's
important enough to document as its own reference for future changes.

## The problem

Docker manages its own iptables rules (a `DOCKER-USER` chain, a `DOCKER`
chain, and NAT rules) whenever a container publishes a port with `-p` or
a compose `ports:` entry. **Those rules take priority over ufw's rules**,
regardless of what `ufw status` reports. In practice this meant several
ports were reachable from the internet that `ufw status` claimed were
blocked — including some (DNS, SIP) with no obvious source, which turned
out to be side effects of Docker's own rule generation, not a separately
misconfigured service.

## What was tried, and what actually worked

1. **`ufw-docker`** (a community script that patches ufw to filter
   Docker's published ports) — installed, but its generated
   `DOCKER-USER` chain still included a catch-all `ACCEPT` rule. Had to
   be manually flushed:
   ```bash
   sudo iptables -F DOCKER-USER
   sudo iptables -A DOCKER-USER -j RETURN
   ```

2. **`"iptables": false` in `/etc/docker/daemon.json`** — stops Docker
   from writing *new* DNAT rules, but:
   - Does **not** retroactively remove `docker-proxy` userland processes
     that are already bound to a published port. A full
     `docker compose down && docker compose up -d` (not just
     `docker compose restart`, and not just `systemctl restart docker`)
     was required to actually make the process stop listening.
   - On worker01 specifically, `docker info | grep -i iptables` kept
     reporting `Firewall Backend: iptables` even with the flag set,
     suggesting an nftables/iptables backend interaction that didn't
     fully respect the daemon flag on that host's Docker version.

3. **Removing the port mapping directly from the compose file** — this
   is what actually worked reliably on worker01, where the daemon flag
   wasn't enough. Coolify's Traefik proxy config lives at
   `/data/coolify/proxy/docker-compose.yml`; removing the unwanted
   `8080:8080` line from `ports:` and doing a full `down`/`up` closed it
   for good — until Coolify regenerates that file (see caveat below).

## Correct verification procedure

Don't trust `ufw status` alone, and don't trust a daemon-level flag
"working" without checking. After any change:

```bash
# On the host itself
sudo ss -tlnp                                    # what's actually listening
sudo iptables -L DOCKER-USER -n --line-numbers    # check for a catch-all ACCEPT
sudo iptables -L DOCKER -n --line-numbers
docker ps --format '{{.Names}}: {{.Ports}}'       # which container owns which port

# From outside (MacBook), against the public IP
nmap -sV -Pn -T4 --top-ports 100 <public IP>
```

## Known caveat: this isn't permanent

Coolify manages `docker-compose.yml` for its own proxy and may
regenerate it (on update, or when a server is re-validated in the
Coolify UI), silently re-adding port mappings that were manually
removed. **Re-check `sudo ss -tlnp` on worker01 periodically**,
especially after any Coolify update or "Revalidate server" action, since
a follow-up scan during this project did show some ports reappear
(though on a later re-check the underlying cause turned out to be a
different container's *internal* port being misread by nmap rather than
an actual regression — see `security-scan-findings.md` for the full
before/after detail). The takeaway either way: **re-verify after any
Coolify-triggered container restart, don't assume a fix is permanent.**
