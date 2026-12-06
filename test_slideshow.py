import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from slideshow import images, set_wallpaper, settings, save_settings

ROOT = Path(__file__).resolve().parent


class SlideshowTests(unittest.TestCase):
    def test_image_filter_and_order(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ['b.jpg', 'a.PNG', 'notes.txt']:
                (root / name).touch()
            self.assertEqual([p.name for p in images(root)], ['a.PNG', 'b.jpg'])
            self.assertEqual(images(root / 'missing'), [])

    def test_uri_escapes_spaces_and_sets_both_themes(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'my image.png'
            path.touch()
            with patch('slideshow.subprocess.run') as run:
                self.assertTrue(set_wallpaper(path))
            self.assertEqual(run.call_count, 3)
            self.assertIn('%20', run.call_args_list[0].args[0][-1])
            self.assertEqual(run.call_args_list[1].args[0][-2], 'picture-uri-dark')
            path.unlink()
            with patch('slideshow.subprocess.run') as run:
                self.assertFalse(set_wallpaper(path))
                run.assert_not_called()

    def test_settings_save_validation_and_preview(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); folder = root / 'Local images'; folder.mkdir()
            image = folder / 'sample.png'; image.touch()
            config = root / 'config' / 'settings.json'
            save_settings(config, folder, 5.5)
            self.assertEqual(settings(config), {'directory': str(folder), 'interval': 5.5})
            self.assertEqual(config.stat().st_mode & 0o777, 0o600)
            for bad in (0, -1, float('nan'), float('inf'), True):
                with self.assertRaises(ValueError): save_settings(config, folder, bad)
            self.assertEqual(settings(config)['interval'], 5.5)
            cmd = [str(ROOT / 'slideshow.py'), '--config', str(config), '--preview']
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            self.assertEqual(result.stdout.strip(), str(image))
            image.unlink()
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)

    def test_scoped_install_update_uninstall_preserves_user_assets(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); fake = root / 'bin'; fake.mkdir(); log = root / 'systemctl.log'
            command = fake / 'systemctl'
            command.write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "$COMMAND_LOG"\n')
            command.chmod(0o755)
            env = {**os.environ, 'HOME': str(root), 'XDG_DATA_HOME': str(root/'data'), 'XDG_CONFIG_HOME': str(root/'config'), 'PATH': str(fake)+':'+os.environ['PATH'], 'COMMAND_LOG': str(log)}
            unit = root / 'config/systemd/user/wallpaper-slideshow.service'
            other = unit.parent / 'other-renderer.service'; other.parent.mkdir(parents=True)
            other.write_text('unrelated'); custom = 'existing user unit'; unit.write_text(custom)
            images_dir = root / 'Wallpapers'; images_dir.mkdir(); image = images_dir / 'a.png'; image.touch()
            # Existing unit survives ordinary installation; explicit upgrade backs it up.
            subprocess.run([str(ROOT/'install.sh')], env=env, capture_output=True, check=True)
            self.assertEqual(unit.read_text(), custom)
            subprocess.run([str(ROOT/'install.sh'), '--update-unit'], env=env, capture_output=True, check=True)
            self.assertIn('ExecStart=', unit.read_text()); self.assertEqual(next(unit.parent.glob('wallpaper-slideshow.service.previous.*')).read_text(), custom)
            subprocess.run([str(ROOT/'control.sh'), 'settings', str(images_dir), '15'], env=env, capture_output=True, check=True)
            result = subprocess.run([str(ROOT/'control.sh'), 'preview'], env=env, capture_output=True, text=True, check=True)
            self.assertEqual(result.stdout.strip(), str(image))
            subprocess.run([str(ROOT/'uninstall.sh')], env=env, capture_output=True, check=True)
            self.assertFalse(unit.exists()); self.assertEqual(other.read_text(), 'unrelated'); self.assertTrue(image.exists())
            self.assertTrue((root/'config/wallpaper-slideshow/settings.json').is_file())
            self.assertEqual(log.read_text().splitlines(), ['--user daemon-reload', '--user daemon-reload', '--user disable --now wallpaper-slideshow.service', '--user daemon-reload'])


if __name__ == '__main__':
    unittest.main()
