# SeriesPlugin for Enigma2, (c) 2012 betonme and contributors
# License: GPLv2 or later, see the file LICENSE

from gettext import bindtextdomain, dgettext, gettext, translation
from os.path import join

from Components.config import ConfigNumber, ConfigOnOff, ConfigSelection, ConfigSelectionNumber, ConfigSubsection, ConfigText, ConfigYesNo, config
from Components.Language import language
from Tools.Directories import SCOPE_CONFIG, SCOPE_PLUGINS, resolveFilename

PluginLanguageDomain = "SeriesPlugin"
PLUGINPATH = resolveFilename(SCOPE_PLUGINS, f"Extensions/{PluginLanguageDomain}/")

__version__ = "6.0"


def localeInit():
	bindtextdomain(PluginLanguageDomain, join(PLUGINPATH, "locale"))


def pluginCatalog():
	# The plugin's own catalogue for the current language ({} without one); gettext caches the file.
	return getattr(translation(PluginLanguageDomain, join(PLUGINPATH, "locale"), fallback=True), "_catalog", {})


def _(txt):
	t = dgettext(PluginLanguageDomain, txt)
	if t == txt and txt not in pluginCatalog():
		# Only strings the plugin does not translate fall back to enigma2's catalogue.
		t = gettext(txt)
	return t


localeInit()
language.addCallback(localeInit)

config.plugins.seriesplugin = ConfigSubsection()
config.plugins.seriesplugin.enabled = ConfigOnOff(default=False)
config.plugins.seriesplugin.epgimport = ConfigYesNo(default=False)
config.plugins.seriesplugin.xmltvimport = ConfigYesNo(default=False)
config.plugins.seriesplugin.crossepg = ConfigYesNo(default=False)
config.plugins.seriesplugin.menu_info = ConfigYesNo(default=True)
config.plugins.seriesplugin.menu_extensions = ConfigYesNo(default=False)
config.plugins.seriesplugin.menu_epg = ConfigYesNo(default=False)
config.plugins.seriesplugin.menu_channel = ConfigYesNo(default=True)
config.plugins.seriesplugin.menu_movie_info = ConfigYesNo(default=True)
config.plugins.seriesplugin.menu_movie_rename = ConfigYesNo(default=True)
config.plugins.seriesplugin.check_timer_list = ConfigYesNo(default=False)
config.plugins.seriesplugin.pattern_file = ConfigText(default=resolveFilename(SCOPE_CONFIG, "seriesplugin_patterns.json"), fixed_size=False)
config.plugins.seriesplugin.pattern_title = ConfigText(default="{org:s} S{season:02d}E{episode:02d} {title:s}", fixed_size=False)
config.plugins.seriesplugin.pattern_description = ConfigText(default="S{season:02d}E{episode:02d} {title:s} {org:s}", fixed_size=False)
config.plugins.seriesplugin.pattern_file_directories = ConfigText(default=resolveFilename(SCOPE_CONFIG, "seriesplugin_pattern_directories.json"), fixed_size=False)
config.plugins.seriesplugin.pattern_directory = ConfigText(default="Disabled", fixed_size=False)
config.plugins.seriesplugin.default_season = ConfigSelectionNumber(0, 1, 1, default=1)
config.plugins.seriesplugin.default_episode = ConfigSelectionNumber(0, 1, 1, default=1)
config.plugins.seriesplugin.replace_chars = ConfigText(default=":!\\,()'?/\"*<>|", fixed_size=False)
config.plugins.seriesplugin.cut_series_title = ConfigYesNo(default=False)
config.plugins.seriesplugin.channel_file = ConfigText(default=resolveFilename(SCOPE_CONFIG, "seriesplugin_channels.xml"), fixed_size=False)
config.plugins.seriesplugin.bouquet_main = ConfigText(default="", fixed_size=False)
config.plugins.seriesplugin.rename_file = ConfigYesNo(default=True)
config.plugins.seriesplugin.rename_legacy = ConfigYesNo(default=False)
config.plugins.seriesplugin.rename_existing_files = ConfigYesNo(default=False)
config.plugins.seriesplugin.max_time_drift = ConfigSelectionNumber(0, 600, 1, default=15)
config.plugins.seriesplugin.search_depths = ConfigSelectionNumber(0, 10, 1, default=0)
config.plugins.seriesplugin.skip_during_records = ConfigYesNo(default=False)
config.plugins.seriesplugin.skip_pattern_match = ConfigYesNo(default=True)
config.plugins.seriesplugin.autotimer_independent = ConfigYesNo(default=False)
config.plugins.seriesplugin.independent_cycle = ConfigSelectionNumber(5, 24 * 60, 5, default=60)
config.plugins.seriesplugin.timer_eit_check = ConfigYesNo(default=True)
config.plugins.seriesplugin.timer_add_tag = ConfigYesNo(default=True)
config.plugins.seriesplugin.socket_timeout = ConfigSelectionNumber(0, 600, 1, default=10)
config.plugins.seriesplugin.stop_on_protocol_error = ConfigYesNo(default=False)
config.plugins.seriesplugin.popups_success_timeout = ConfigSelectionNumber(-1, 20, 1, default=3)
config.plugins.seriesplugin.popups_warning_timeout = ConfigSelectionNumber(-1, 20, 1, default=-1)
config.plugins.seriesplugin.popups_error_timeout = ConfigSelectionNumber(-1, 20, 1, default=-1)
config.plugins.seriesplugin.caching = ConfigYesNo(default=True)
config.plugins.seriesplugin.caching_expiration = ConfigSelectionNumber(0, 48, 1, default=6)
config.plugins.seriesplugin.debug_prints = ConfigYesNo(default=False)
config.plugins.seriesplugin.write_log = ConfigYesNo(default=False)
config.plugins.seriesplugin.log_file = ConfigText(default="/tmp/seriesplugin.log", fixed_size=False)
config.plugins.seriesplugin.lookup_counter = ConfigNumber(default=0)
config.plugins.seriesplugin.serienserver_url = ConfigSelection(choices=[
	("https://www.serienserver.de/cache/cache.php", _("Encrypted (HTTPS)")),
	("http://www.serienserver.de/cache/cache.php", _("Not encrypted (HTTP)"))  # NOSONAR for receivers with a wrong date or old certificates.
], default="https://www.serienserver.de/cache/cache.php")
config.plugins.seriesplugin.xmltv_url = ConfigText(default="https://www.serienserver.de/xmltv/wunschliste.xml", fixed_size=False)
