# SeriesPlugin for Enigma2, (c) 2012 betonme and contributors
# License: GPLv2 or later, see the file LICENSE

from html import unescape
from os import makedirs
from re import IGNORECASE, escape, match, sub
from string import Formatter
from time import localtime, strftime

from Components.config import config
from Components.UsageConfig import defaultMoviePath

from .Logger import log


class Refactor:
	"""Builds titles, descriptions and directories from the patterns of the settings."""

	OFF = {"", "Off", "Disabled"}
	EPISODE_FIELDS = {"season", "episode", "rawseason", "rawepisode"}

	def __init__(self):
		self.removeChars = str.maketrans("", "", config.plugins.seriesplugin.replace_chars.value)
		self.seriesRegex = self.buildSeriesRegex(self.getPattern("title"))

	def getPattern(self, name):
		pattern = getattr(config.plugins.seriesplugin, f"pattern_{name}").value.strip()
		return "" if pattern in self.OFF else pattern.replace(":02d_}", ":02d}_")  # Typing error in the old pattern files.

	def buildSeriesRegex(self, pattern):
		"""Recognizes titles that already have an episode number. The group "name" is the title without it."""
		fields = []
		regex = []
		try:
			for literal, field, *formatting in Formatter().parse(pattern):
				regex.append(escape(literal))
				if field in ("season", "episode"):
					regex.append(r"\s*\d+")
				elif field in ("rawseason", "rawepisode"):
					regex.append(r"\S*\d\S*")
				elif field in ("org", "series") and "name" not in fields:
					regex.append("(?P<name>.+)")
					fields.append("name")
				elif field:
					regex.append(".+")
				fields.append(field)
		except ValueError as err:
			log.error("Invalid pattern:", pattern, err)
			fields = []
		return "".join(regex) if self.EPISODE_FIELDS.intersection(fields) else None

	def matchSeries(self, name):
		return match(self.seriesRegex, name) if self.seriesRegex else None

	def clean(self, text):
		return " ".join(unescape(str(text or "")).translate(self.removeChars).split())

	def fill(self, pattern, org, data):
		try:
			text = " ".join(pattern.format(**{**data, "org": org}).split())
		except (IndexError, KeyError, ValueError) as err:
			log.error("Invalid pattern:", pattern, repr(err))
			text = None
		return text

	def apply(self, pattern, org, base, data):
		"""org is the original text, base the part of it that is used in the pattern."""
		text = self.fill(pattern, base, data)
		if text is None:
			text = org
		elif "{org" in pattern:  # Without this check the text would grow with every renaming.
			added = self.fill(pattern, "", data)
			if added and added in org:
				text = org
		return text

	def title(self, org, data):
		result = org
		pattern = self.getPattern("title")
		if data and pattern:
			text = self.clean(org)
			result = self.apply(pattern, text, text, data)
		return result

	def description(self, org, data):
		result = org
		pattern = self.getPattern("description")
		if data and pattern:
			text = self.clean(org)
			base = text
			if data["title"] and "{org" in pattern and "{title" in pattern:
				base = sub(rf"(?<!\w){escape(data['title'])}(?!\w)", "", text, count=1, flags=IGNORECASE)  # The title is already part of the pattern.
			result = self.apply(pattern, text, base, data)
		return result

	def directory(self, org, data):
		result = org
		pattern = self.getPattern("directory")
		if data and pattern:
			values = {x: self.cleanName(y) if isinstance(y, str) else y for x, y in data.items()}
			values["home"] = defaultMoviePath().rstrip("/")
			added = self.fill(pattern, "", values)
			path = self.fill(pattern, org or "", values)
			if path and not (org and "{org" in pattern and f"{org.rstrip('/')}/".endswith(f"/{added.strip('/')}/")):
				result = sub("//+", "/", path)
				try:
					makedirs(result, exist_ok=True)
				except OSError as err:
					log.exception("Unable to create the directory", result, err)
					result = org
		return result

	def cleanName(self, name):  # For the name of a directory.
		return " ".join(sub(r"[^\w\-. ]", " ", name).split())

	def normalize(self, result):
		"""Completes the answer of the server with everything the patterns can use."""
		if isinstance(result, dict):
			series = str(result.get("series") or "")
			if config.plugins.seriesplugin.cut_series_title.value:
				series = series.split(" - ", 1)[0]
			result["series"] = self.clean(series)
			result["title"] = self.clean(result.get("title"))
			for key, default in (("season", config.plugins.seriesplugin.default_season.value), ("episode", config.plugins.seriesplugin.default_episode.value)):
				raw = str(default if result.get(key) in (None, "") else result[key])
				result[f"raw{key}"] = raw
				result[key] = int(sub(r"\D", "", raw) or default)
			result["date"] = strftime("%d.%m.%Y", localtime(result["begin"]))
			result["time"] = strftime("%H:%M:%S", localtime(result["begin"]))
		return result
