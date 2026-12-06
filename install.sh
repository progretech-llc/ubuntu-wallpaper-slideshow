#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
bindir="${XDG_DATA_HOME:-$HOME/.local/share}/wallpaper-slideshow"
unitdir="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
unit="$unitdir/wallpaper-slideshow.service"
enable=false; update=false
for arg in "$@"; do
    case "$arg" in --enable) enable=true;; --update-unit) update=true;; *) echo 'Usage: install.sh [--enable] [--update-unit]' >&2; exit 2;; esac
done
if [[ -L $bindir || -L $unitdir || -L $unit ]]; then echo 'Refusing symlinked installation locations.' >&2; exit 1; fi
mkdir -p "$bindir" "$unitdir"
for target in "$bindir/slideshow.py" "$bindir/control.sh" "$bindir/uninstall.sh"; do
    if [[ -L $target ]]; then echo 'Refusing symlinked installed script.' >&2; exit 1; fi
done
install -m 755 "$root/slideshow.py" "$bindir/slideshow.py"
install -m 755 "$root/control.sh" "$bindir/control.sh"
install -m 755 "$root/uninstall.sh" "$bindir/uninstall.sh"
if [[ ! -e $unit ]] || $update; then
    if [[ -e $unit ]]; then
        backup=$(mktemp "$unit.previous.XXXXXX")
        cp -p -- "$unit" "$backup"
        printf 'Previous unit preserved at %s\n' "$backup"
    fi
    escaped=${bindir//\\/\\\\}; escaped=${escaped//\"/\\\"}; escaped=${escaped//%/%%}
    temporary=$(mktemp "$unit.new.XXXXXX")
    trap 'rm -f -- "$temporary"' EXIT
    cat > "$temporary" <<EOF
[Unit]
Description=GNOME wallpaper slideshow
After=graphical-session.target

[Service]
Type=simple
ExecStart="$escaped/slideshow.py"
Restart=on-failure

[Install]
WantedBy=default.target
EOF
    chmod 644 "$temporary"
    mv -- "$temporary" "$unit"
    trap - EXIT
else
    printf 'Existing service unit preserved: %s (use --update-unit explicitly to enable settings-file defaults)\n' "$unit"
fi
systemctl --user daemon-reload
if $enable; then systemctl --user enable --now wallpaper-slideshow.service; fi
printf 'Installed. Use %s/control.sh settings DIRECTORY SECONDS or its graphical menu.\n' "$bindir"
