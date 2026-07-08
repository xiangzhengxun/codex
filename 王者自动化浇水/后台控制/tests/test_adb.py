import unittest

from farm_watering.actions import Action
from farm_watering.adb import compile_commands


class AdbCompileTests(unittest.TestCase):
    def test_click_maps_to_device_coordinates(self):
        commands = compile_commands([Action(2, "click", x=.5, y=.25, button="left")], 1920, 1080, 200, 800, 100)
        self.assertEqual(commands[0].args[-2:], ("960", "270"))

    def test_w_key_maps_to_held_joystick_swipe(self):
        actions = [Action(1, "key_down", key="w"), Action(2.5, "key_up", key="w")]
        command = compile_commands(actions, 1920, 1080, 200, 800, 100)[0]
        self.assertEqual(command.args[-5:], ("200", "800", "200", "700", "1500"))


if __name__ == "__main__":
    unittest.main()
