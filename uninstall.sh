#!/usr/bin/env bash
set -euo pipefail
bindir="${XDG_DATA_HOME:-$HOME/.local/share}/wallpaper-slideshow"
unit="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user/wallpaper-slideshow.service"
if [[ -L $bindir || -L ${unit%/*} || -L $unit ]]; then echo 'Refusing symlinked uninstall locations.' >&2; exit 1; fi
if [[ -f $unit ]]; then
    systemctl --user disable --now wallpaper-slideshow.service
    rm -- "$unit"
fi
rm -f -- "$bindir/slideshow.py" "$bindir/control.sh" "$bindir/uninstall.sh"
rmdir -- "$bindir" 2>/dev/null || true
systemctl --user daemon-reload
printf '%s\n' 'Slideshow service removed. Local images, settings and other renderers were not changed.'
