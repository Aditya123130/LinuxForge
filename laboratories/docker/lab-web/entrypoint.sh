#!/bin/sh
# Install the TLS key pair and DB password copied in by `linuxforge lab up`, then run httpd as `apache`.
# Restart-safe: on a later start (docker start after a stop) the copies installed in /run/lab are
# reused, because the copied-in secrets were deleted from /run/lab-in after the first install.
set -eu
if [ -s /run/lab-in/server.key ]; then
    for f in server.crt server.key db_app_password; do
        [ -s "/run/lab-in/$f" ] || { echo "lab-web: missing /run/lab-in/$f (start the lab with linuxforge lab up)" >&2; exit 1; }
    done
    # mode first, owner last: without CAP_FOWNER root cannot chmod a file it no longer owns
    install -m 0644 /run/lab-in/server.crt /run/lab/server.crt
    install -m 0600 /run/lab-in/server.key /run/lab/server.key
    install -m 0600 /run/lab-in/db_app_password /run/lab/db_app_password
    chown apache:apache /run/lab/server.crt /run/lab/server.key /run/lab/db_app_password
    rm -f /run/lab-in/server.key /run/lab-in/db_app_password
elif [ ! -s /run/lab/server.key ] || [ ! -s /run/lab/db_app_password ]; then
    echo "lab-web: no TLS key installed (start the lab with linuxforge lab up)" >&2
    exit 1
fi
su-exec apache rm -f /run/apache2/httpd.pid  # stale after a stop; httpd would refuse to start
exec su-exec apache httpd -f /etc/apache2/httpd-lab.conf -DFOREGROUND
