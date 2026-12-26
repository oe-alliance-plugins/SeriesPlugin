# SeriesPlugin for Enigma2, (c) 2012 betonme and contributors
# License: GPLv2 or later, see the file LICENSE

from logging import DEBUG, Formatter, StreamHandler, getLogger
from logging.handlers import RotatingFileHandler
from sys import exc_info, stdout
from threading import current_thread, main_thread
from twisted.internet import reactor

from Components.config import config
from Screens.MessageBox import MessageBox
from Tools.Notifications import AddPopup


class Logger:
	"""Writes to the shell and the log file as configured. success, warning, error and exception also show a popup."""

	MAX_SIZE = 1024 * 1024  # The file is in /tmp, that is the memory of the receiver.

	def __init__(self):
		self.localLog = []
		self.localLogEnabled = False
		self.instance = getLogger("SeriesPlugin")
		self.instance.setLevel(DEBUG)
		self.instance.propagate = False
		self.reinit()

	def reinit(self):
		for handler in self.instance.handlers[:]:
			self.instance.removeHandler(handler)
			handler.close()
		if config.plugins.seriesplugin.debug_prints.value:
			self.addHandler(StreamHandler(stdout), "[%(name)s] %(levelname)s - %(message)s")
		if config.plugins.seriesplugin.write_log.value:
			try:
				self.addHandler(RotatingFileHandler(config.plugins.seriesplugin.log_file.value, maxBytes=self.MAX_SIZE, backupCount=1, encoding="utf-8"), "%(asctime)s - %(levelname)s - %(message)s")
			except OSError as err:
				print(f"[SeriesPlugin] Error {err.errno}: Unable to write the log file! ({err.strerror})")

	def addHandler(self, handler, layout):
		handler.setFormatter(Formatter(layout))
		self.instance.addHandler(handler)

	def start(self):  # Collects the messages of one lookup for the caller, without the debug messages.
		self.localLog = []
		self.localLogEnabled = True

	def get(self):
		self.localLogEnabled = False
		return "".join([f"&#13;&#10;{x}" for x in self.localLog])

	def write(self, function, args, popup=None, timeout=0, trace=False):
		text = " ".join([str(x) for x in args])
		if self.localLogEnabled and function != self.instance.debug:
			self.localLog.append(text)
		function("%s", text, exc_info=trace and exc_info()[0] is not None)
		if popup is not None and timeout:
			if current_thread() is main_thread():
				self.showPopup(text, popup, timeout)
			else:
				reactor.callFromThread(self.showPopup, text, popup, timeout)

	def showPopup(self, text, popup, timeout):
		AddPopup(text, popup, timeout, f"SP_PopUp_ID_{popup}_{text}")

	def debug(self, *args):
		self.write(self.instance.debug, args)

	def info(self, *args):
		self.write(self.instance.info, args)

	def success(self, *args):
		self.write(self.instance.info, args, MessageBox.TYPE_INFO, config.plugins.seriesplugin.popups_success_timeout.value)

	def warning(self, *args):
		self.write(self.instance.warning, args, MessageBox.TYPE_WARNING, config.plugins.seriesplugin.popups_warning_timeout.value)

	def error(self, *args):
		self.write(self.instance.error, args, MessageBox.TYPE_ERROR, config.plugins.seriesplugin.popups_error_timeout.value)

	def exception(self, *args):
		self.write(self.instance.error, args, MessageBox.TYPE_ERROR, config.plugins.seriesplugin.popups_error_timeout.value, trace=True)


log = Logger()
