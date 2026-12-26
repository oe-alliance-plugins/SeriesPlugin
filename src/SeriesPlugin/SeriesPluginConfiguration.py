# SeriesPlugin for Enigma2, (c) 2012 betonme and contributors
# License: GPLv2 or later, see the file LICENSE

from json import load
from os.path import isdir, join

from Components.ActionMap import HelpableActionMap
from Components.config import ConfigBoolean, ConfigSelection, ConfigText, NoSave, config
from Components.Sources.StaticText import StaticText
from Screens.ChoiceBox import ChoiceBox
from Screens.Setup import Setup

from . import PLUGINPATH, PluginLanguageDomain, _
from .Logger import log
from .SeriesPlugin import seriesPlugin


class Section(ConfigBoolean):
	"""A heading that opens and closes its section. It has no value to show or to save."""

	COLOR = "\\c00ffc83d"

	def __init__(self):
		ConfigBoolean.__init__(self, default=False, descriptions={False: "", True: ""}, graphic=False)

	def isChanged(self):
		return False

	def getMulti(self, selected):  # Images without the type "header" draw no value and use the font of the entries.
		return ("header", "")

	def getLabel(self, text):  # Many fonts have no arrows.
		return f"{self.COLOR}{'–' if self.value else '+'}  {text}"


class SeriesPluginConfiguration(Setup):
	def __init__(self, session):
		self.sections = {}
		self.allSettings = []  # All settings, also those of the closed sections.
		self.selections = {}  # Settings that are stored as text but have choices here.
		for name, path in (("pattern_title", config.plugins.seriesplugin.pattern_file.value), ("pattern_description", config.plugins.seriesplugin.pattern_file.value), ("pattern_directory", config.plugins.seriesplugin.pattern_file_directories.value)):
			self.addSelection(name, self.readPatterns(path, "seriesplugin_pattern_directories.json" if name == "pattern_directory" else "seriesplugin_patterns.json"))
		self.addSelection("bouquet_main", [("", _("All bouquets"))] + [(name, name) for reference, name in seriesPlugin.channels.getBouquets()])
		# The language domain without a keyword: updatepot.sh searches the sources for its assignment.
		Setup.__init__(self, session, "SeriesPlugin", "Extensions/SeriesPlugin", PluginLanguageDomain)
		self["key_yellow"] = StaticText(_("Channels"))
		self["key_blue"] = StaticText(_("More"))
		self["key_info"] = StaticText(_("INFO"))
		self["seriesPluginActions"] = HelpableActionMap(self, ["ColorActions"], {
			"yellow": (self.openChannelEditor, _("Assign the channels to the channels of the SerienServer")),
			"blue": (self.openMore, _("Series names, log file and information"))
		}, prio=0, description="SeriesPlugin")
		# Behind the text fields (prio 1): there the key switches between insert and overwrite.
		self["infoActions"] = HelpableActionMap(self, ["InfoActions"], {
			"info": (self.openAbout, _("About SeriesPlugin"))
		}, prio=2, description="SeriesPlugin")

	def readPatterns(self, path, fallback):
		patterns = []
		for name in (path, join(PLUGINPATH, fallback)):
			try:
				with open(name, encoding="utf-8") as fd:
					patterns = [(str(x[0]), _("Disabled") if x[0] == "Off" else str(x[1])) for x in load(fd)[1]]
				break
			except FileNotFoundError:
				log.info("Pattern file not found:", name)
			except (IndexError, KeyError, OSError, TypeError, ValueError) as err:
				log.exception(f"{_('Your pattern file is corrupt')}\n{name}\n\n{err}")
		return patterns

	def addSelection(self, name, choices):
		value = getattr(config.plugins.seriesplugin, name).value
		if value == "Disabled":
			value = "Off"
		if value not in [x[0] for x in choices]:  # Keep a pattern or a bouquet that is not in the list.
			choices = [*choices, (value, value)]
		self.selections[name] = NoSave(ConfigSelection(choices=choices, default=value))

	def createSetup(self):
		settings = config.plugins.seriesplugin
		items = [(_("Enable SeriesPlugin"), settings.enabled, _("Find season, episode and title of series for timers and recordings."))]
		if settings.enabled.value:
			items.extend([
				(_("Names"),),
				(_("Record title episode pattern"), self.selections["pattern_title"], _("New name of timers and recordings. Org is the original name, Series the name at the SerienServer, Raw the number as the SerienServer sends it.")),
				(_("Record description episode pattern"), self.selections["pattern_description"], _("New description of timers and recordings.")),
				(_("Record directory pattern"), self.selections["pattern_directory"], _("Directory for the recording, it is created when it does not exist. Original is the directory of the timer or the recording.")),
				(_("Main bouquet for channel editor"), self.selections["bouquet_main"], _("The channel editor starts with the channels of this bouquet."))
			])
		current = self["config"].getCurrent()
		Setup.createSetup(self, prependItems=items, appendItems=self.foreignItems() if settings.enabled.value else None)
		self.allSettings = [x if len(x) > 1 else self.getSection(x[0]) for x in self.list]
		self.showSections(current)

	def getSection(self, text):
		section = self.sections.setdefault(text, NoSave(Section()))
		return (section.getLabel(text), section, _("Press OK to open or close this section."))

	def showSections(self, current):
		"""Shows the headings and the settings of the open sections, the cursor stays on its setting."""
		items = []
		visible = True
		for item in self.allSettings:
			if isinstance(item[1], Section):
				visible = item[1].value
				items.append(item)
			elif visible:
				items.append(item)
		self["config"].list = items
		if current:
			self["config"].setCurrentIndex(next((x for x, item in enumerate(items) if item[1] is current[1]), 0))

	def showAll(self):  # Enigma2 only saves and resets the settings in the list.
		self["config"].list = self.allSettings

	def saveAll(self):
		self.showAll()
		return Setup.saveAll(self)

	def closeConfigList(self, closeParameters=()):
		if any(x[1].isChanged() for x in self.allSettings):
			self.showAll()
		Setup.closeConfigList(self, closeParameters)

	def cancelConfirm(self, result):
		if not result:
			self.showSections(self["config"].getCurrent())
		Setup.cancelConfirm(self, result)

	def importerItems(self):
		settings = config.plugins.seriesplugin
		return [(text, setting, _("Provide the programme of Wunschliste as source for the EPG import.")) for directory, setting, text in (
			("epgimport", settings.epgimport, _("Enable support for EPGImport")),
			("xmltvimport", settings.xmltvimport, _("Enable support for XMLTVImport")),
			("crossepg", settings.crossepg, _("Enable support for crossepg"))
		) if isdir(join("/etc", directory))]

	def foreignItems(self):
		"""The EPG importers and settings of the AutoTimer plugin and of the receiver that belong to the topic."""
		items = self.importerItems()
		if items:
			items.insert(0, (_("EPG import"),))
		items += [
			(_("Settings of the receiver"),),
			(_("Composition of the recording filenames"), config.recording.filename_composition, _("This is a setting of the receiver."))
		]
		foreign = config.recording.dict()
		if "debug" in foreign:
			items.append((_("Enable recording debug (Timer log)"), foreign["debug"], _("This is a setting of the receiver.")))
		autoTimer = config.plugins.dict().get("autotimer")
		if autoTimer:
			settings = autoTimer.dict()
			items.append(("AutoTimer",))
			items.extend([(text, settings[name], _("This is a setting of the AutoTimer plugin.")) for name, text in (
				("autopoll", _("Poll automatically")),
				("delay", _("Startup delay (in min)")),
				("interval", _("Poll Interval (in h)")),
				("timeout", _("Timeout (in min)")),
				("log_shell", _("Send debug messages to shell")),
				("log_write", _("Write debug messages into file")),
				("log_file", _("Location and name of log file"))
			) if name in settings])
		return items

	def keySave(self):
		for name, selection in self.selections.items():
			setting = getattr(config.plugins.seriesplugin, name)
			setting.value = selection.value
			setting.save()
		for importer in seriesPlugin.channels.IMPORTERS:
			if not isdir(join("/etc", importer)):  # The importer has been removed.
				getattr(config.plugins.seriesplugin, importer).value = False
				getattr(config.plugins.seriesplugin, importer).save()
		Setup.keySave(self)

	def openChannelEditor(self):
		from .ChannelEditor import ChannelEditor  # Only loaded when it is opened.
		self.session.open(ChannelEditor)

	def openMore(self):
		self.session.openWithCallback(self.moreCallback, ChoiceBox, title="SeriesPlugin", list=[
			(_("Series names"), self.openAliases),
			(_("Show Log"), self.openLog),
			(_("About SeriesPlugin"), self.openAbout)
		])

	def moreCallback(self, answer=None):
		if answer:
			answer[1]()

	def openAliases(self):
		self.session.open(SeriesPluginAliases)

	def openLog(self):
		from .ShowLogScreen import ShowLogScreen  # Only loaded when it is opened.
		self.session.open(ShowLogScreen, config.plugins.seriesplugin.log_file.value)

	def openAbout(self):
		from .SeriesPluginAbout import SeriesPluginAbout  # Only loaded when it is opened.
		self.session.open(SeriesPluginAbout)


class SeriesPluginAliases(Setup):
	"""The names of series that differ between the EPG and the SerienServer."""

	def __init__(self, session):
		self.aliases = {name: NoSave(ConfigText(default=alias, fixed_size=False)) for name, alias in sorted(seriesPlugin.aliases.load().items())}
		self.newName = NoSave(ConfigText(default="", fixed_size=False))
		self.newAlias = NoSave(ConfigText(default="", fixed_size=False))
		Setup.__init__(self, session, "SeriesPluginAliases", "Extensions/SeriesPlugin", PluginLanguageDomain)

	def createSetup(self):
		items = [
			(_("New entry"),),
			(_("Name in the EPG"), self.newName, _("Name of the series as the channel sends it.")),
			(_("Name at the SerienServer"), self.newAlias, _("Name of the series at Wunschliste and Fernsehserien."))
		]
		if self.aliases:
			items.append((_("Series names"),))
			items.extend([(name, alias, _("The series is searched with this name first. Clear the text to remove the entry.")) for name, alias in self.aliases.items()])
		Setup.createSetup(self, appendItems=items)

	def keySave(self):
		names = {x: y.value.strip() for x, y in self.aliases.items()}
		names[self.newName.value.strip()] = self.newAlias.value.strip()
		seriesPlugin.aliases.save({x: y for x, y in names.items() if x and y})
		Setup.keySave(self)
