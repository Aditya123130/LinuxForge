# LinuxForge lab base image (class B experiments: users, groups, ownership, ACLs, umask, cron).
# Base pinned by digest (alpine 3.25.0 as pulled 2026-12-08); packages pinned to exact versions of the
# matching Alpine release repository (as installed 2026-12-08, H-05). Built only into the rootless daemon;
# tagged linuxforge/lab-base:1.0.
FROM alpine@sha256:69447917796609cfd4bc55d0e4989e311549510ca3c5ee4eb768e25dce5f78bc
RUN apk add --no-cache acl=2.3.2-r1 shadow=4.20.4-r1 bash=5.3.9-r2 coreutils=9.11-r3 \
    && mkdir -p /lab && chmod 0755 /lab
LABEL io.linuxforge.owned="true" \
      io.linuxforge.image="lab-base" \
      org.opencontainers.image.title="LinuxForge lab base" \
      org.opencontainers.image.licenses="Apache-2.0"
CMD ["sleep", "600"]
