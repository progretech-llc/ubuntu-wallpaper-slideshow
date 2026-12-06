#!/usr/bin/env python3
"""Rotate local images through GNOME's light and dark wallpaper settings."""
import argparse
import json
import math
import os
import signal
import subprocess
import tempfile
import time
from pathlib import Path

EXTENSIONS = {'.png', '.jpg', '.jpeg', '.webp'}
RUNNING = True


def stop(_signal, _frame):
    global RUNNING
    RUNNING = False


def default_config():
    return Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config') / 'wallpaper-slideshow' / 'settings.json'


def positive_interval(value):
    if isinstance(value, bool):
        raise ValueError('Interval must be a positive number of seconds.')
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ValueError('Interval must be a positive number of seconds.')
    return number


def settings(config):
    defaults = {'directory': str(Path.home() / 'Pictures' / 'Wallpapers'), 'interval': 30.0}
    if config.exists():
        data = json.loads(config.read_text(encoding='utf-8'))
        if not isinstance(data, dict) or set(data) != {'directory', 'interval'} or not isinstance(data['directory'], str) or not data['directory'].strip():
            raise ValueError('Invalid settings; choose a folder and interval again.')
        return {'directory': str(Path(data['directory']).expanduser().absolute()), 'interval': positive_interval(data['interval'])}
    return defaults


def save_settings(config, directory, interval):
    directory = Path(directory).expanduser().resolve()
    if not directory.is_dir():
        raise ValueError('Choose an existing image folder.')
    interval = positive_interval(interval)
    config.parent.mkdir(parents=True, exist_ok=True)
    if config.is_symlink():
        raise ValueError('Refusing to replace a symlinked settings file.')
    with tempfile.NamedTemporaryFile('w', dir=config.parent, prefix='.settings-', delete=False, encoding='utf-8') as out:
        temporary = Path(out.name)
        try:
            json.dump({'directory': str(directory), 'interval': interval}, out, indent=2)
            out.write('\n')
            out.flush()
            os.fsync(out.fileno())
            os.chmod(temporary, 0o600)
        except BaseException:
            temporary.unlink(missing_ok=True)
            raise
    try:
        os.replace(temporary, config)
    finally:
        temporary.unlink(missing_ok=True)


def images(directory):
    try:
        return sorted(p for p in directory.iterdir() if p.is_file() and p.suffix.lower() in EXTENSIONS)
    except OSError:
        return []


def set_wallpaper(path):
    if not path.is_file():
        return False
    uri = path.resolve().as_uri()
    for key, value in [('picture-uri', uri), ('picture-uri-dark', uri), ('picture-options', 'zoom')]:
        subprocess.run(['gsettings', 'set', 'org.gnome.desktop.background', key, value], check=True)
    return True


def wait(seconds):
    deadline = time.monotonic() + seconds
    while RUNNING and time.monotonic() < deadline:
        time.sleep(max(0, min(0.5, deadline - time.monotonic())))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, default=default_config())
    parser.add_argument('--directory', type=Path, help='Override the configured local image directory')
    parser.add_argument('--interval', type=float, help='Override seconds per image')
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--save-settings', action='store_true')
    action.add_argument('--get-directory', action='store_true')
    action.add_argument('--get-interval', action='store_true')
    action.add_argument('--preview', action='store_true', help='Print the first local image path; do not change wallpaper')
    args = parser.parse_args(argv)
    try:
        config = args.config.expanduser()
        # Explicit settings entry can recover a malformed old config.
        if args.save_settings and args.directory is not None and args.interval is not None:
            save_settings(config, args.directory, args.interval)
            return 0
        saved = settings(config)
        directory = (args.directory or Path(saved['directory'])).expanduser().resolve()
        interval = positive_interval(args.interval if args.interval is not None else saved['interval'])
        if args.save_settings:
            save_settings(config, directory, interval)
            return 0
        if args.get_directory:
            print(directory)
            return 0
        if args.get_interval:
            print(f'{interval:g}')
            return 0
        if args.preview:
            found = images(directory)
            if not found:
                parser.error('No supported local images in the configured folder.')
            print(found[0])
            return 0
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
        parser.error(str(exc))
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    while RUNNING:
        found = images(directory)
        if not found:
            print(f'No supported images in {directory}; waiting for local files.', flush=True)
            wait(interval)
            continue
        for image in found:
            if not RUNNING:
                break
            if set_wallpaper(image):
                print(f'Wallpaper: {image}', flush=True)
                wait(interval)
        # Avoid a tight loop when every image vanished after enumeration.
        if RUNNING and not images(directory):
            wait(interval)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
