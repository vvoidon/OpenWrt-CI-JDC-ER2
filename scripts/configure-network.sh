#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# LuCI address adjustment adapted from VIKINGYFY/OpenWRT-CI Scripts/Settings.sh.
# Copyright (c) 2026 VIKINGYFY
# See LICENSE for the MIT license text.
set -euo pipefail

management_ip=$1
config_generate=package/base-files/files/bin/config_generate
sed -i '/lan) ipad=/s/192\.168\.[0-9]*\.[0-9]*/'"$management_ip"'/' "$config_generate"
if ! grep -Fq 'lan) ipad=${ipaddr:-"'"$management_ip"'"}' "$config_generate"; then
  echo '::error::Unable to set the default LAN management address'
  exit 1
fi

find feeds/luci/modules/luci-mod-system -type f -name flash.js -exec sed -i \
  "s/192\.168\.1\.1\b/$management_ip/g" {} +
