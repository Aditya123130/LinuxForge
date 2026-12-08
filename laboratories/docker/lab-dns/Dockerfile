# LinuxForge lab DNS: dnsmasq authoritative for lab.linuxforge.test only (no upstream, no DHCP).
FROM alpine@sha256:69447917796609cfd4bc55d0e4989e311549510ca3c5ee4eb768e25dce5f78bc
RUN apk add --no-cache dnsmasq=2.93-r0
LABEL io.linuxforge.owned="true" io.linuxforge.component="lab-dns"
EXPOSE 53/udp 53/tcp
ENTRYPOINT ["dnsmasq", "--keep-in-foreground", "--no-resolv", "--no-poll", "--no-hosts", "--no-dhcp-interface=*", \
            "--domain-needed", "--bogus-priv", "--log-queries", "--log-facility=-", "--pid-file=", "--user=dnsmasq", \
            "--local=/lab.linuxforge.test/", "--domain=lab.linuxforge.test"]
