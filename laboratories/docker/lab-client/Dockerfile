# LinuxForge lab client: DNS, HTTP and TCP tools for in-lab probes (EXP-028/029). No services.
FROM alpine@sha256:69447917796609cfd4bc55d0e4989e311549510ca3c5ee4eb768e25dce5f78bc
RUN apk add --no-cache bind-tools=9.20.30-r1 curl=8.23.0-r0 netcat-openbsd=1.234.1-r0
LABEL io.linuxforge.owned="true" io.linuxforge.component="lab-client"
ENTRYPOINT ["sleep", "infinity"]
