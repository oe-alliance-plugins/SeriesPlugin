# SeriesPlugin for Enigma2, (c) 2012 betonme and contributors
# License: GPLv2 or later, see the file LICENSE

from http.client import HTTPException
from math import inf
from ssl import SSLCertVerificationError
from threading import Lock
from time import localtime, monotonic, strftime, time
from urllib.parse import urlencode
from xml.parsers.expat import ExpatError
from xmlrpc.client import Error, Fault, ProtocolError, SafeTransport, ServerProxy, Transport

from Components.config import config

from . import _, __version__
from .Logger import log


class ServerError(Exception):
	"""The server cannot be asked at the moment. The text is meant for the user."""


class TimeoutConnection:
	"""Timeout for this connection only, not for all sockets of Enigma2."""

	timeout = None

	def make_connection(self, host):
		connection = super().make_connection(host)
		connection.timeout = self.timeout
		return connection


class HTTPTransport(TimeoutConnection, Transport):
	pass


class HTTPSTransport(TimeoutConnection, SafeTransport):
	pass


class SerienServer:
	"""Asks the SerienServer. All methods block, call them from a thread."""

	PAUSE = 5 * 60  # Seconds without requests after several failures.
	MAX_FAILURES = 2
	MISS_EXPIRATION = 2 * 60 * 60  # An unknown episode is asked again earlier than a known one.
	NO_TIMEOUT = 60  # Also with the timeout 0 a request must not block forever.

	def __init__(self):
		self.lock = Lock()
		self.cache = {}
		self.proxy = None
		self.failures = 0
		self.pausedUntil = 0

	def reset(self):  # Without the lock: a running request must not block the main thread.
		self.cache = {}
		self.proxy = None
		self.failures = 0
		self.pausedUntil = 0

	def getProxy(self):
		proxy = self.proxy
		if proxy is None:
			try:
				from Components.SystemInfo import BoxInfo  # Not available in all images.
				device = BoxInfo.getItem("model") or ""
			except ImportError:
				device = ""
			url = config.plugins.seriesplugin.serienserver_url.value
			transport = HTTPSTransport() if url.startswith("https") else HTTPTransport()
			transport.timeout = float(config.plugins.seriesplugin.socket_timeout.value or self.NO_TIMEOUT)
			proxy = ServerProxy(f"{url}?{urlencode({'device': device, 'version': f'SP{__version__}'})}", transport=transport)
			self.proxy = proxy
		return proxy

	def checkPause(self):
		remaining = self.pausedUntil - monotonic()
		if remaining == inf:
			raise ServerError(_("The SerienServer reported an error, no more requests until the next restart."))
		if remaining > 0:
			raise ServerError(_("The SerienServer is not reachable, next attempt at %s.") % strftime("%H:%M", localtime(time() + remaining)))

	def request(self, method, *args):
		with self.lock:
			self.checkPause()
			try:
				result = getattr(self.getProxy(), method)(*args)
			except Fault as err:  # The server is working, only this request failed.
				raise ServerError(f"SerienServer: {err.faultString}") from err
			except (Error, ExpatError, HTTPException, OSError, ValueError) as err:
				self.proxy = None
				self.failures += 1
				log.info("SerienServer request failed:", method, args, repr(err))
				if isinstance(err, ProtocolError) and config.plugins.seriesplugin.stop_on_protocol_error.value:
					self.pausedUntil = inf
				elif self.failures >= self.MAX_FAILURES:
					self.pausedUntil = monotonic() + self.PAUSE
					self.failures = 0
				if isinstance(err, SSLCertVerificationError):
					text = _("The certificate of the SerienServer could not be checked. Check the date of the receiver or select 'Not encrypted (HTTP)' in the setup.")
				else:
					text = _("The SerienServer is not reachable.")
				raise ServerError(text) from err
			self.failures = 0
			return result

	def getCached(self, key, method, *args):
		expiration = config.plugins.seriesplugin.caching_expiration.value * 60 * 60 if config.plugins.seriesplugin.caching.value else 0
		now = monotonic()
		created, result = self.cache.get(key, (-inf, None))
		if now - created >= (expiration if result else min(expiration, self.MISS_EXPIRATION)):
			result = self.request(method, *args)
			log.debug("SerienServer", method, args, result)
			if expiration:
				self.cache = {**{x: y for x, y in self.cache.items() if now - y[0] < expiration}, key: (now, result)}
		else:
			log.debug("SerienServer answer from the cache:", args, result)
		return result

	def getWebChannels(self):
		return sorted(self.request("sp.cache.getWebChannels") or [])

	def getEpisode(self, names, webChannels, begin, service):
		"""Returns the first match as dict, otherwise the reason as text."""
		drift = config.plugins.seriesplugin.max_time_drift.value * 60
		result = _("No match found")
		try:
			for name in names:
				for webChannel in webChannels:
					args = (name, webChannel, str(int(begin)), drift)
					answer = self.getCached(args, "sp.cache.getSeasonEpisode", *args)
					if answer and isinstance(answer, dict):
						return {**answer, "service": service, "channel": webChannel, "begin": begin}
		except ServerError as err:
			result = str(err)
		return result
