#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# LuCI and network defaults adapted from VIKINGYFY/OpenWRT-CI Scripts/Settings.sh.
# Copyright (c) 2026 VIKINGYFY
# See LICENSE for the MIT license text.
# Apply the selected upstream CI package replacements and RE-CS-08 defaults.
set -euo pipefail

initial_ip=$1

aliases=(vantage axonhub diskmanager gecoosac miniupnpd sing-box luci-app-homeproxy
  luci-app-timewol luci-app-upnp luci-app-wolplus luci-app-wolultra natmapt stuntman)
for name in "${aliases[@]}"; do
  while IFS= read -r -d '' directory; do
    python3 -c 'import shutil, sys; shutil.rmtree(sys.argv[1])' "$directory"
  done < <(find feeds/luci feeds/packages -maxdepth 3 -type d -iname "*$name*" -prune -print0)
done
for directory in feeds/ci_*; do
  ln -s "../$directory" "package/${directory##*/}"
done

find feeds/luci/collections -type f -name Makefile -exec sed -i \
  '/attendedsysupgrade/d; s/luci-theme-bootstrap/luci-theme-vantage/g' {} +
find feeds/luci/modules/luci-mod-system -type f -name flash.js -exec sed -i \
  "s/192\.168\.[0-9]*\.[0-9]*/$initial_ip/g" {} +
sed -i "s/192\.168\.[0-9]*\.[0-9]*/$initial_ip/g; s/hostname='.*'/hostname='OWRT'/g" \
  package/base-files/files/bin/config_generate

gnutls=feeds/packages/libs/gnutls/Makefile
if [[ -f "$gnutls" ]]; then
  sed -i '/package.mk/a CONFIGURE_ARGS += --without-tpm2' "$gnutls"
fi
menu=feeds/ci_luci_natmapt/root/usr/share/luci/menu.d/luci-app-natmap.json
if [[ -f "$menu" ]]; then
  sed -i 's/network/services/g' "$menu"
fi
