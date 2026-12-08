#!/bin/sh
# Initialise an empty MariaDB data directory (schema + application user), then run mariadbd as mysql.
set -eu
# Restart-safe: the password is needed only to initialise an empty data directory; a later start
# (docker start after a stop) reuses the initialised data directory.
pwfile=/run/lab-in/db_app_password
install -d -o mysql -g mysql -m 0750 /run/mysqld /var/lib/mysql
if [ ! -d /var/lib/mysql/mysql ]; then
    [ -s "$pwfile" ] || { echo "lab-db: missing $pwfile (start the lab with linuxforge lab up)" >&2; exit 1; }
    pw=$(cat "$pwfile")
    case "$pw" in ''|*[!0-9a-f]*) echo "lab-db: invalid password file" >&2; exit 1 ;; esac
    rm -f "$pwfile"
    su-exec mysql mariadb-install-db --datadir=/var/lib/mysql --skip-test-db \
        --auth-root-authentication-method=socket >/dev/null
    su-exec mysql mariadbd --datadir=/var/lib/mysql --skip-networking --socket=/run/mysqld/init.sock &
    pid=$!
    i=0
    until mariadb-admin --socket=/run/mysqld/init.sock ping >/dev/null 2>&1; do
        i=$((i + 1)); [ "$i" -lt 120 ] || { echo "lab-db: init server did not start" >&2; exit 1; }
        sleep 0.5
    done
    {
        cat /lab-init/schema.sql
        printf "CREATE USER 'registry'@'%%' IDENTIFIED BY '%s';\n" "$pw"
        printf "GRANT SELECT, INSERT, DELETE ON registry.* TO 'registry'@'%%';\nFLUSH PRIVILEGES;\n"
    } | mariadb --socket=/run/mysqld/init.sock -uroot
    mariadb-admin --socket=/run/mysqld/init.sock -uroot shutdown
    wait "$pid" || true
fi
unset pw
exec su-exec mysql mariadbd --datadir=/var/lib/mysql --skip-networking=0 --bind-address=0.0.0.0 --port=3306 \
    --socket=/run/mysqld/mysqld.sock --skip-name-resolve
