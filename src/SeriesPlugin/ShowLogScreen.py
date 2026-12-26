# SeriesPlugin for Enigma2, (c) 2012 betonme and contributors
# License: GPLv2 or later, see the file LICENSE

from os.path import getsize

from Components.ActionMap import ActionMap
from Components.Pixmap import Pixmap
from Components.ScrollLabel import ScrollLabel
from Screens.Screen import Screen

from . import _


class ShowLogScreen(Screen):
	"""The end of the log file in the console screen of the skin."""

	MAX_SIZE = 64 * 1024

	def __init__(self, session, logFile):
		Screen.__init__(self, session)
		self.skinName = ["TestBox", "Console"]
		self.logFile = logFile
		self.setTitle(_("Show Log file"))
		self["Image"] = Pixmap()  # Part of the console screen in some skins.
		self["text"] = ScrollLabel("")
		self["actions"] = ActionMap(["WizardActions", "DirectionActions"], {
			"ok": self.close,
			"back": self.close,
			"up": self["text"].pageUp,
			"down": self["text"].pageDown,
			"left": self["text"].pageUp,
			"right": self["text"].pageDown
		}, -1)
		self.onLayoutFinish.append(self.readLog)

	def readLog(self):
		try:
			with open(self.logFile, "rb") as fd:
				fd.seek(max(0, getsize(self.logFile) - self.MAX_SIZE))
				text = fd.read().decode("utf-8", "replace")
		except OSError:
			text = ""
		self["text"].setText(text or _("No log file found"))
		self["text"].lastPage()
