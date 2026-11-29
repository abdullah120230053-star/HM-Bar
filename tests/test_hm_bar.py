import ast
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "setup"))

from PyQt6.QtCore import QRectF
from PyQt6.QtGui import QColor, QImage, QPainter
from PyQt6.QtWidgets import QApplication

app = QApplication.instance() or QApplication([])

from main import DynamicIsland
from synced_lyrics import matching_lyrics, parse_lrc
from settings_app import Settings
from theme_fx import build_notch_path, paint_music_effect, paint_theme_intro, paint_theme_signature
from themes import THEME_PROFILES, lyric_text_color, resolve_theme_name
from visibility_hotkey import VisibilityHotkey
import build_meta
import setup_wizard
import trim_spec


class HMBarSuiteTests(unittest.TestCase):
    def test_ast_bom_and_unused_imports(self):
        py_files = sorted(
            p for p in ROOT.rglob("*.py")
            if not any(part in {".venv", "build", "dist", "__pycache__"} for part in p.parts)
        )
        self.assertGreaterEqual(len(py_files), 25)
        for p in py_files:
            raw = p.read_bytes()
            self.assertFalse(raw.startswith(b"\xef\xbb\xbf"), f"BOM found in {p.name}")
            tree = ast.parse(raw.decode("utf-8"), filename=str(p))
            imported, used = {}, set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imported[alias.asname or alias.name.split(".")[0]] = node.lineno
                elif isinstance(node, ast.ImportFrom):
                    for alias in node.names:
                        imported[alias.asname or alias.name] = node.lineno
                elif isinstance(node, ast.Name):
                    used.add(node.id)
            unused = [(n, ln) for n, ln in imported.items() if n not in used]
            self.assertEqual(unused, [], f"Unused imports in {p.name}: {unused}")

    def test_themes_contrast_and_painting(self):
        self.assertEqual(len(THEME_PROFILES), 20)
        self.assertEqual(resolve_theme_name("Ember"), "Solar Flare")
        self.assertEqual(resolve_theme_name("Orchid"), "Cyberpunk")
        self.assertEqual(resolve_theme_name("None"), "None")
        self.assertEqual(resolve_theme_name("unknown"), "None")

        rect = QRectF(0, 0, 400, 68)
        clip = build_notch_path(rect, 18.0)
        img = QImage(400, 68, QImage.Format.Format_ARGB32_Premultiplied)
        painter = QPainter(img)
        for name, info in THEME_PROFILES.items():
            c = lyric_text_color(info["accent"] or "#000000")
            self.assertGreaterEqual(c.lightness(), 200, f"Lyric color too dark for {name}: {c.name()}")
            accent = QColor(info["accent"] or "#60a5fa")
            paint_theme_signature(painter, rect, clip, name, 0.42, accent)
            for progress in (0.20, 0.62, 0.96):
                paint_theme_intro(painter, rect, clip, name, progress, accent)
        for eff in ("Glow Sweep", "Fluid Blobs", "Neon Border"):
            paint_music_effect(painter, rect, clip, eff, 0.35, QColor("#e10600"))
        painter.end()

    def test_synced_lyrics_preserve_offsets_and_blank_cues(self):
        self.assertEqual(
            parse_lrc("[offset:+500]\n[00:05.00][00:12.50]Verse\n[00:14.00]"),
            [(4.5, "Verse"), (12.0, "Verse"), (13.5, "")],
        )
        choices = [
            {"trackName": "Song", "artistName": "Other", "duration": 120, "syncedLyrics": "[00:01.00]Wrong"},
            {"trackName": "Song", "artistName": "Artist", "duration": 130, "syncedLyrics": "[00:01.00]Wrong"},
            {"trackName": "Song", "artistName": "Artist", "duration": 120, "plainLyrics": "Guess"},
        ]
        self.assertEqual(matching_lyrics(choices, "Artist", "Song", 120), [])
        choices.append({"trackName": "Song", "artistName": "Artist", "duration": 120, "syncedLyrics": "[00:08.00]Right"})
        self.assertEqual(matching_lyrics(choices, "Artist", "Song", 120), [(8.0, "Right")])

    def test_island_power_battery_and_hover_lyrics(self):
        with patch("main.MediaMonitor.start"):
            island = DynamicIsland()
            try:
                with patch.object(island, "_battery_info", return_value=(84, True)):
                    island.preferences["show_charging_percent"] = True
                    island.trigger_power_anim("plug")
                    self.assertEqual(island.power_event_kind, "plug")
                    self.assertEqual(island.battery_badge.percent, 84)
                    self.assertFalse(island.battery_badge.isHidden())
                    island.cleanup_charging_anim()
                    island.trigger_power_anim("unplug")
                    self.assertEqual(island.power_event_kind, "unplug")
                    self.assertEqual(island.battery_badge.percent, 84)
                    self.assertFalse(island.battery_badge.isHidden())
                    island.preferences["show_charging_percent"] = False
                    lbl, _, _ = island._power_status_text()
                    self.assertEqual(lbl, "On battery")
                    island.cleanup_charging_anim()

                island.current_state = "Hover"
                island.current_feature_index = island.features.index("media")
                island.media_state = "Playing"
                island.pending_lyric = "Immediate hover verse"
                island.showing_lyrics = False
                island.update_feature_view()
                self.assertTrue(island.showing_lyrics)
                self.assertEqual(island.media_lyric_text, "Immediate hover verse")
            finally:
                island.close()

    def test_settings_theme_clears_sticky_custom_accent(self):
        s = Settings()
        try:
            s.set_accent("#aa0000")
            self.assertEqual(s.accent, "#aa0000")
            s.select_theme("Anime")
            self.assertEqual(s.selected_theme, "Anime")
            self.assertEqual(s.accent, "")
            self.assertEqual(len(s.theme_pills), 20)
        finally:
            s.close()

    def test_setup_worker_extracts_zip_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            tp = Path(tmp)
            install_dir = tp / "HM-Bar"
            payload_dir = tp / "payload"
            payload_dir.mkdir()
            with zipfile.ZipFile(payload_dir / "payload.zip", "w", zipfile.ZIP_LZMA) as zf:
                for n in ("HM-Bar.exe", "HM-Bar-Settings.exe", "HM-Bar-Uninstall.exe"):
                    zf.writestr(n, b"MZ-test")
            (tp / "User" / "Desktop").mkdir(parents=True)

            class DummyKey:
                def __enter__(self): return self
                def __exit__(self, *a): pass

            with patch.dict(os.environ, {"APPDATA": str(tp / "AppData"), "USERPROFILE": str(tp / "User")}), \
                 patch.object(setup_wizard, "resource_path", side_effect=lambda rel: payload_dir if rel == "payload" else tp / rel), \
                 patch.object(setup_wizard, "create_shortcut", side_effect=lambda lp, *a: (lp.parent.mkdir(parents=True, exist_ok=True), lp.write_text("x"))), \
                 patch.object(setup_wizard.winreg, "CreateKey", return_value=DummyKey()), \
                 patch.object(setup_wizard.winreg, "SetValueEx"), \
                 patch.object(setup_wizard.winreg, "DeleteValue", side_effect=FileNotFoundError), \
                 patch.object(setup_wizard, "stop_hm_bar_processes"):
                w = setup_wizard.InstallWorker(install_dir, True, True, True)
                errs = []
                w.failed.connect(errs.append)
                w.run()
                self.assertEqual(errs, [])
                self.assertTrue((install_dir / "HM-Bar.exe").is_file())
                self.assertTrue((install_dir / "HM-Bar-Settings.exe").is_file())
                self.assertTrue((install_dir / "HM-Bar-Uninstall.exe").is_file())

    def test_power_broadcast_filter_and_ipc_reload(self):
        triggered = []
        hk = VisibilityHotkey(app, 0, lambda: None, power_callback=lambda: triggered.append("power"))
        try:
            import ctypes
            from ctypes import wintypes
            msg = wintypes.MSG()
            msg.message = VisibilityHotkey.WM_POWERBROADCAST
            msg.wParam = VisibilityHotkey.PBT_APMPOWERSTATUSCHANGE
            handled, _ = hk.nativeEventFilter(b"windows_generic_MSG", ctypes.addressof(msg))
            self.assertEqual(handled, False) if False else self.assertFalse(handled)
            self.assertEqual(triggered, ["power"])
        finally:
            hk.close()

    def test_trim_spec_and_version_metadata(self):
        sample = (
            "a = Analysis(['main.py'])\n"
            "pyz = PYZ(a.pure)\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            tp = Path(tmp)
            spec = tp / "HM-Bar.spec"
            spec.write_text(sample, encoding="utf-8")
            trim_spec.patch_spec(spec, is_setup=True)
            patched = spec.read_text(encoding="utf-8")
            self.assertIn("opengl32sw.dll", patched)
            self.assertIn("qt6network", patched)
            filtered = trim_spec.filter_toc(
                [("PyQt6\\Qt6\\bin\\opengl32sw.dll", "", "BINARY"), ("PyQt6\\Qt6\\bin\\Qt6Core.dll", "", "BINARY")],
                trim_spec.STRIP_SUBSTRINGS,
            )
            self.assertEqual([x[0] for x in filtered], ["PyQt6\\Qt6\\bin\\Qt6Core.dll"])
            vf = tp / "version.txt"
            build_meta.write_version_file(vf, "HM-Bar Test", "HM-Bar", "HM-Bar.exe")
            self.assertIn("CompanyName", vf.read_text(encoding="utf-8"))
            self.assertIn("HM-Bar Contributors", vf.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
