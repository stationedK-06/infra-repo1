# One SSH Config Entry, Shared By Every Tool

Instead of configuring each dev tool's own "remote connection" feature
separately, register the host once in `~/.ssh/config` on the MacBook.
Plain `ssh`, VS Code's Remote-SSH extension, Claude Cowork ("Where Claude
runs → SSH"), and Codex (Settings → Connections → SSH) all read
`~/.ssh/config` and auto-discover concrete host aliases from it.

```
Host worker01
    HostName ssh.<YOUR_DOMAIN>
    User joohan
    IdentityFile ~/.ssh/id_ed25519
```

After this, `ssh worker01` works, and the same alias should show up as a
selectable host inside VS Code / Cowork / Codex's connection pickers
without re-entering the hostname each time.

## Keeping a persistent working session (tmux)

Any of the tools above dropping their connection (network blip, laptop
closed, app restarted) doesn't have to mean losing your place. Run work
inside a `tmux` session on worker01:

```bash
ssh worker01
tmux new -s main       # first time
# ...working...
# connection drops, or you close the laptop
```

Reattaching from any tool/terminal later:
```bash
ssh worker01
tmux attach -t main
```

Whatever was running is still there. This is what makes switching between
"quick check from phone/Cowork" and "sit down and actually code" feel
like the same continuous session rather than separate disconnected ones.

## Division of labor: interactive dev vs. background jobs

- **SSH / Cowork / Codex / VS Code + tmux** → for anything you want to
  actively drive or watch happen (debugging, refactoring, exploratory
  work).
- **Job queue (`macbook/submit.py`)** → for fire-and-forget work you don't
  need to babysit (CI builds, long-running scripts, anything triggered
  programmatically rather than by a person sitting at a prompt).

See `docs/job-submission-guide.md` for the latter.
