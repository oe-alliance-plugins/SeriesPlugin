# SeriesPlugin for Enigma2, (c) 2012 betonme and contributors
# License: GPLv2 or later, see the file LICENSE

from os.path import join
from threading import Thread
from twisted.internet import reactor

from Components.ActionMap import ActionMap
from Components.config import config
from Components.Label import Label
from Components.Sources.StaticText import StaticText
from Screens.Screen import Screen

from . import PLUGINPATH, _, __version__
from .SerienServer import ServerError
from .SeriesPlugin import seriesPlugin


class SeriesPluginAbout(Screen):
	"""Version, state of the server and origin. For skinners: "title", "usage", "status", "credits" and "key_red"."""

	AUTHOR = "betonme"
	LICENSE = "GPLv2 or later"
	SOURCE = "github.com/oe-alliance-plugins/SeriesPlugin"
	SERVER = "www.serienserver.de"

	# Old names of the attributes: OpenViX does not know the new ones.
	skin = f"""
	<screen name="SeriesPluginAbout" position="center,center" size="900,500" resolution="1280,720">
		<ePixmap pixmap="{join(PLUGINPATH, "plugin.png")}" position="20,20" size="100,40" alphatest="blend" scale="1" />
		<widget name="title" position="140,10" size="740,60" font="Regular;22" valign="center" />
		<widget name="usage" position="20,86" size="860,112" font="Regular;20" />
		<widget name="status" position="20,212" size="860,112" font="Regular;20" />
		<widget name="credits" position="20,338" size="860,84" font="Regular;20" />
		<widget source="key_red" render="Label" position="10,450" size="180,40" font="Regular;20" valign="center" halign="center" backgroundColor="#009f1313" foregroundColor="#00ffffff" />
	</screen>"""

	def __init__(self, session):
		Screen.__init__(self, session)
		self.skinName = "SeriesPluginAbout"
		self.setTitle(_("About SeriesPlugin"))
		self["title"] = Label(f"SeriesPlugin {__version__}\n{_('Find season, episode and title of series')}")
		self["usage"] = Label("\n".join((
			_("AutoTimer: switch on the labeling with season and episode in the timer."),
			_("Recordings: movie list, menu key, 'Rename serie(s)'."),
			_("Show the episode: event information, channel list, movie list.")
		)))
		self["status"] = Label(self.statusText(_("Checking ...")))
		self["credits"] = Label("\n".join((
			_("Author: %s and contributors") % self.AUTHOR,
			_("License: %s") % self.LICENSE,
			_("Source code: %s") % self.SOURCE
		)))
		self["key_red"] = StaticText(_("Close"))
		self["actions"] = ActionMap(["OkCancelActions", "ColorActions"], {
			"ok": self.close,
			"cancel": self.close,
			"red": self.close
		})
		self.opened = True
		self.onLayoutFinish.append(self.checkServer)
		self.onClose.append(self.closed)

	def closed(self):
		self.opened = False

	def statusText(self, server):
		return "\n".join((
			_("Server: %s") % f"{self.SERVER} (Wunschliste, Fernsehserien)",
			_("State of the server: %s") % server,
			_("Assigned channels: %d") % len(seriesPlugin.channels.assigned),
			_("Lookups: %d") % config.plugins.seriesplugin.lookup_counter.value
		))

	def checkServer(self):
		Thread(target=self.askServer, name="SeriesPluginAbout", daemon=True).start()

	def askServer(self):  # In the thread.
		try:
			text = _("reachable, %d channels") % len(seriesPlugin.server.getWebChannels())
		except ServerError as err:
			text = str(err)
		reactor.callFromThread(self.showServer, text)

	def showServer(self, text):
		if getattr(self, "opened", False):  # The attributes are removed when the screen is closed.
			self["status"].setText(self.statusText(text))
