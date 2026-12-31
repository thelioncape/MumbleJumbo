import io
import json
import logging
import subprocess
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, mock_open, patch

import music_bot


class TestLogging(unittest.TestCase):
	def setUp(self):
		self.addCleanup(music_bot.logger.setLevel, music_bot.logger.level)
		with open("config.default.json") as f:
			self.config = json.load(f)

	def bot(self):
		with patch("builtins.open", mock_open(read_data=json.dumps(self.config))):
			return music_bot.MumbleBot()

	def test_existing_configs_default_to_info(self):
		self.config.pop("log_level", None)
		self.bot()
		self.assertEqual(music_bot.logger.level, logging.INFO)

	def test_invalid_level(self):
		for level in ("verbose", None, 42):
			with self.subTest(level=level):
				self.config["log_level"] = level
				with self.assertRaisesRegex(ValueError, "log_level"):
					self.bot()

	def test_log_level_controls_idle_ticks(self):
		for level in ("debug", "WARNING"):
			with self.subTest(level=level):
				self.config["log_level"] = level
				bot = self.bot()
				bot.updateComment = Mock()
				output = io.StringIO()
				with patch("music_bot.time.sleep", side_effect=StopIteration), \
						patch.object(music_bot.logger, "handle") as handle, \
						redirect_stdout(output), self.assertRaises(StopIteration):
					bot.mainLoop()
				self.assertEqual(output.getvalue(), "")
				self.assertEqual(handle.called, level == "debug")

	def test_invalid_speed_logs_warning(self):
		bot = self.bot()
		with self.assertLogs(music_bot.logger, level="WARNING"):
			self.assertFalse(bot.configurables.speedchange("invalid"))

	def test_process_timeout_logs_warning_and_kills_process(self):
		process = Mock()
		process.wait.side_effect = subprocess.TimeoutExpired("worker", 5)
		with self.assertLogs(music_bot.logger, level="WARNING"):
			music_bot.ProcessManager()._kill(process)
		process.kill.assert_called_once_with()
