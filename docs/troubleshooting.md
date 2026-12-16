# Troubleshooting

Start with `.venv/bin/linuxforge doctor`. It is read-only and shows which capabilities are missing.

| Message or symptom | Cause and fix |
|---|---|
| `refusing to run as root (SAFE-01)` | Run as an ordinary user, without `sudo`. |
| `refusing to target protected host device or mount: '/mnt/c/…'` | Evidence cannot be written to a Windows drive. Keep the checkout, or `--evidence-dir`, in the Linux filesystem. |
| `BLOCKED … missing capabilities: lab_running` | Run `linuxforge lab up` first. |
| `BLOCKED … docker_rootless` or `docker_lab_image` | Set up [rootless Docker](installation.md#rootless-docker-optional), then run `make lab-image` and `make lab-images`. |
| `unknown or unimplemented experiment` | The ID is planned but has no definition in 1.0, or is misspelled. See `linuxforge list` and `linuxforge fault --list`. |
| `refusing to overwrite …` | `report` and `coverage --html` only create new files. Choose another name. |
| `INVALID … SHA-256 mismatch` | The bundle changed after it was written. Do not repair it; run the experiment again. |
| Everything is "stale" in `coverage` | The evidence was recorded by another version. Run the experiments again. |
| `ModuleNotFoundError` after `git pull` | Reinstall: `.venv/bin/python -m pip install -r requirements.lock` |
| `python3 -m venv` fails | Install your distribution's `python3-venv` package. |

## Docker works, but LinuxForge does not see it

LinuxForge uses only the context named `rootless` and ignores a rootful daemon:

```bash
docker context ls
docker --context rootless info
systemctl --user status docker
```

Under WSL2 the rootless daemon needs systemd, which current Ubuntu images enable by default.

## Leftovers after an interrupted run

```bash
.venv/bin/linuxforge cleanup --dry-run
.venv/bin/linuxforge cleanup
.venv/bin/linuxforge lab down
```

These remove only resources that carry LinuxForge's ownership marker or label. Do not use `docker system prune` for this; it would affect your other projects.

## Tests are skipped

Docker tests skip without the rootless daemon, and browser tests skip without Chromium. The skip reason is printed. See [development](development.md#tests).

## Still stuck?

Open an issue with the command, its output and the version. Evidence is redacted, but review it before you share it. Report security problems [privately](../SECURITY.md#reporting-a-vulnerability).
