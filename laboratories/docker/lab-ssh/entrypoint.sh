#!/bin/sh
# Install the per-lab host key and lflab's authorized key, then run sshd in the foreground.
set -eu
for f in ssh_host_ed25519_key authorized_key; do
    [ -s "/run/lab-in/$f" ] || { echo "lab-ssh: missing /run/lab-in/$f (start the lab with linuxforge lab up)" >&2; exit 1; }
done
install -d -m 0755 /etc/ssh/lab /etc/ssh/lab/authorized_keys
install -m 0600 /run/lab-in/ssh_host_ed25519_key /etc/ssh/lab/ssh_host_ed25519_key
install -m 0644 /run/lab-in/authorized_key /etc/ssh/lab/authorized_keys/lflab
rm -f /run/lab-in/ssh_host_ed25519_key
exec /usr/sbin/sshd -D -e -f /etc/ssh/sshd_lab_config
