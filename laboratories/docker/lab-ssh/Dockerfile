# LinuxForge lab SSH server: key-only login for the disposable account lflab (SVC-03, EXP-033).
# Host and client keys are generated per `lab up` and copied in; none are baked into the image.
FROM alpine@sha256:69447917796609cfd4bc55d0e4989e311549510ca3c5ee4eb768e25dce5f78bc
RUN apk add --no-cache openssh-server=10.6_p2-r0 \
    && adduser -D -s /bin/sh -g "LinuxForge lab user" lflab \
    && sed -i 's/^lflab:!/lflab:*/' /etc/shadow \
    && install -d -m 0700 /run/lab-in \
    && rm -f /etc/ssh/ssh_host_*
COPY sshd_lab_config /etc/ssh/sshd_lab_config
COPY entrypoint.sh /usr/local/sbin/lab-entrypoint
LABEL io.linuxforge.owned="true" io.linuxforge.component="lab-ssh"
EXPOSE 2222
ENTRYPOINT ["/usr/local/sbin/lab-entrypoint"]
