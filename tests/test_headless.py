"""The helpers that keep test windows off your screen."""
import unittest

from tests.headless import BROADWAY_VARS, TIERS_VAR, X_DISPLAY_VAR, toolkit_env

DESKTOP = {"DISPLAY": ":0", "WAYLAND_DISPLAY": "wayland-0", "GDK_BACKEND": "x11"}


class TestToolkitEnv(unittest.TestCase):
    def test_private_displays_always_hide_windows(self):
        # Even outside the gui tier (a script using the helpers): this once opened windows on the desktop
        for tiers in ("", "unit", "unit,gui"):
            base = {**DESKTOP, BROADWAY_VARS["gtk4"]: ":61", TIERS_VAR: tiers}
            env = toolkit_env("gtk4", base)
            self.assertNotIn("WAYLAND_DISPLAY", env, tiers)
            self.assertNotIn("DISPLAY", env, tiers)
            self.assertEqual((env["GDK_BACKEND"], env["BROADWAY_DISPLAY"]), ("broadway", ":61"))

    def test_xvfb_serves_every_toolkit(self):
        env = toolkit_env(None, {**DESKTOP, X_DISPLAY_VAR: ":99"})
        self.assertEqual((env["DISPLAY"], env["GDK_BACKEND"]), (":99", "x11"))
        self.assertNotIn("WAYLAND_DISPLAY", env)

    def test_gui_tier_without_displays_hides_too(self):
        env = toolkit_env("qt", {**DESKTOP, TIERS_VAR: "unit,gui"})
        self.assertNotIn("DISPLAY", env)
        self.assertEqual(env["QT_QPA_PLATFORM"], "offscreen")

    def test_plain_unit_runs_are_left_alone(self):
        self.assertEqual(toolkit_env("gtk4", dict(DESKTOP)), DESKTOP)


if __name__ == "__main__":
    unittest.main()
