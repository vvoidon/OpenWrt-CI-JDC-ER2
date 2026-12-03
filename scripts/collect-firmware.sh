#!/usr/bin/env bash
# Run inside the firmware source tree after compilation.
set -euo pipefail
shopt -s nullglob

output_dir=$1
state_file=$2
target=bin/targets/qualcommbe/ipq53xx
factory=("$target/"*jdcloud_re-cs-08*factory.bin)
sysupgrade=("$target/"*jdcloud_re-cs-08*sysupgrade.bin)

if (( ${#factory[@]} != 1 || ${#sysupgrade[@]} != 1 )); then
  echo '::error::Expected one RE-CS-08 factory image and one sysupgrade image'
  exit 1
fi

# Both RE-CS-08 image recipes pad the kernel partition to 7168 KiB.
rootfs_offset=$((7168 * 1024))
manifest="${factory[0]%-squashfs-factory.bin}.manifest"
{
  if installed=$(unsquashfs -offset "$rootfs_offset" -cat "${factory[0]}" lib/apk/db/installed 2>/dev/null); then
    awk '/^P:/ { package = substr($0, 3) } /^V:/ && package { print package " - " substr($0, 3); package = "" }' \
      <<< "$installed"
  else
    unsquashfs -offset "$rootfs_offset" -cat "${factory[0]}" usr/lib/opkg/status |
      awk -F ': ' '/^Package: / { package = $2 } /^Version: / && package { print package " - " $2; package = "" }'
  fi
} | LC_ALL=C sort > "$manifest"

for package in docker dockerd docker-compose luci-app-dockerman; do
  if ! grep -Eq "^$package - .+" "$manifest"; then
    echo "::error::The RE-CS-08 factory image does not include $package"
    exit 1
  fi
done

mkdir -p "$output_dir"
cp "${factory[@]}" "${sysupgrade[@]}" "$manifest" "$output_dir/"
cp .config "$output_dir/build.config"
cp "$state_file" "$output_dir/source-state.txt"
(cd "$output_dir" && sha256sum *.bin *.manifest build.config source-state.txt source-coverage.json > SHA256SUMS)
