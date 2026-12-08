#!/usr/bin/env bash
# Inject nt35590 panel driver + USB D+ pullup fixes into
# msm8916-mainline/linux v6.12.1-msm8916.
# Run from root of checked-out kernel source tree.
set -eu

SRC_DIR="$(cd "$(dirname "$0")" && pwd)"
PANEL_DIR="drivers/gpu/drm/panel/msm8916-generated"

echo "==> Inject panel-lenovo-nt35590.c"
cp "$SRC_DIR/panel-lenovo-nt35590.c" "$PANEL_DIR/panel-lenovo-nt35590.c"

echo "==> Register in Makefile"
grep -q 'CONFIG_DRM_PANEL_LENOVO_NT35590' "$PANEL_DIR/Makefile" || \
  printf 'obj-$(CONFIG_DRM_PANEL_LENOVO_NT35590) += panel-lenovo-nt35590.o\n' >> "$PANEL_DIR/Makefile"

echo "==> Register in Kconfig (before endmenu)"
if ! grep -q 'config DRM_PANEL_LENOVO_NT35590' "$PANEL_DIR/Kconfig"; then
  python3 - "$PANEL_DIR/Kconfig" <<'PYEOF'
import sys
p = sys.argv[1]
s = open(p).read()
entry = '''config DRM_PANEL_LENOVO_NT35590
\ttristate "Lenovo nt35590 720p video"
\tdefault DRM_PANEL_MSM8916_GENERATED

'''
s = s.replace('endmenu', entry + 'endmenu')
open(p, 'w').write(s)
PYEOF
fi

echo "==> Apply USB D+ pullup patches"
python3 "$SRC_DIR/usb_patch.py"

echo "==> Patch kernel config"
python3 - "$SRC_DIR/pmos_config.aarch64" <<'PYEOF'
import sys
src = sys.argv[1]
dst = '.config'
s = open(src, encoding='utf8', errors='replace').read()
s = s.replace('# CONFIG_DRM_PANEL_LENOVO_NT35590 is not set',
              'CONFIG_DRM_PANEL_LENOVO_NT35590=y')
if 'CONFIG_DRM_PANEL_LENOVO_NT35590=y' not in s:
    s += '\nCONFIG_DRM_PANEL_LENOVO_NT35590=y\n'
# Ensure binder (needed by Android-style userland / pmOS) is on
s = s.replace('# CONFIG_ANDROID_BINDER_IPC is not set', 'CONFIG_ANDROID_BINDER_IPC=y')
# Ensure clean vermagic: LOCALVERSION fixed, AUTO off
s = s.replace('CONFIG_LOCALVERSION_AUTO=y', '# CONFIG_LOCALVERSION_AUTO is not set')
open(dst, 'w', encoding='utf8').write(s)
print('config written, driver built-in, USB patches applied')
PYEOF

echo "==> Done."
