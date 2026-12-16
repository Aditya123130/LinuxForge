# Installation

## Requirements

| Need | Details |
|---|---|
| Operating system | Linux on x86_64. The verified environment is Ubuntu 26.04 under WSL2; hosted CI also runs the non-Docker tests on Ubuntu 24.04. Other distributions may work but are not verified. |
| Python | 3.12, 3.13 or 3.14 |
| User | An ordinary user. LinuxForge refuses to run experiments as root and never uses `sudo`. |
| Docker (optional) | Only for class B experiments and the service lab: a **rootless** daemon, a Docker context named `rootless`, and Compose v2 |

## Linux

```bash
git clone https://github.com/Aditya123130/LinuxForge.git
cd LinuxForge
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock
.venv/bin/python -m pip install -e . --no-deps
.venv/bin/linuxforge --version
.venv/bin/linuxforge doctor
```

`requirements.lock` pins the versions the project was tested with. `doctor` is read-only: it lists what this machine can run and installs nothing. If `python3 -m venv` fails on Debian or Ubuntu, install your distribution's `python3-venv` package first.

To type `linuxforge` instead of `.venv/bin/linuxforge`, activate the environment with `source .venv/bin/activate`.

## Windows (WSL2)

LinuxForge does not run natively on Windows or in PowerShell. Use a WSL2 Linux distribution:

1. In PowerShell, run `wsl --install -d Ubuntu`, restart if asked, and create your Linux user.
2. Open the Ubuntu terminal and follow the Linux steps above there.
3. Keep the checkout in the Linux filesystem, for example under your home directory. LinuxForge refuses to write evidence to Windows drives such as `/mnt/c`.

To open a report in your Windows browser, run `explorer.exe report.html` in the directory that contains it.

## Rootless Docker (optional)

Follow Docker's own [rootless mode guide](https://docs.docker.com/engine/security/rootless/); setting it up changes your system, so LinuxForge does not do it for you. Then check:

```bash
docker context ls
docker --context rootless info
.venv/bin/linuxforge doctor
```

`doctor` should report `docker_rootless` and `docker_compose` as available. Build the lab images once, from the checkout:

```bash
make lab-images
make lab-image
```

`lab-images` builds the five service images; `lab-image` builds the base image used by the single-container experiments. The first build downloads pinned Alpine images and packages.

## Install the released package

Use this if you do not need the Docker lab or the source. LinuxForge is not on PyPI; install the wheel from the [1.0.0 release](https://github.com/Aditya123130/LinuxForge/releases/tag/v1.0.0):

```bash
python3 -m venv linuxforge-env
linuxforge-env/bin/python -m pip install https://github.com/Aditya123130/LinuxForge/releases/download/v1.0.0/linuxforge-1.0.0-py3-none-any.whl
linuxforge-env/bin/linuxforge list
```

To build it yourself from a checkout, run `make build`; the files are written to `dist/`.

The wheel contains the experiment definitions, the Bash lab scripts and the Compose file. The image build sources are only in the repository, so build lab images from a checkout.

## Uninstall

Delete the checkout and its `.venv`. LinuxForge also keeps run history and temporary workspaces in `~/.local/state/linuxforge`. Run `linuxforge lab down` and `linuxforge cleanup` first so that no containers are left behind.

Next: [Quick start](quick-start.md)
