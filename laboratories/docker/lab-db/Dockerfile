# LinuxForge lab database: MariaDB 11.8 with the Experiment Registry schema (SVC-02/09).
# The application password is generated at `lab up` and copied in; the data directory starts empty
# on every `lab up` (no volumes), so the lab always deploys from a clean state.
FROM alpine@sha256:69447917796609cfd4bc55d0e4989e311549510ca3c5ee4eb768e25dce5f78bc
RUN apk add --no-cache mariadb=11.8.10-r0 mariadb-client=11.8.10-r0 su-exec=0.3-r0 \
    && install -d -m 0700 /run/lab-in
COPY schema.sql /lab-init/schema.sql
COPY entrypoint.sh /usr/local/sbin/lab-entrypoint
LABEL io.linuxforge.owned="true" io.linuxforge.component="lab-db"
EXPOSE 3306
ENTRYPOINT ["/usr/local/sbin/lab-entrypoint"]
