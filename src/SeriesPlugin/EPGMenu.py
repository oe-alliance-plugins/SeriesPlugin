# SeriesPlugin for Enigma2, (c) 2012 betonme and contributors
# License: GPLv2 or later, see the file LICENSE

from Screens.ChoiceBox import ChoiceBox
from Screens.EpgSelection import EPGSelection
from Tools.BoundFunction import boundFunction

from . import _


class EPGMenu:
	"""The EPG has no menu for plugins: the key for date and time first asks what to do."""

	METHOD = "enterDateTime"

	def __init__(self):
		self.enabled = False
		# The class that really has the method: all EPG screens are derived from it.
		self.epgClass = next((x for x in EPGSelection.__mro__ if self.METHOD in x.__dict__), None)
		if self.epgClass:
			original = getattr(self.epgClass, self.METHOD)

			def enterDateTime(epg):
				self.keyDateTime(epg, original)

			# It stays there and only looks at the setting: other plugins may have replaced the method again later.
			setattr(self.epgClass, self.METHOD, enterDateTime)

	def enable(self, enabled):
		self.enabled = enabled

	def getCurrent(self, epg):
		try:
			event, service = epg[f"list{getattr(epg, 'activeList', '')}"].getCurrent()[:2]
		except (AttributeError, IndexError, KeyError, TypeError, ValueError):
			event, service = None, None
		return event, service

	def keyDateTime(self, epg, original):
		event, service = self.getCurrent(epg) if self.enabled else (None, None)
		if event and service:
			epg.session.openWithCallback(boundFunction(self.selected, epg, original, event, service), ChoiceBox, title=event.getEventName() or "", list=[
				(_("Go to date and time"), "date"),
				(_("Show series info (SP)"), "info")
			])
		else:
			original(epg)

	def selected(self, epg, original, event, service, answer=None):
		if answer and answer[1] == "date":
			original(epg)
		elif answer:
			from .SeriesPluginInfoScreen import SeriesPluginInfoScreen  # Only loaded when it is opened.
			epg.session.open(SeriesPluginInfoScreen, service, event)
