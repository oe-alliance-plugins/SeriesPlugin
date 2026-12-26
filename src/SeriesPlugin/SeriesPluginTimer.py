# SeriesPlugin for Enigma2, (c) 2012 betonme and contributors
# License: GPLv2 or later, see the file LICENSE

from time import time

from enigma import eEPGCache, eTimer

from Components.config import config
from Components.UsageConfig import defaultMoviePath, preferredTimerPath
from Tools.BoundFunction import boundFunction

from . import _
from .Logger import log
from .SeriesPlugin import seriesPlugin


class SeriesPluginTimer:
	"""Renames timers, for the AutoTimer, on request and regularly in the independent mode."""

	TAG = "SeriesPlugin"
	SAVE_DELAY = 2000
	MAX_ERRORS = 10  # Lines in the popup, the log file has all of them.

	def __init__(self):
		self.errors = []
		self.counter = 0
		self.automatic = False
		self.saveTimer = eTimer()  # The AutoTimer resets many timers in a row, save them once.
		self.saveTimer.callback.append(self.saveTimers)
		self.cycleTimer = eTimer()
		self.cycleTimer.callback.append(self.runCycle)

	# Independent mode

	def applySettings(self):
		self.cycleTimer.stop()
		if config.plugins.seriesplugin.enabled.value and config.plugins.seriesplugin.autotimer_independent.value:
			self.cycleTimer.start(config.plugins.seriesplugin.independent_cycle.value * 60 * 1000)

	def runCycle(self):
		self.checkTimerList(automatic=True)

	def checkTimerList(self, automatic=False):
		recordTimer = self.getRecordTimer()
		if recordTimer:
			self.automatic = automatic
			for timer in recordTimer.timer_list[:]:
				self.getEpisode(timer)

	def getRecordTimer(self):
		import NavigationInstance  # The instance is replaced at runtime.
		return NavigationInstance.instance.RecordTimer if NavigationInstance.instance else None

	# One timer

	def logTimer(self, timer, code, text):
		"""The log of a timer is stored with it, the regular check must not repeat the same line."""
		log.info(timer.name, text)
		if getattr(timer, "sp_last_log", None) != (code, text):
			timer.sp_last_log = (code, text)
			timer.log(code, f"[SeriesPlugin] {text}")

	def getSkipReason(self, timer):
		reason = None
		if getattr(timer, "sp_in_queue", False):
			reason = (601, _("Skipping timer because it is already in queue"))
		elif self.TAG in timer.tags:
			reason = (607, f"{_('Skipping timer because it is already handled')}. {_('Can be configured within the setup')}")
		elif timer.begin < time() + 60:
			reason = (604, _("Skipping timer because it starts in less than 60 seconds"))
		elif timer.isRunning():
			reason = (605, _("Skipping timer because it is already running"))
		elif timer.justplay:
			reason = (606, _("Skipping timer because it is a just play timer"))
		elif not timer.service_ref:
			reason = (603, _("Skipping lookup because no channel is specified"))
		return reason

	def getEpisode(self, timer, block=False, restore=False):
		result = None
		begin = 0
		reason = self.getSkipReason(timer)
		if reason is None:
			event = self.getEvent(timer)
			if event:
				begin = event.getBeginTime()
				# Compare the length, Enigma2 replaces special characters in the name (Mad Men != Mad_Men).
				if len(timer.name) != len(event.getEventName() or ""):
					reason = (602, _("Skipping timer because it is already modified %s") % timer.name)
					if restore:
						self.restore(timer, event.getEventName(), begin)
			elif config.plugins.seriesplugin.timer_eit_check.value:
				reason = (603, _("Skipping timer because no event was found"))
			else:
				begin = timer.begin + config.recording.margin_before.value * 60
		if reason:
			self.logTimer(timer, *reason)
		else:
			self.logTimer(timer, 600, _("Try to find infos for %s") % timer.name)
			timer.sp_in_queue = True
			result = seriesPlugin.getEpisode(boundFunction(self.timerCallback, timer), timer.name, begin, timer.service_ref, block=block)
		return result

	def getEvent(self, timer):
		epgCache = eEPGCache.getInstance()
		event = timer.eit and epgCache.lookupEventId(timer.service_ref.ref, timer.eit)
		if not event and config.plugins.seriesplugin.timer_eit_check.value:
			event = epgCache.lookupEventTime(timer.service_ref.ref, timer.begin + (timer.end - timer.begin) // 2)
		return event

	def restore(self, timer, eventName, begin):
		"""Each search of the AutoTimer resets the description, the directory and the tags of its timers, but not the name."""
		eit, data = getattr(timer, "sp_data", (None, None))
		if data and eit == timer.eit:
			self.restoreCallback(timer, eventName, data)
		elif seriesPlugin.refactor.matchSeries(timer.name) and eit != timer.eit:
			timer.sp_data = (timer.eit, None)  # After a restart the SerienServer is asked once.
			seriesPlugin.getEpisode(boundFunction(self.restoreCallback, timer, eventName), eventName, begin, timer.service_ref)

	def restoreCallback(self, timer, eventName, data=None):
		if isinstance(data, dict) and self.isReset(timer, eventName, data):
			self.label(timer, data)
			self.saveTimer.start(self.SAVE_DELAY, True)
		if seriesPlugin.isIdle():
			self.showResult()

	def isReset(self, timer, eventName, data):
		refactor = seriesPlugin.refactor
		text = refactor.description("", data)
		sameName = timer.name.replace("_", " ") == refactor.title(eventName, data).replace("_", " ")
		return sameName and not timer.isRunning() and self.TAG not in timer.tags and (config.plugins.seriesplugin.timer_add_tag.value or bool(text and text not in timer.description))

	def label(self, timer, data):
		timer.sp_data = (timer.eit, data)
		timer.description = seriesPlugin.refactor.description(timer.description, data)
		if seriesPlugin.refactor.getPattern("directory"):
			timer.dirname = seriesPlugin.refactor.directory(timer.dirname or preferredTimerPath() or defaultMoviePath(), data)
		timer.calculateFilename()
		if config.plugins.seriesplugin.timer_add_tag.value:
			timer.tags.append(self.TAG)

	def timerCallback(self, timer, data=None):
		timer.sp_in_queue = False
		if isinstance(data, dict):
			timer.name = seriesPlugin.refactor.title(timer.name, data)
			self.label(timer, data)
			self.logTimer(timer, 610, _("Success: %s") % timer.name)
			self.counter += 1
		else:
			text = _("Failed: %s.") % data if data else _("No data available")
			self.logTimer(timer, 611 if data else 612, text)
			self.errors.append(f"{timer.name}: {text}")
		if seriesPlugin.isIdle():
			self.showResult()

	def saveTimers(self):  # Otherwise the new names are lost after a crash.
		recordTimer = self.getRecordTimer()
		if recordTimer:
			recordTimer.saveTimer()

	def showResult(self):
		if self.counter:
			self.saveTimers()
		if self.errors:
			lines = self.errors[:self.MAX_ERRORS] + (["..."] if len(self.errors) > self.MAX_ERRORS else [])
			text = "\n".join(["SeriesPlugin:", _("Timers that could not be renamed: %d") % len(self.errors), "", *lines])
			# The regular check also asks for films and news, these failures are no reason for a popup.
			(log.info if self.automatic else log.warning)(text)
		elif self.counter:
			log.success(f"SeriesPlugin:\n{_('Renamed timers: %d') % self.counter}")
		self.errors = []
		self.counter = 0
		self.automatic = False


seriesPluginTimer = SeriesPluginTimer()
