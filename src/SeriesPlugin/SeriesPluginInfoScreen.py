# SeriesPlugin for Enigma2, (c) 2012 betonme and contributors
# License: GPLv2 or later, see the file LICENSE

from os.path import exists, join
from time import localtime, strftime

from enigma import eEPGCache, eServiceEvent, eServiceReference

from Components.ActionMap import HelpableActionMap
from Components.Button import Button
from Components.Label import Label
from Components.Pixmap import Pixmap
from Components.ScrollLabel import ScrollLabel
from Components.UsageConfig import preferredTimerPath
from RecordTimer import AFTEREVENT, RecordTimerEntry, parseEvent
from Screens.HelpMenu import HelpableScreen
from Screens.MessageBox import MessageBox
from Screens.Screen import Screen
from Screens.TimerEdit import TimerSanityConflict
from Screens.TimerEntry import TimerEntry
from Screens.VirtualKeyBoard import VirtualKeyBoard
from ServiceReference import ServiceReference
from Tools.BoundFunction import boundFunction
from Tools.LoadPixmap import LoadPixmap

from . import PLUGINPATH, _
from .SeriesPlugin import seriesPlugin
from .SeriesPluginRenamer import Recording


class SeriesPluginInfoScreen(Screen, HelpableScreen):
	"""Season, episode and title of an event or a recording.

	For skinners: "logo" (source of the data), "event_title", "event_episode" (state or result), "event_description",
	"datetime", "duration", "channel" and "key_red" to "key_blue". "cover" and "state" are not used."""

	# Old names of the attributes: OpenViX does not know the new ones.
	skin = """
	<screen name="SeriesPluginInfoScreen" position="center,center" size="1100,600" resolution="1280,720">
		<widget name="event_title" position="20,14" size="740,70" font="Regular;26" valign="center" />
		<eLabel position="772,18" size="316,60" backgroundColor="#00e0e0e0" />
		<widget name="logo" position="780,24" size="300,48" alphatest="blend" scale="1" zPosition="1" />
		<eLabel position="20,92" size="1060,1" backgroundColor="#00666666" />
		<widget name="event_episode" position="20,104" size="1060,130" font="Regular;22" foregroundColor="#00ffc000" />
		<widget name="event_description" position="20,246" size="1060,240" font="Regular;20" />
		<eLabel position="20,496" size="1060,1" backgroundColor="#00666666" />
		<widget name="datetime" position="20,504" size="300,30" font="Regular;20" valign="center" />
		<widget name="duration" position="340,504" size="200,30" font="Regular;20" valign="center" />
		<widget name="channel" position="560,504" size="520,30" font="Regular;20" valign="center" halign="right" noWrap="1" />
		<widget name="key_red" position="20,548" size="200,40" font="Regular;20" valign="center" halign="center" backgroundColor="#009f1313" foregroundColor="#00ffffff" />
		<widget name="key_green" position="230,548" size="200,40" font="Regular;20" valign="center" halign="center" backgroundColor="#001f771f" foregroundColor="#00ffffff" />
		<widget name="key_yellow" position="440,548" size="200,40" font="Regular;20" valign="center" halign="center" backgroundColor="#00a08500" foregroundColor="#00ffffff" />
	</screen>"""

	def __init__(self, session, service=None, event=None):
		Screen.__init__(self, session)
		HelpableScreen.__init__(self)
		self.skinName = ["SeriesPluginInfoScreen"]
		self.setTitle(_("SeriesPlugin Info"))
		self.event = event if isinstance(event, eServiceEvent) else None
		self.name = ""
		self.data = None
		self.recording = None
		self.lookup = (0, None)
		self.newTimer = None
		self.opened = True
		self.service = self.getService(service)
		for name in ("logo", "cover", "state"):
			self[name] = Pixmap()
		for name in ("event_title", "event_episode", "datetime", "channel", "duration"):
			self[name] = Label()
		self["event_description"] = ScrollLabel()
		self["key_red"] = Button(_("Close"))
		self["key_green"] = Button("")
		self["key_yellow"] = Button("")
		self["key_blue"] = Button("")  # Only for existing skins.
		self["actions"] = HelpableActionMap(self, ["OkCancelActions", "DirectionActions", "ColorActions"], {
			"cancel": (self.close, _("Close")),
			"ok": (self.close, _("Close")),
			"red": (self.close, _("Close")),
			"green": (self.keyAlias, _("Set the name the SerienServer uses for this series")),
			"yellow": (self.keyAction, _("Record the event or rename the recording")),
			"up": (self["event_description"].pageUp, _("Previous page")),
			"down": (self["event_description"].pageDown, _("Next page"))
		})
		self.onLayoutFinish.append(self.showEvent)
		self.onClose.append(self.closed)

	def closed(self):
		self.opened = False

	def getService(self, service):
		if hasattr(service, "getCurrentSelection"):  # A channel list.
			service = service.getCurrentSelection()
		if isinstance(service, ServiceReference):
			service = service.ref
		elif isinstance(service, str):
			service = eServiceReference(service)
		return service or self.session.nav.getCurrentlyPlayingServiceReference()

	def setButton(self, name, text):
		self[name].setText(text)
		if text:
			self[name].show()
		else:
			self[name].hide()

	def showEvent(self):
		self["key_blue"].hide()
		self.setButton("key_green", "")
		self.setButton("key_yellow", "")
		if self.service and self.service.valid():
			if self.service.getPath().startswith("/") and exists(self.service.getPath()):
				self.recording = Recording(self.service)
				self.event = self.recording.event
				channel = self.recording.getChannel()
				self.showLookup(self.recording.getName(), self.recording.getBegin(), self.recording.getDuration(), channel)
			else:
				if self.event is None:
					self.event = eEPGCache.getInstance().lookupEventTime(self.service, -1)
				if self.event:
					self.showLookup(self.event.getEventName() or "", self.event.getBeginTime(), self.event.getDuration(), self.service)
				else:
					self["channel"].setText(seriesPlugin.channels.getName(self.service))
					self["event_episode"].setText(_("No event information found"))
		else:
			self["event_episode"].setText(_("No valid selection!"))

	def showLookup(self, name, begin, duration, channel):
		self.name = name
		self.lookup = (begin, channel)
		self["event_title"].setText(name)
		texts = [self.event.getShortDescription() or "", self.event.getExtendedDescription() or ""] if self.event else []
		self["event_description"].setText("\n".join([x for x in texts if x and x != name]))
		self["datetime"].setText(strftime("%d.%m.%Y, %H:%M", localtime(begin)))
		self["duration"].setText(_("%d min") % (duration // 60))
		self["channel"].setText(seriesPlugin.channels.getName(channel) if channel else "")
		logo = LoadPixmap(join(PLUGINPATH, "Logos", "Fernsehserien.png" if self.recording else "Wunschliste.png"))
		if logo and self["logo"].instance:
			self["logo"].instance.setPixmap(logo)
		self.getEpisode()

	def getEpisode(self):
		begin, channel = self.lookup
		self.data = None
		self.setButton("key_yellow", "")
		self["event_episode"].setText(_("Retrieving Season, Episode and Title..."))
		seriesPlugin.getEpisode(self.episodeCallback, self.name, begin, channel)

	def episodeCallback(self, data=None):
		if getattr(self, "opened", False):  # The attributes are removed when the screen is closed.
			if isinstance(data, dict):
				self.data = data
				text = _("Season: {rawseason}  Episode: {rawepisode}\n{title}").format(**data)
				if self.recording:
					self.setButton("key_yellow", _("Rename"))
				elif self.event and self.event.getEventId():
					self.setButton("key_yellow", _("Record"))
			else:
				text = str(data) if data else _("No matching episode found")
			self["event_episode"].setText(text)
			self.setButton("key_green", _("Series name"))

	# Other name for the series

	def keyAlias(self):
		if self["key_green"].getText():
			name = seriesPlugin.getSeriesName(self.name)
			self.session.openWithCallback(self.aliasCallback, VirtualKeyBoard, title=_("Name of '%s' at the SerienServer") % name, text=seriesPlugin.aliases.get(name) or name)

	def aliasCallback(self, text=None):
		if text is not None:
			name = seriesPlugin.getSeriesName(self.name)
			seriesPlugin.aliases.set(name, "" if text.strip() == name else text)
			self.getEpisode()

	# Rename or record

	def keyAction(self):
		if self["key_yellow"].getText() and self.data:
			if self.recording:
				self.renameRecording()
			else:
				self.recordEvent()

	def renameRecording(self):
		result = self.recording.rename(self.data)
		if result is True:
			self.setButton("key_yellow", "")
			self.session.open(MessageBox, _("Successfully renamed"), MessageBox.TYPE_INFO)
		else:
			self.session.open(MessageBox, f"{_('Renaming failed')}\n\n{result}", MessageBox.TYPE_ERROR)

	def recordEvent(self):
		eventId = self.event.getEventId()
		reference = self.service.toString()
		present = [x for x in self.session.nav.RecordTimer.timer_list if x.eit == eventId and x.service_ref.ref.toString() == reference]
		if present:
			self.session.openWithCallback(boundFunction(self.removeTimer, present[0]), MessageBox, _("Do you really want to delete %s?") % self.event.getEventName())
		else:
			self.newTimer = RecordTimerEntry(ServiceReference(self.service), *parseEvent(self.event), checkOldTimers=True, dirname=preferredTimerPath())
			self.newTimer.justplay = False
			self.newTimer.name = seriesPlugin.refactor.title(self.newTimer.name, self.data)
			self.newTimer.description = seriesPlugin.refactor.description(self.newTimer.description, self.data)
			self.session.openWithCallback(self.finishedAdd, TimerEntry, self.newTimer)

	def removeTimer(self, timer, answer):
		if answer:
			timer.afterEvent = AFTEREVENT.NONE
			self.session.nav.RecordTimer.removeEntry(timer)

	def finishedAdd(self, answer=None):  # True or (True, timer), depending on the image.
		if isinstance(answer, tuple):
			timer = answer[1] if answer[0] else None
		else:
			timer = self.newTimer if answer else None
		if timer:
			conflicts = self.session.nav.RecordTimer.record(timer)
			if conflicts:
				for conflict in conflicts:
					if conflict.setAutoincreaseEnd(timer):
						self.session.nav.RecordTimer.timeChanged(conflict)
				conflicts = self.session.nav.RecordTimer.record(timer)
				if conflicts:
					self.session.openWithCallback(self.finishedAdd, TimerSanityConflict, conflicts)
