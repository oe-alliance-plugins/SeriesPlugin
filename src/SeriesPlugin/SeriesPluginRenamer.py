# SeriesPlugin for Enigma2, (c) 2012 betonme and contributors
# License: GPLv2 or later, see the file LICENSE

from glob import escape, glob
from os import rename
from os.path import basename, dirname, exists, getmtime, isfile, join, splitext

from enigma import eServiceCenter, iServiceInformation

from Components.config import config
from Screens.MessageBox import MessageBox
from ServiceReference import ServiceReference
from Tools.ASCIItranslit import ASCIItranslit
from Tools.BoundFunction import boundFunction

from . import _
from .Logger import log
from .SeriesPlugin import seriesPlugin


class Recording:
	"""Data of a recording and the renaming of its files."""

	def __init__(self, service):
		self.service = service
		self.path = service.getPath()
		self.info = eServiceCenter.getInstance().info(service)
		self.event = self.info and self.info.getEvent(service)

	def getName(self):
		name = self.event and self.event.getEventName()
		if not name:
			name = (self.service.getName() or (self.info.getName(self.service) if self.info else "") or "").removesuffix(".ts")
		return name

	def getChannel(self):
		return self.info.getInfoString(self.service, iServiceInformation.sServiceref) if self.info else ""

	def getDuration(self):
		return max((self.event.getDuration() if self.event else 0) or (self.info.getLength(self.service) if self.info else 0), 0)

	def getBegin(self):
		begin = self.event and self.event.getBeginTime()
		if not begin:  # The recording starts with the margin, or the file was finished after the margin.
			created = self.info.getInfo(self.service, iServiceInformation.sTimeCreate) if self.info else 0
			if created and created > 0:
				begin = created + config.recording.margin_before.value * 60
			else:
				begin = int(getmtime(self.path)) - config.recording.margin_after.value * 60 - self.getDuration()
		return begin

	def rename(self, data):
		"""Returns True or the error as text."""
		result = True
		try:
			self.rewriteMeta(data)
			if config.plugins.seriesplugin.rename_file.value and seriesPlugin.refactor.getPattern("title"):
				result = self.renameFiles(data)
		except (OSError, UnicodeError) as err:
			log.exception(_("Renaming failed"), self.path, err)
			result = str(err)
		return result

	def rewriteMeta(self, data):  # Lines of the file: service reference, title, description, time, tags ...
		path = f"{self.path}.meta" if self.path.endswith(".ts") else f"{self.path}.ts.meta"
		if exists(path):
			with open(path, encoding="utf-8", errors="surrogateescape") as fd:
				lines = fd.read().split("\n")
		else:
			title = basename(splitext(self.path)[0]) if isfile(self.path) else self.getName()
			lines = ["", title, "", "", ""]
		lines.extend([""] * (3 - len(lines)))
		lines[1] = seriesPlugin.refactor.title(lines[1].rstrip(), data)
		lines[2] = seriesPlugin.refactor.description(lines[2].rstrip(), data)
		with open(path, "w", encoding="utf-8", errors="surrogateescape") as fd:
			fd.write("\n".join(lines))

	def renameFiles(self, data):
		source = splitext(self.path)[0]
		name = seriesPlugin.refactor.title(basename(source), data)
		if config.plugins.seriesplugin.rename_legacy.value:
			name = self.legacyEncode(name)
		target = join(seriesPlugin.refactor.directory(dirname(source), data), name.replace("/", " "))
		result = True
		if target != source:
			files = [x[len(source):] for x in glob(f"{escape(source)}.*")]
			if config.plugins.seriesplugin.rename_existing_files.value:
				while any(exists(f"{target}{x}") for x in files):
					target += "_"
			present = [f"{target}{x}" for x in files if exists(f"{target}{x}")]
			if present:
				result = f"{_('Skipping rename because file already exists')}\n{present[0]}\n\n{_('Can be configured within the setup')}"
			else:
				for extension in files:
					log.debug("Rename", f"{source}{extension}", f"{target}{extension}")
					rename(f"{source}{extension}", f"{target}{extension}")
				self.path = f"{target}{splitext(self.path)[1]}"
		return result

	def legacyEncode(self, text):  # By Bin4ry
		result = ""
		for char in text:
			code = ord(char)
			if code < 33:
				result += " "
			elif code in ASCIItranslit:
				result += ASCIItranslit[code].lower() if char.islower() else ASCIItranslit[code]
			else:
				result += char if char.isascii() else " "
		return result


class SeriesPluginRenamer:
	"""Renames the selected recordings of the movie list."""

	def __init__(self, session, services):
		self.services = [x.ref if isinstance(x, ServiceReference) else x for x in services]
		self.errors = []
		self.counter = 0
		self.remaining = 0
		session.openWithCallback(self.confirm, MessageBox, _("Do You want to start renaming?"), MessageBox.TYPE_YESNO)

	def confirm(self, confirmed):
		if confirmed:
			recordings = [Recording(x) for x in self.services if exists(x.getPath())]
			self.remaining = len(recordings)
			for recording in recordings:
				seriesPlugin.getEpisode(boundFunction(self.renamerCallback, recording), recording.getName(), recording.getBegin(), recording.getChannel(), rename=True)

	def renamerCallback(self, recording, data=None):
		result = recording.rename(data) if isinstance(data, dict) else data or _("No data available")
		if result is True:
			self.counter += 1
		else:
			self.errors.append(f"{recording.getName()}: {_('Failed: %s.') % result}")
		self.remaining -= 1
		if self.remaining == 0:
			if self.errors:
				log.warning("\n".join(["SeriesPlugin:", _("Recordings that could not be renamed: %d") % len(self.errors), "", *self.errors]))
			else:
				log.success(f"SeriesPlugin:\n{_('Renamed recordings: %d') % self.counter}")
