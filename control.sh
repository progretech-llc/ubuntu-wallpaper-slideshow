#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
app="$root/slideshow.py"
service=wallpaper-slideshow.service
choice=${1:-}
gui=false
if [[ -z $choice ]]; then
    if ! command -v zenity >/dev/null; then
        echo 'Usage: wallpaper-slideshow-control {status|start|stop|restart|settings DIRECTORY SECONDS|preview}' >&2
        exit 2
    fi
    choice=$(zenity --list --title='Wallpaper Slideshow Control' --column='Action' Status Settings Preview Start Stop Restart) || exit 0
    gui=true
fi
case ${choice,,} in
    status)
        status=$(systemctl --user status "$service" --no-pager 2>&1) || true
        directory=$("$app" --get-directory 2>/dev/null) || directory='Settings invalid; choose Settings to repair.'
        interval=$("$app" --get-interval 2>/dev/null) || interval='unavailable'
        details=$(printf 'Folder: %s\nInterval: %s seconds\n\n%s' "$directory" "$interval" "$status")
        if $gui; then
            zenity --text-info --title='Wallpaper Slideshow Status' --width=720 --height=440 <<< "$details" || true
        else
            printf '%s\n' "$details"
        fi
        ;;
    settings)
        if $gui; then
            current=$("$app" --get-directory 2>/dev/null) || current="$HOME/Pictures"
            folder=$(zenity --file-selection --directory --title='Choose local wallpaper folder' --filename="${current%/}/") || exit 0
            current_interval=$("$app" --get-interval 2>/dev/null) || current_interval=30
            seconds=$(zenity --entry --title='Wallpaper interval' --text='Seconds between images (positive number)' --entry-text="$current_interval") || exit 0
        else
            [[ $# == 3 ]] || { echo 'Usage: control.sh settings DIRECTORY SECONDS' >&2; exit 2; }
            folder=$2; seconds=$3
        fi
        if ! "$app" --save-settings --directory "$folder" --interval "$seconds"; then
            if $gui; then zenity --error --title='Wallpaper settings' --text='Choose an existing folder and positive interval.' || true; fi
            exit 1
        fi
        if $gui; then
            zenity --info --title='Wallpaper settings saved' --text='Settings saved locally. Choose Restart when you want the slideshow to use them.' || true
        else
            echo 'Settings saved locally. Restart the slideshow to apply.'
        fi
        ;;
    preview)
        if ! file=$("$app" --preview); then
            if $gui; then zenity --error --title='Preview' --text='No supported local images in your configured folder.' || true; fi
            exit 1
        fi
        if $gui; then
            if ! command -v xdg-open >/dev/null; then zenity --error --title='Preview' --text='No local image viewer available.' || true; exit 1; fi
            xdg-open "$file"
        else
            printf '%s\n' "$file"
        fi
        ;;
    start|stop|restart)
        systemctl --user "${choice,,}" "$service"
        if $gui; then zenity --info --title='Wallpaper Slideshow' --text="Slideshow: ${choice,,} completed." || true; fi
        ;;
    *) echo 'Choose status, settings, preview, start, stop, or restart' >&2; exit 2 ;;
esac
