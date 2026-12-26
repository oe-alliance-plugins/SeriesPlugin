# SeriesPlugin for Enigma2, (c) 2012 betonme and contributors
# License: GPLv2 or later, see the file LICENSE

from os.path import join
from threading import Thread
from twisted.internet import reactor

from enigma import BT_KEEP_ASPECT_RATIO, BT_SCALE, RT_HALIGN_LEFT, RT_VALIGN_CENTER, eListboxPythonMultiContent, gFont

from skin import parseFont

from Components.ActionMap import HelpableActionMap
from Components.Button import Button
from Components.config import config
from Components.MenuList import MenuList
from Screens.ChoiceBox import ChoiceBox
from Screens.HelpMenu import HelpableScreen
from Screens.MessageBox import MessageBox
from Screens.Screen import Screen
from Tools.BoundFunction import boundFunction
from Tools.LoadPixmap import LoadPixmap

from . import PLUGINPATH, _
from .Logger import log
from .SerienServer import ServerError
from .SeriesPlugin import seriesPlugin


class MatchList(MenuList):
	"""Rows with icon, channel of the receiver and channels of the server. The columns are attributes of the widget."""

	COLUMNS = {"itemHeight": 1, "iconPosX": 0, "iconPosY": 1, "iconSize": 1, "colWidthStb": 0, "colWidthWeb": 0, "margin": 0}  # 0 = horizontal, 1 = vertical

	def __init__(self):
		MenuList.__init__(self, [], enableWrapAround=True, content=eListboxPythonMultiContent)
		self.itemHeight = 30
		self.iconPosX = 8
		self.iconPosY = 8
		self.iconSize = 16
		self.colWidthStb = 300
		self.colWidthWeb = 250
		self.margin = 5
		self.icons = [LoadPixmap(join(PLUGINPATH, "Images", f"{x}.png")) for x in ("minus", "plus")]
		self.l.setBuildFunc(self.buildEntry)
		self.l.setFont(0, gFont("Regular", 20))
		self.l.setItemHeight(self.itemHeight)

	def applySkin(self, desktop, parent):
		attributes = []
		scale = getattr(parent, "scale", ((1, 1), (1, 1)))
		for name, value in self.skinAttributes or []:
			if name == "font":
				self.l.setFont(0, parseFont(value, scale))
			elif name in self.COLUMNS:
				factor, divisor = scale[self.COLUMNS[name]]
				setattr(self, name, int(value) * factor // divisor)
			else:
				attributes.append((name, value))
		self.l.setItemHeight(self.itemHeight)
		self.skinAttributes = attributes
		return MenuList.applySkin(self, desktop, parent)

	def buildEntry(self, name, web, reference):
		position = self.margin + self.iconPosX
		entry = [None, (eListboxPythonMultiContent.TYPE_PIXMAP_ALPHABLEND, position, self.iconPosY, self.iconSize, self.iconSize, self.icons[1 if web else 0], None, None, BT_SCALE | BT_KEEP_ASPECT_RATIO)]
		position += self.iconSize + self.margin
		entry.append((eListboxPythonMultiContent.TYPE_TEXT, position, 0, self.colWidthStb, self.itemHeight, 0, RT_HALIGN_LEFT | RT_VALIGN_CENTER, name))
		position += self.colWidthStb + self.margin
		entry.append((eListboxPythonMultiContent.TYPE_TEXT, position, 0, self.colWidthWeb, self.itemHeight, 0, RT_HALIGN_LEFT | RT_VALIGN_CENTER, " / ".join(web)))
		return entry


class ChannelEditor(Screen, HelpableScreen):
	"""Assigns the channels of the receiver to the channels of the SerienServer.

	For skinners: "list" with the additional attributes itemHeight, iconPosX, iconPosY, iconSize, colWidthStb, colWidthWeb
	and margin, "key_red" to "key_blue"."""

	# Old names of the attributes: OpenViX does not know the new ones.
	skin = """
	<screen name="SeriesPluginChannelEditor" position="center,center" size="1100,600" resolution="1280,720">
		<widget name="list" position="10,10" size="1080,520" font="Regular;20" itemHeight="40" iconPosX="8" iconPosY="12" iconSize="16" colWidthStb="400" colWidthWeb="600" margin="8" scrollbarMode="showOnDemand" />
		<widget name="key_red" position="10,550" size="200,40" font="Regular;20" valign="center" halign="center" backgroundColor="#009f1313" foregroundColor="#00ffffff" />
		<widget name="key_green" position="220,550" size="200,40" font="Regular;20" valign="center" halign="center" backgroundColor="#001f771f" foregroundColor="#00ffffff" />
		<widget name="key_yellow" position="430,550" size="200,40" font="Regular;20" valign="center" halign="center" backgroundColor="#00a08500" foregroundColor="#00ffffff" />
		<widget name="key_blue" position="640,550" size="200,40" font="Regular;20" valign="center" halign="center" backgroundColor="#0018188b" foregroundColor="#00ffffff" />
	</screen>"""

	def __init__(self, session):
		Screen.__init__(self, session)
		HelpableScreen.__init__(self)
		self.skinName = ["SeriesPluginChannelEditor"]
		self["key_red"] = Button(_("Cancel"))
		self["key_green"] = Button(_("Save"))
		self["key_yellow"] = Button(_("Auto match"))
		self["key_blue"] = Button(_("Remove"))
		self["list"] = MatchList()
		self["actions"] = HelpableActionMap(self, ["SetupActions", "ColorActions"], {
			"ok": (self.keyAdd, _("Select the channel of the SerienServer")),
			"cancel": (self.keyCancel, _("Cancel and close")),
			"deleteForward": (self.keyReset, _("Reset channels")),
			"red": (self.keyCancel, _("Cancel and close")),
			"green": (self.keySave, _("Save and close")),
			"yellow": (self.keyMatch, _("Auto match")),
			"blue": (self.keyRemove, _("Remove channel"))
		}, -2)
		self["bouquetActions"] = HelpableActionMap(self, ["ChannelSelectBaseActions"], {
			"nextBouquet": (boundFunction(self.changeBouquet, 1), _("Next bouquet")),
			"prevBouquet": (boundFunction(self.changeBouquet, -1), _("Previous bouquet"))
		}, -1)
		seriesPlugin.channels.load()
		self.assigned = {x: (name, web[:]) for x, (name, web) in seriesPlugin.channels.assigned.items()}  # A copy, only saved with green.
		self.changed = False
		self.bouquet = config.plugins.seriesplugin.bouquet_main.value
		self.receiverChannels = []
		self.webChannels = []
		self.error = ""
		self.opened = True
		self.onLayoutFinish.append(self.start)
		self.onClose.append(self.closed)

	def closed(self):
		self.opened = False

	def start(self):
		self.readBouquet()
		self.setTitle(_("Load Web channels for bouquet %s") % self.bouquet)
		Thread(target=self.loadWebChannels, name="SeriesPluginChannels", daemon=True).start()

	def loadWebChannels(self):  # In the thread.
		try:
			result = (seriesPlugin.server.getWebChannels(), "")
		except ServerError as err:
			result = ([], str(err))
		reactor.callFromThread(self.webChannelsLoaded, *result)

	def webChannelsLoaded(self, webChannels, error):
		if getattr(self, "opened", False):  # The attributes are removed when the screen is closed.
			self.webChannels = webChannels
			self.error = "" if webChannels else error or _("Problem during loading Webchannels")
			self.updateTitle()
			if self.error:
				self.session.open(MessageBox, self.error, MessageBox.TYPE_ERROR)
			elif not self.assigned:
				self.session.open(MessageBox, _("If You are using SD and HD channels in parallel, You have to match both channels separately!"), MessageBox.TYPE_INFO)

	def updateTitle(self):
		self.setTitle(f"{_('Channel Editor')}: {self.bouquet or _('All bouquets')}")

	def readBouquet(self):
		self.receiverChannels = seriesPlugin.channels.getReceiverChannels(self.bouquet)
		self.updateList()

	def updateList(self):
		index = self["list"].getSelectedIndex()
		self["list"].setList([(name, tuple(self.assigned.get(reference, ("", []))[1]), reference) for name, reference in self.receiverChannels])
		self["list"].moveToIndex(index if index < len(self.receiverChannels) else 0)

	def changeBouquet(self, direction):
		bouquets = [name for reference, name in seriesPlugin.channels.getBouquets()]
		if bouquets:
			if self.bouquet in bouquets:
				self.bouquet = bouquets[(bouquets.index(self.bouquet) + direction) % len(bouquets)]
			else:
				self.bouquet = bouquets[0 if direction > 0 else -1]
			self.readBouquet()
			self["list"].moveToIndex(0)
			self.updateTitle()

	# Assignment

	def keyMatch(self):
		if self.webChannels or self.error:  # Otherwise they are still being loaded.
			self.matchChannels()

	def matchChannels(self):
		counter = 0
		findMatch = seriesPlugin.channels.getMatcher(self.webChannels)
		for name, reference in self.receiverChannels:
			web = None if reference in self.assigned else findMatch(name)
			if web:
				log.debug("Channel match:", name, web)
				self.assigned[reference] = (name, [web])
				self.changed = True
				counter += 1
		self.updateList()
		self.session.open(MessageBox, self.error or _("Assigned channels: %d") % counter, MessageBox.TYPE_ERROR if self.error else MessageBox.TYPE_INFO, 5)

	def keyAdd(self):
		current = self["list"].getCurrent()
		if current and self.webChannels:
			name, web, reference = current
			names = self.webChannels
			selection = names.index(web[0]) if web and web[0] in names else 0
			self.session.openWithCallback(boundFunction(self.channelSelected, name, reference), ChoiceBox, title=_("Add Web Channel"), list=[(x, x) for x in names], selection=selection)

	def channelSelected(self, name, reference, answer=None):
		if answer:
			web = self.assigned.get(reference, ("", []))[1]
			if not web:
				self.assign(name, reference, [answer[1]])
			elif answer[1] not in web:
				self.session.openWithCallback(boundFunction(self.addOrReplace, name, reference, answer[1]), MessageBox, _("Add channel (Yes) or replace it (No)"), MessageBox.TYPE_YESNO, default=False)

	def addOrReplace(self, name, reference, web, answer):
		self.assign(name, reference, [*self.assigned[reference][1], web] if answer else [web])

	def assign(self, name, reference, web):
		self.assigned[reference] = (name, web)
		self.changed = True
		self.updateList()

	def keyRemove(self):
		current = self["list"].getCurrent()
		if current and current[2] in self.assigned:
			self.session.openWithCallback(boundFunction(self.removeConfirmed, current[2]), MessageBox, _("Remove '%s'?") % current[0], MessageBox.TYPE_YESNO, default=False)

	def removeConfirmed(self, reference, answer):
		if answer:
			del self.assigned[reference]
			self.changed = True
			self.updateList()

	def keyReset(self):
		self.session.openWithCallback(self.resetConfirmed, MessageBox, _("Reset channel list?"), MessageBox.TYPE_YESNO, default=False)

	def resetConfirmed(self, answer):
		if answer:
			self.changed = self.changed or bool(self.assigned)
			self.assigned = {}
			self.updateList()

	def keySave(self):
		if self.changed:
			seriesPlugin.channels.save(self.assigned)
		self.close()

	def keyCancel(self):
		if self.changed:
			self.session.openWithCallback(self.cancelConfirmed, MessageBox, _("Really close without saving settings?"), MessageBox.TYPE_YESNO, default=False)
		else:
			self.close()

	def cancelConfirmed(self, answer):
		if answer:
			self.close()
