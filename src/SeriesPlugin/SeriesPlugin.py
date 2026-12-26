# SeriesPlugin for Enigma2, (c) 2012 betonme and contributors
# License: GPLv2 or later, see the file LICENSE

from collections import deque
from json import dump, load
from os.path import getmtime
from threading import Lock, Thread
from twisted.internet import reactor

from Components.config import config
from Tools.Directories import SCOPE_CONFIG, resolveFilename

from . import _, __version__
from .Channels import Channels
from .Logger import log
from .Refactor import Refactor
from .SerienServer import SerienServer


class Aliases:
	"""Other names for series: the name in the EPG and the name the SerienServer knows."""

	DEFAULT = {"NCIS": "Navy CIS"}

	def __init__(self):
		self.path = resolveFilename(SCOPE_CONFIG, "seriesplugin_aliases.json")
		self.loaded = None
		self.names = dict(self.DEFAULT)

	def load(self):
		try:
			modified = getmtime(self.path)
			if modified != self.loaded:
				with open(self.path, encoding="utf-8") as fd:
					self.names = {str(x): str(y) for x, y in load(fd).items()}
				self.loaded = modified
		except FileNotFoundError:
			self.loaded = None
			self.names = dict(self.DEFAULT)
		except (AttributeError, OSError, ValueError) as err:
			log.exception(_("The file with the series names could not be read."), self.path, err)
		return self.names

	def get(self, name):
		return {x.casefold(): y for x, y in self.load().items()}.get(name.strip().casefold(), "")

	def set(self, name, alias):
		names = {x: y for x, y in self.load().items() if x.casefold() != name.strip().casefold()}
		if alias.strip():
			names[name.strip()] = alias.strip()
		self.save(names)

	def save(self, names):
		try:
			with open(self.path, "w", encoding="utf-8") as fd:
				dump(names, fd, ensure_ascii=False, indent="\t", sort_keys=True)
			self.loaded = None
		except OSError as err:
			log.exception(_("The file could not be written."), self.path, err)


class Lookup:
	"""One episode to look up. With a result the server is not asked."""

	def __init__(self, callback, name, begin, service):
		self.callback = callback
		self.name = name
		self.begin = begin
		self.service = service
		self.names = []
		self.webChannels = []
		self.result = None


class SeriesPlugin:
	"""Looks up episodes one after the other in a thread. The callbacks run in the main thread."""

	MIN_NAME_LENGTH = 4  # Do not search for "The" or "Das".

	def __init__(self):
		log.debug("SeriesPlugin", __version__)
		self.lock = Lock()
		self.queue = deque()
		self.running = False
		self.pending = 0
		self.server = SerienServer()
		self.channels = Channels()
		self.aliases = Aliases()
		self.refactor = Refactor()

	def reset(self):  # After a change of the settings.
		log.reinit()
		self.server.reset()
		self.channels.load()
		self.refactor = Refactor()

	def getEpisode(self, callback, name, begin, service, block=False, rename=False):
		"""The callback gets a dict with the episode or the reason of the failure as text. With block the result is returned."""
		lookup = Lookup(callback, name, begin, service)
		self.prepare(lookup, rename)
		result = None
		if block:
			result = self.lookup(lookup)
			self.count()
			if callback:
				callback(result)
		else:
			with self.lock:
				self.pending += 1
				self.queue.append(lookup)
				if not self.running:
					self.running = True
					Thread(target=self.run, name="SeriesPlugin", daemon=True).start()
		return result

	def isIdle(self):
		return self.pending == 0

	def run(self):  # In the thread.
		while True:
			with self.lock:
				if not self.queue:
					self.running = False
					break
				lookup = self.queue.popleft()
			reactor.callFromThread(self.finished, lookup, self.lookup(lookup))

	def finished(self, lookup, result):
		with self.lock:
			self.pending -= 1
		self.count()
		if lookup.callback:
			try:
				lookup.callback(result)
			except Exception as err:  # An error with one timer or recording must not stop the others.
				log.exception("Callback failed:", lookup.name, repr(err))

	def count(self):
		config.plugins.seriesplugin.lookup_counter.value += 1
		config.plugins.seriesplugin.lookup_counter.save()

	def prepare(self, lookup, rename):  # In the main thread, it asks Enigma2 for the channel and the recordings.
		try:
			lookup.result = self.precheck(lookup, rename)
			if lookup.result is None:
				lookup.names = self.getNames(lookup.name)
				lookup.webChannels = self.channels.getWebChannels(lookup.service)
				if not lookup.webChannels:
					lookup.result = f"{_('No matching channel found.')}\n{self.channels.getName(lookup.service)} ({lookup.service})\n\n{_('Please open the Channel Editor and add the channel manually.')}"
		except Exception as err:  # The caller waits for an answer.
			lookup.result = self.failed(lookup, err)

	def failed(self, lookup, err):
		log.exception("Lookup failed:", lookup.name, repr(err))
		return str(err) or repr(err)

	def lookup(self, lookup):  # Usually in the thread.
		result = lookup.result
		try:
			if result is None:
				result = self.refactor.normalize(self.server.getEpisode(lookup.names, lookup.webChannels, lookup.begin, self.channels.reference(lookup.service)))
		except Exception as err:  # The caller waits for an answer.
			result = self.failed(lookup, err)
		log.info("Lookup:", lookup.name, lookup.begin, lookup.service, result)
		return result

	def precheck(self, lookup, rename):
		"""Returns the reason why this lookup is skipped or None."""
		result = None
		hint = _("Can be configured within the setup")
		if not lookup.name:
			result = _("Skipping lookup because no show name is specified")
		elif not lookup.begin:
			result = _("Skipping lookup because no begin timestamp is specified")
		elif not lookup.service:
			result = _("Skipping lookup because no channel is specified")
		elif config.plugins.seriesplugin.skip_during_records.value and self.isRecording():
			result = f"{_('Skip check during running records')}\n\n{hint}"
		elif config.plugins.seriesplugin.skip_pattern_match.value and not rename and self.refactor.matchSeries(lookup.name):
			result = f"{_('Skip check because of pattern match')}\n{lookup.name}\n\n{hint}"
		elif not self.channels.assigned:
			result = f"{_('Channels are not matched')}\n\n{_('Please open the channel editor (setup) and match them')}"
		return result

	def isRecording(self):
		import NavigationInstance  # The instance is replaced at runtime.
		return bool(NavigationInstance.instance and NavigationInstance.instance.RecordTimer.isRecording())

	def getSeriesName(self, name):  # Without the episode when the name already contains it.
		found = self.refactor.matchSeries(name)
		return (found.groupdict().get("name") or name if found else name).strip(" -")

	def getNames(self, name):
		"""The names to search for: the alias, the name and, as configured, the name without its last words."""
		name = self.getSeriesName(name)
		names = [self.aliases.get(name), name]
		for depth in range(config.plugins.seriesplugin.search_depths.value):
			name = name.rpartition("-" if depth == 0 and "-" in name else " ")[0].strip(" -:")
			if len(name) >= self.MIN_NAME_LENGTH:
				names.append(name)
		return list(dict.fromkeys([x for x in names if x]))


seriesPlugin = SeriesPlugin()
