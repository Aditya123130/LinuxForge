# LinuxForge lab web server: Apache 2.4 + PHP 8.5 (mod_php) + mod_ssl, Experiment Registry app (SVC-01/02/09).
# Built locally from the pinned Alpine digest; never pushed. TLS material is copied in at `lab up`.
FROM alpine@sha256:69447917796609cfd4bc55d0e4989e311549510ca3c5ee4eb768e25dce5f78bc
RUN apk add --no-cache apache2=2.4.71-r0 apache2-ssl=2.4.71-r0 php85=8.5.13-r0 php85-apache2=8.5.13-r0 \
        php85-mysqli=8.5.13-r0 su-exec=0.3-r0 \
    && rm -f /etc/apache2/conf.d/*.conf \
    && install -d -o apache -g apache -m 0750 /run/apache2 \
    && install -d -m 0755 /run/lab \
    && install -d -m 0700 /run/lab-in
COPY httpd-lab.conf /etc/apache2/httpd-lab.conf
COPY app/ /srv/lab/app/
COPY entrypoint.sh /usr/local/sbin/lab-entrypoint
LABEL io.linuxforge.owned="true" io.linuxforge.component="lab-web"
EXPOSE 8080 8443
ENTRYPOINT ["/usr/local/sbin/lab-entrypoint"]
