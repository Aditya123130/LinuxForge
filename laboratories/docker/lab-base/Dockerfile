# LinuxForge lab base image (class B experiments: users, groups, ownership, ACLs, umask, cron).
# Base pinned by digest (alpine 3.25.0 as pulled 2026-12-08); packages from the matching Alpine
# release repository. Built only into the rootless daemon; tagged linuxforge/lab-base:1.0.
FROM alpine@sha256:69447917796609cfd4bc55d0e4989e311549510ca3c5ee4eb768e25dce5f78bc
RUN apk add --no-cache acl shadow bash coreutils \
    && mkdir -p /lab && chmod 0755 /lab
LABEL io.linuxforge.owned="true" \
      io.linuxforge.image="lab-base" \
      org.opencontainers.image.title="LinuxForge lab base" \
      org.opencontainers.image.licenses="Apache-2.0"
CMD ["sleep", "600"]
