#!/bin/sh
# Install the per-lab host key and lflab's authorized key, then run sshd in the foreground.
# Restart-safe: on a later start the host key installed in /etc/ssh/lab is reused.
set -eu
if [ -s /run/lab-in/ssh_host_ed25519_key ]; then
    [ -s /run/lab-in/authorized_key ] || { echo "lab-ssh: missing /run/lab-in/authorized_key" >&2; exit 1; }
    install -d -m 0755 /etc/ssh/lab /etc/ssh/lab/authorized_keys
    install -m 0600 /run/lab-in/ssh_host_ed25519_key /etc/ssh/lab/ssh_host_ed25519_key
    install -m 0644 /run/lab-in/authorized_key /etc/ssh/lab/authorized_keys/lflab
    rm -f /run/lab-in/ssh_host_ed25519_key
elif [ ! -s /etc/ssh/lab/ssh_host_ed25519_key ] || [ ! -s /etc/ssh/lab/authorized_keys/lflab ]; then
    echo "lab-ssh: no host key installed (start the lab with linuxforge lab up)" >&2
    exit 1
fi
exec /usr/sbin/sshd -D -e -f /etc/ssh/sshd_lab_config
