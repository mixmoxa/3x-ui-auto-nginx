ARG DISTRO=ubuntu:24.04
FROM ${DISTRO}
ARG DISTRO
ARG MINIMAL_DNS=0
ENV DEBIAN_FRONTEND=noninteractive
RUN --mount=type=secret,id=proxy_ca,target=/run/proxy-ca.pem,mode=0444 \
    --mount=type=bind,source=tests/ci_retry.sh,target=/tmp/ci_retry.sh \
    . /tmp/ci_retry.sh && \
    if test -f /run/proxy-ca.pem; then printf 'Acquire::https::CaInfo "/run/proxy-ca.pem";\n' > /etc/apt/apt.conf.d/99test-proxy; fi && \
    apt_setup() { \
      ci_image_apt_install yes systemd systemd-sysv systemd-resolved dbus \
        openssh-server fail2ban unattended-upgrades nftables kmod nginx libnginx-mod-stream certbot sqlite3 \
        python3 python3-systemd python3-cryptography apache2-utils python3-configobj openssl ca-certificates iproute2 curl wget jq procps iptables dpkg-dev tcpdump tar gzip && \
      if test "$MINIMAL_DNS" = 0; then ci_image_apt_install no qemu-user; fi; \
    } && \
    if test "$DISTRO" = debian:13; then ci_retry ci_image_apt apt_setup; else ci_image_apt apt_setup; fi && \
    rm -f /etc/apt/apt.conf.d/99test-proxy && mkdir -p /run/sshd && ssh-keygen -A
RUN --mount=type=secret,id=proxy_ca,target=/run/proxy-ca.pem \
    mkdir -p /opt/xui-ci && \
    if test -f /run/proxy-ca.pem; then export CURL_CA_BUNDLE=/run/proxy-ca.pem; fi; \
    curl -fLsS --retry 3 --connect-timeout 15 --max-time 120 \
      https://github.com/AdguardTeam/AdGuardHome/releases/download/v0.107.79/AdGuardHome_linux_amd64.tar.gz -o /tmp/agh.tar.gz && \
    printf 'c48f4a43000665484c5ec28177de11a004759b620dae8f77b2aabefc9ef3687f  /tmp/agh.tar.gz\n' | sha256sum --check --status && \
    tar -xzf /tmp/agh.tar.gz -C /opt/xui-ci --strip-components=2 ./AdGuardHome/AdGuardHome && rm /tmp/agh.tar.gz
RUN --mount=type=secret,id=proxy_ca,target=/run/proxy-ca.pem,mode=0444 \
    --mount=type=bind,source=tests/ci_retry.sh,target=/tmp/ci_retry.sh \
    . /tmp/ci_retry.sh && \
    apt_fixtures() { \
      mkdir -p /opt/xui-ci/apt && cd /opt/xui-ci/apt && ci_image_apt_fetch no download systemd-resolved ufw && \
      for spec in xui-ci-upgrade:1 xui-ci-upgrade:2 xui-ci-retained:1; do \
        package=${spec%:*}; version=${spec#*:}; mkdir -p /tmp/ci-package/DEBIAN; \
        printf 'Package: %s\nVersion: %s\nArchitecture: all\nMaintainer: CI <ci@example.invalid>\nDescription: isolated APT regression fixture\n' "$package" "$version" > /tmp/ci-package/DEBIAN/control; \
        if test "$package:$version" = xui-ci-upgrade:2; then printf '#!/bin/sh\nset -e\ntouch /run/reboot-required\n' > /tmp/ci-package/DEBIAN/postinst; chmod 755 /tmp/ci-package/DEBIAN/postinst; fi; \
        dpkg-deb --build /tmp/ci-package "$package-$version.deb" && rm -rf /tmp/ci-package || exit 1; \
      done && dpkg-scanpackages --multiversion . > Packages && \
      dpkg -r systemd-resolved && \
      if test "$DISTRO" = ubuntu:26.04; then \
        ci_image_apt_fetch no install -y --download-only curl wget jq bash sudo nginx-full certbot sqlite3 ufw netcat-openbsd mtr-tiny python3 python3-configobj python3-cryptography libcap2-bin openssl procps iproute2 tar gzip tzdata ca-certificates apache2-utils && \
        mkdir -p /opt/xui-ci/nginx && cp /var/cache/apt/archives/*.deb /opt/xui-ci/nginx/ && \
        cd /opt/xui-ci/nginx && ci_image_apt_fetch no download nginx nginx-common libnginx-mod-stream && dpkg-scanpackages . > Packages; \
      fi; \
    } && \
    if test "$MINIMAL_DNS" = 1; then \
      if test -f /run/proxy-ca.pem; then printf 'Acquire::https::CaInfo "/run/proxy-ca.pem";\n' > /etc/apt/apt.conf.d/99test-proxy; fi && \
      ci_image_apt apt_fixtures && rm -f /etc/apt/apt.conf.d/99test-proxy; \
    fi
STOPSIGNAL SIGRTMIN+3
CMD ["/sbin/init"]

# Authenticate the same baseline before its real systemd/initial-install test.
COPY x-ui-latest.sh /opt/xui-ci/x-ui-latest.sh
COPY tests/release_contract.py /opt/xui-ci/tests/release_contract.py
RUN --mount=type=secret,id=proxy_ca,target=/run/proxy-ca.pem \
    if test -f /run/proxy-ca.pem; then export CURL_CA_BUNDLE=/run/proxy-ca.pem; fi; \
    cd /opt/xui-ci && \
    metadata=$(PYTHONPATH=tests python3 -c 'from release_contract import baseline; b=baseline(); print(b["version"],b["archives"]["amd64"])') && \
    set -- $metadata && \
    curl -fLsS --retry 3 --connect-timeout 15 --max-time 180 "https://github.com/MHSanaei/3x-ui/releases/download/$1/x-ui-linux-amd64.tar.gz" -o panel.tar.gz && \
    curl -fLsS --retry 3 --connect-timeout 15 --max-time 120 "https://github.com/MHSanaei/3x-ui/releases/download/$1/x-ui-linux-amd64.tar.gz.sha256" -o panel.sha256 && \
    PYTHONPATH=tests python3 -c 'import sys; from release_contract import verify,validate_layout; verify("panel.tar.gz","panel.sha256",sys.argv[1]); validate_layout("panel.tar.gz","amd64")' "$2"
