# SeriesPlugin for Enigma2, (c) 2012 betonme and contributors
# License: GPLv2 or later, see the file LICENSE

from html import unescape
from os.path import getmtime, isdir, join
from re import findall, sub
from xml.etree.ElementTree import Comment, Element, ElementTree, ParseError, SubElement, indent, parse

from enigma import eServiceCenter, eServiceReference

from Components.config import config
from ServiceReference import ServiceReference
from Tools.Alternatives import getAlternativeChannels

from . import _, __version__
from .Logger import log


class Channels:
	"""The assignment of the channels of the receiver to the channels of the SerienServer."""

	IMPORTERS = ("epgimport", "xmltvimport", "crossepg")  # Name of the setting and of the directory in /etc.
	DIGITS = {"0": "null", "1": "eins", "2": "zwei", "3": "drei", "4": "vier", "5": "fuenf", "6": "sechs", "7": "sieben", "8": "acht", "9": "neun"}
	LETTERS = {"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss", "+": " plus ", "&": " and "}
	NAMES = {"ard": ("das", "erste"), "natgeo": ("national", "geographic"), "natgeowild": ("national", "geographic", "wild"), "radiobremen": ("rb",), "rtlii": ("rtl", "zwei")}
	SPELLINGS = {"ii": "zwei", "iii": "drei", "premieren": "premiere"}  # Different spellings of the same word.
	QUALITY = {"4k", "fhd", "hd", "hevc", "raw", "sd", "uhd"}
	OPTIONAL = {"channel", "fernsehen", "neu", "television", "the", "tv"}  # Words that are often missing in one of the names.
	COUNTRIES = {"austria", "deutschland", "germany", "oesterreich", "schweiz"}
	REGIONAL = {"br", "mdr", "ndr", "orfzwei", "rbb", "sr", "swr", "wdr"}  # The name of the region follows the name of the channel.

	def __init__(self):
		self.loaded = None
		self.assigned = {}  # {reference: (name, [channel of the server, ...])}
		self.load()

	# The assignment

	def reference(self, service):
		if isinstance(service, ServiceReference):
			service = service.ref
		return sub("::.*", ":", service.toString() if isinstance(service, eServiceReference) else str(service))

	def getWebChannels(self, service):
		self.load()
		reference = self.reference(service)
		channels = self.assigned.get(reference, ("", []))[1]
		if not channels and reference.startswith("1:134:"):  # A group of alternatives: the first assigned channel of it.
			for alternative in getAlternativeChannels(reference) or []:
				channels = self.assigned.get(self.reference(alternative), ("", []))[1]
				if channels:
					break
		return channels

	def getName(self, service):
		if not isinstance(service, ServiceReference):
			service = ServiceReference(service)
		return (service.getServiceName() or "").replace("\x86", "").replace("\x87", "")

	# The files

	def load(self):
		path = config.plugins.seriesplugin.channel_file.value
		try:
			state = (path, getmtime(path))
		except OSError:
			state = (path, None)
		if state != self.loaded:
			assigned = {}
			if state[1] is not None:
				try:
					assigned = self.parseRoot(parse(path).getroot())
				except (OSError, ParseError, ValueError) as err:
					log.exception(_("The channel file could not be read."), path, err)
			self.assigned = assigned
			self.loaded = state
			log.debug("Channels loaded:", len(assigned))

	def parseRoot(self, root):
		def text(value):  # Up to version 5 the special characters were escaped twice.
			return unescape(value or "").strip()

		assigned = {}
		version = int(root.get("version", "1").split(".")[0])
		if version == 1:
			log.warning(_("Skipping old channels file"))
		elif version < 5:
			for element in root.findall("Channel"):
				names = [text(x.text) for x in element.findall("Alternative")]
				assigned[text(element.get("reference"))] = (text(element.get("name")), names)
		else:  # Also the channel file of the XMLTV importers.
			for element in root.findall("channel"):
				names = [text(element.get("id"))] + [text(x.text) for x in element.findall("web")]
				assigned[text(element.text)] = (text(element.get("name")), names)
		assigned = {x: (name, list(dict.fromkeys([y for y in names if y]))) for x, (name, names) in assigned.items() if x}
		return {x: y for x, y in assigned.items() if y[1]}

	def save(self, assigned):
		root = Element("channels", version=__version__, created_by="SeriesPlugin")
		root.append(Comment(_("Don't edit this manually unless you really know what you are doing")))
		for reference, (name, names) in assigned.items():
			element = SubElement(root, "channel", name=name, id=names[0])
			element.text = reference
			for web in names[1:]:
				SubElement(element, "web").text = web
		success = self.write(root, config.plugins.seriesplugin.channel_file.value)
		self.loaded = None
		self.load()
		self.writeImporters()
		return success

	def write(self, root, path):
		indent(root)
		success = True
		try:
			ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)
		except OSError as err:
			log.exception(_("The file could not be written."), path, err)
			success = False
		return success

	def writeImporters(self):
		"""Provides the programme of Wunschliste for the EPG importers that are enabled in the settings."""
		for importer in self.IMPORTERS:
			directory = join("/etc", importer)
			if getattr(config.plugins.seriesplugin, importer).value and isdir(directory):
				try:
					channels = parse(config.plugins.seriesplugin.channel_file.value).getroot()
				except (OSError, ParseError):  # No channel is assigned yet.
					channels = Element("channels")
				self.write(channels, join(directory, "wunschliste.channels.xml"))
				root = Element("sources", version=__version__, created_by="SeriesPlugin")
				root.append(Comment(_("Don't edit this manually unless you really know what you are doing")))
				source = SubElement(root, "source", type="gen_xmltv", channels="wunschliste.channels.xml")
				SubElement(source, "description").text = "Wunschliste XMLTV"
				SubElement(source, "url").text = config.plugins.seriesplugin.xmltv_url.value
				self.write(root, join(directory, "wunschliste.sources.xml"))

	# The channels of the receiver

	def unify(self, name):
		"""The words of the name without the quality and the prefix of a country, digits are written out."""
		name = sub(r"^\s*([a-z]{2}\s*\||(at|ch|de)\s)", "", sub(r"\(.*?\)|\[.*?\]", " ", name.lower()))
		name = sub(r"\bu?hd\+", " ", name)
		for letter, replacement in self.LETTERS.items():
			name = name.replace(letter, replacement)
		words = [x for x in findall(r"4k|[a-z]+|[0-9]+", name) if x not in self.QUALITY]
		words = ["".join([self.DIGITS[y] for y in x]) if x.isdigit() else self.SPELLINGS.get(x, x) for x in words]
		return self.NAMES.get("".join(words), tuple(words))

	def shorten(self, words):
		first = () if words[0] == "the" else words[:1]
		return "".join([*first, *[x for x in words[1:] if x not in self.OPTIONAL]])

	def getMatcher(self, webChannels):
		"""A function that finds the channel of the SerienServer for a name. A wrong channel is worse than none, so similar names are not enough."""
		names = [(self.unify(x), x) for x in reversed(webChannels)]  # The first of several equal names wins.
		complete = {"".join(words): name for words, name in names if words}
		short = {self.shorten(words): name for words, name in names if words}
		beginning = {words: name for words, name in names if words}

		def find(name):
			words = self.unify(name)
			result = complete.get("".join(words)) or (short.get(self.shorten(words)) if words else None)
			for length in range(len(words) - 1, 0, -1):
				rest = set(words[length:])
				if not result and not rest.intersection(self.DIGITS.values()) and ("".join(words[:length]) in self.REGIONAL or rest <= self.COUNTRIES):
					result = beginning.get(words[:length])
			return result

		return find

	def getServiceList(self, reference):
		services = eServiceCenter.getInstance().list(eServiceReference(str(reference)))
		return services.getContent("SN", True) if services else []

	def getBouquets(self):
		from Screens.ChannelSelection import service_types_tv  # A large module that is only needed in the settings.
		return self.getServiceList(f'{service_types_tv} FROM BOUQUET "bouquets.tv" ORDER BY bouquet')

	def getServices(self, bouquet, level=0):
		"""Name and reference of all channels of a bouquet, also of its sub-bouquets and alternatives."""
		services = []
		for reference, name in self.getServiceList(bouquet):
			flags = eServiceReference(reference).flags
			if flags & (eServiceReference.isDirectory | eServiceReference.isGroup):
				if level < 5:
					services.extend(self.getServices(reference, level + 1))
			elif not flags & eServiceReference.isMarker:
				services.append((name, self.reference(reference)))
		return services

	def getReceiverChannels(self, bouquetName):
		services = {}
		for reference, name in self.getBouquets():
			if not bouquetName or name == bouquetName:
				services.update({x[1]: x for x in self.getServices(reference) if x[1] not in services})
		return list(services.values())
