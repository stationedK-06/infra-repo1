# worker01 Hardening

Run all of these on worker01 after the base Ubuntu Server install and
after CMU-SECURE WiFi is connected (see `minipc/netplan/`).

## 1. SSH key auth (disable password login)

Cloud-init drops a config fragment that overrides `sshd_config` and
re-enables password auth — disable it:

```bash
sudo mv /etc/ssh/sshd_config.d/50-cloud-init.conf \
        /etc/ssh/sshd_config.d/50-cloud-init.conf.bak
```

In `/etc/ssh/sshd_config`, ensure:
```
PasswordAuthentication no
PermitRootLogin no
PubkeyAuthentication yes
```

```bash
sudo sshd -t                  # validate config
sudo systemctl restart ssh
```

**Before closing your original session**, confirm key-based login works
from a brand-new terminal/session — don't lock yourself out.

Import your public key from GitHub if you haven't already:
```bash
mkdir -p ~/.ssh && chmod 700 ~/.ssh
curl https://github.com/<your-github-username>.keys >> ~/.ssh/authorized_keys
chmod 600 ~/.ssh/authorized_keys
```
> Watch the filename — it must be `authorized_keys` (with the `s`), not
> `authorized_key`.

## 2. Firewall (ufw)

```bash
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow OpenSSH
sudo ufw enable
sudo ufw status
```

Cloudflare Tunnel is unaffected by this — it's an outbound connection, so
inbound-deny doesn't block it.

## 3. fail2ban

```bash
sudo apt install fail2ban -y
sudo systemctl enable --now fail2ban
sudo fail2ban-client status
sudo fail2ban-client status sshd
```

## 4. Automatic security updates

```bash
sudo apt install unattended-upgrades -y
sudo dpkg-reconfigure --priority=low unattended-upgrades
```

## 5. WiFi reconnect automation

`systemd-networkd-wait-online` can take a while to give up on 802.1X on
boot; a cron job nudges it back if it ever drops mid-session.

Script: `minipc/scripts/wifi_check.sh`

```bash
sudo cp minipc/scripts/wifi_check.sh /usr/local/bin/wifi_check.sh
sudo chmod +x /usr/local/bin/wifi_check.sh
sudo crontab -e
```
Add:
```
*/2 * * * * /usr/local/bin/wifi_check.sh >> /var/log/wifi_check.log 2>&1
```

## 6. (Outstanding) BIOS power-loss behavior

For a headless box that might sit through a power outage, set
**"Restore AC Power Loss" → "Power On"** in BIOS/UEFI so it comes back up
on its own instead of staying off until someone presses the power button.
Not yet done — see `docs/todo.md`.
