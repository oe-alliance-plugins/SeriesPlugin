# SeriesPlugin for Enigma2, (c) 2012 betonme and contributors
# License: GPLv2 or later, see the file LICENSE

from sys import modules

from Components.config import config
from Components.PluginComponent import plugins
from Plugins.Plugin import PluginDescriptor

from . import _

# Only the settings and the menu entries are loaded with this file. The modules of the plugin are imported when they are
# needed. AutoTimer and other plugins import the functions below, keep their names.

NAME = "SeriesPlugin"
SHOWINFO = _("Show series info (SP)")
RENAMESERIES = _("Rename serie(s) (SP)")
CHECKTIMERS = _("Check timer list for series (SP)")


class SeriesPluginControl:
	"""Keeps the menu entries and the regular check of the timers in step with the settings."""

	def __init__(self):
		self.epgMenu = None

	def menus(self):
		settings = config.plugins.seriesplugin
		return (
			(settings.menu_info, PluginDescriptor.WHERE_EVENTINFO, SHOWINFO, info),
			(settings.menu_extensions, PluginDescriptor.WHERE_EXTENSIONSMENU, SHOWINFO, sp_extension),
			(settings.check_timer_list, PluginDescriptor.WHERE_EXTENSIONSMENU, CHECKTIMERS, checkTimers),
			(settings.menu_movie_info, PluginDescriptor.WHERE_MOVIELIST, SHOWINFO, movielist_info),
			(settings.menu_movie_rename, PluginDescriptor.WHERE_MOVIELIST, RENAMESERIES, movielist_rename),
			(settings.menu_channel, PluginDescriptor.WHERE_CHANNEL_CONTEXT_MENU, SHOWINFO, channel)
		)

	def isWanted(self, setting):
		return config.plugins.seriesplugin.enabled.value and setting.value

	def descriptor(self, where, name, function):
		return PluginDescriptor(name=name, description=name, where=where, needsRestart=False, fnc=function)

	def descriptors(self):
		return [self.descriptor(where, name, function) for setting, where, name, function in self.menus() if self.isWanted(setting)]

	def updateMenus(self):
		for setting, where, name, function in self.menus():
			if self.isWanted(setting):
				addSeriesPlugin(where, name, function)
			else:
				removeSeriesPlugin(where, name)
		self.updateEpgMenu()

	def updateEpgMenu(self):
		wanted = self.isWanted(config.plugins.seriesplugin.menu_epg)
		if wanted and self.epgMenu is None:
			from .EPGMenu import EPGMenu  # Not loaded while the entry is disabled.
			self.epgMenu = EPGMenu()
		if self.epgMenu:
			self.epgMenu.enable(wanted)

	def updateTimer(self):
		settings = config.plugins.seriesplugin
		if (settings.enabled.value and settings.autotimer_independent.value) or "Plugins.Extensions.SeriesPlugin.SeriesPluginTimer" in modules:
			from .SeriesPluginTimer import seriesPluginTimer  # Not loaded while the plugin is not used.
			seriesPluginTimer.applySettings()

	def start(self):
		self.updateEpgMenu()
		self.updateTimer()

	def applySettings(self, *args):  # Callback of the settings, also when they are cancelled.
		from .SeriesPlugin import seriesPlugin  # Already loaded by the settings.
		seriesPlugin.reset()
		if config.plugins.seriesplugin.enabled.value:
			seriesPlugin.channels.writeImporters()
		self.updateMenus()
		self.updateTimer()

	def getLog(self):
		from .Logger import log  # Only needed after an error.
		return log

	def call(self, function, *args, **kwargs):
		"""Runs the function when the plugin is enabled. An error must not affect the caller, for example the AutoTimer."""
		result = None
		if config.plugins.seriesplugin.enabled.value:
			try:
				result = function(*args, **kwargs)
			except Exception as err:
				self.getLog().exception("SeriesPlugin:", repr(err))
				result = str(err)
		return result

	def openInfo(self, session, service=None, event=None):
		from .SeriesPluginInfoScreen import SeriesPluginInfoScreen  # Only loaded when it is opened.
		session.open(SeriesPluginInfoScreen, service, event)

	def renameRecordings(self, session, services):
		from .SeriesPluginRenamer import SeriesPluginRenamer  # Only loaded when it is used.
		SeriesPluginRenamer(session, services)

	def renameTimers(self, timers, block=False, restore=False):
		from .SeriesPluginTimer import seriesPluginTimer  # Only loaded when it is used.
		return [seriesPluginTimer.getEpisode(x, block, restore) for x in timers]

	def checkTimerList(self):
		from .SeriesPluginTimer import seriesPluginTimer  # Only loaded when it is used.
		seriesPluginTimer.checkTimerList()

	def bareEpisode(self, *args):
		from .SeriesPluginBare import seriesPluginBare  # Only loaded when it is used.
		return seriesPluginBare.getEpisode(*args)

	def bareResult(self):
		from .SeriesPluginBare import seriesPluginBare  # Only loaded when it is used.
		seriesPluginBare.showResult()


control = SeriesPluginControl()


def start(reason, session=None, **kwargs):
	if reason == 0 and session:
		control.start()


def setup(session, *args, **kwargs):
	from .SeriesPluginConfiguration import SeriesPluginConfiguration  # Only loaded when the settings are opened.
	session.openWithCallback(control.applySettings, SeriesPluginConfiguration)


# Menu entries. Enigma2 compares plugins by their function, so every entry needs its own one.


def info(session, service=None, event=None, *args, **kwargs):
	control.call(control.openInfo, session, service, event)


def sp_extension(session, *args, **kwargs):
	control.call(control.openInfo, session)


def channel(session, service=None, *args, **kwargs):
	control.call(control.openInfo, session, service)


def movielist_info(session, service, *args, **kwargs):
	control.call(control.openInfo, session, service)


def movielist_rename(session, service, services=None, *args, **kwargs):
	services = services or [service]
	control.call(control.renameRecordings, session, services if isinstance(services, list) else [services])


def checkTimers(session, *args, **kwargs):
	control.call(control.checkTimerList)


# Functions for other plugins


def showTimerInfo(session, timer, *args, **kwargs):
	from enigma import eEPGCache  # Only needed here.
	control.call(control.openInfo, session, timer.service_ref, timer.eit and eEPGCache.getInstance().lookupEventId(timer.service_ref.ref, timer.eit))


def renameTimer(timer, *args, **kwargs):  # Used by the AutoTimer, does not block.
	control.call(control.renameTimers, [timer], False, True)


def renameTimers(timers, *args, **kwargs):
	control.call(control.renameTimers, timers)


def getSeasonEpisode4(service_ref, name, begin, end, description, path, returnData=False, *args, **kwargs):  # Blocks until the answer is there.
	return control.call(control.bareEpisode, service_ref, name, begin, description, path, returnData)


def showResult(*args, **kwargs):
	control.call(control.bareResult)


# For compatibility with old plugins


def modifyTimer(timer, *args, **kwargs):
	renameTimer(timer)


def labelTimer(timer, *args, **kwargs):
	renameTimer(timer)


def getSeasonAndEpisode(timer, *args, **kwargs):
	result = control.call(control.renameTimers, [timer], True)
	return result[0] if isinstance(result, list) else result


def getSeasonEpisode(service_ref, name, begin, end, description, path, *args, **kwargs):
	result = getSeasonEpisode4(service_ref, name, begin, end, description, path)
	return result[:3] if isinstance(result, tuple) else result


def addSeriesPlugin(menu, title, fnc=None):
	if title not in [x.name for x in plugins.getPlugins(menu)]:
		plugins.addPlugin(control.descriptor(menu, title, fnc))


def removeSeriesPlugin(menu, title):
	for plugin in [x for x in plugins.getPlugins(menu) if x.name == title]:
		plugins.removePlugin(plugin)


def Plugins(**kwargs):
	return [
		PluginDescriptor(name=f"{NAME} {_('Setup')}", description=_("Find season, episode and title of series"), where=PluginDescriptor.WHERE_PLUGINMENU, needsRestart=False, icon="plugin.png", fnc=setup),
		PluginDescriptor(where=PluginDescriptor.WHERE_SESSIONSTART, needsRestart=False, fnc=start),
		*control.descriptors()
	]
