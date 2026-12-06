# Ubuntu Wallpaper Slideshow

A local GNOME wallpaper rotation service and optional graphical control menu. Both light and dark `picture-uri` values are updated; images remain on your machine and are never uploaded.

## Requirements and installation

GNOME, Python 3 (standard library only), `gsettings` and a user systemd session. `zenity` and `xdg-open` enable the optional graphical settings and preview. No hosted, cloud or commercial service is included.

```bash
./install.sh
./control.sh settings "$HOME/Pictures/Wallpapers" 30
./control.sh start
./control.sh status
```

`./install.sh --enable` starts the service immediately. `./control.sh` with no arguments opens the graphical menu: **Settings**, **Preview**, **Status**, Start, Stop and Restart. The settings file is local under `$XDG_CONFIG_HOME/wallpaper-slideshow/settings.json` (default `~/.config`). Selected folders must exist and intervals must be positive; changes take effect on restart. Preview opens the first local supported image without changing your wallpaper. The terminal `preview` command prints that path. PNG/JPEG/WebP images are sorted by filename. Missing or empty folders are retried without a busy loop.

To make a desktop shortcut, copy `wallpaper-slideshow-control.desktop.example` to `~/Desktop/Wallpaper Slideshow Control.desktop`, replace `YOUR_USER` with your login, and mark it executable. Direct use: `slideshow.py --directory PATH --interval SECONDS` (command-line values override saved settings).

## Update, rollback and uninstall

Ordinary reinstall preserves an existing unit, including manually set arguments. To migrate an old unit to settings-file defaults, use `./install.sh --update-unit`; it preserves a previous unit backup. Explicitly restart the slideshow if desired. For rollback, stop the slideshow, restore the backed-up unit and the known prior source revision, run `systemctl --user daemon-reload`, and start only if you choose.

`./uninstall.sh` removes only the slideshow unit and its installed scripts. It disables/stops only `wallpaper-slideshow.service`; it does not reset GNOME wallpaper settings, delete local images or settings, or stop other renderers. To pause across logins without removing it, run `systemctl --user disable --now wallpaper-slideshow.service`.

## Validation

`python3 -m unittest -v` runs isolated tests of the settings, image selection, GNOME command construction and service-script operation. They do not change the current user's wallpaper or systemd configuration. Supported target is Ubuntu/GNOME with a user systemd session; other desktop environments are not claimed.
