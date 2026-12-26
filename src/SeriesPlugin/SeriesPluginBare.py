# SeriesPlugin for Enigma2, (c) 2012 betonme and contributors
# License: GPLv2 or later, see the file LICENSE

from . import _
from .Logger import log
from .SeriesPlugin import seriesPlugin


class SeriesPluginBare:
	"""Lookup for other plugins that wait for the result."""

	def __init__(self):
		self.errors = []
		self.counter = 0

	def getEpisode(self, service, name, begin, description, path, returnData=False):
		"""Returns (name, description, path, log) and with returnData the data, otherwise the reason as text."""
		log.start()
		data = seriesPlugin.getEpisode(None, name, begin, service, block=True)
		self.counter += 1
		if isinstance(data, dict):
			result = (seriesPlugin.refactor.title(name, data), seriesPlugin.refactor.description(description, data), seriesPlugin.refactor.directory(path, data), log.get())
			if returnData:
				result += (data,)
		else:
			log.get()
			result = str(data)
			self.errors.append(f"{name}: {_('Failed: %s.') % data}")
		return result

	def showResult(self):
		if self.errors:
			log.warning("\n".join(["SeriesPlugin:", _("Finished with errors:"), "", *self.errors]))
		elif self.counter:
			log.success(f"SeriesPlugin:\n{_('Episodes found: %d') % self.counter}")
		self.errors = []
		self.counter = 0


seriesPluginBare = SeriesPluginBare()
