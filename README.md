

# <p align="center">SeriesPlugin Plugin for Enigma2 (E²)</p>

<p align="center">
  <a href="https://github.com/oe-alliance-plugins/SeriesPlugin"><img alt="Repository size" src="https://img.shields.io/github/repo-size/oe-alliance-plugins/SeriesPlugin.svg"></a>
  <a href="https://visitorbadge.io/status?path=https://github.com/oe-alliance-plugins/SeriesPlugin"><img alt="Views" src="https://api.visitorbadge.io/api/visitors?path=https://github.com/oe-alliance-plugins/SeriesPlugin&label=Views&countColor=blue&style=flat"></a>
  <a href="https://visitorbadge.io/status?path=https://github.com/oe-alliance-plugins/SeriesPlugin"><img alt="Visitors today" src="https://api.visitorbadge.io/api/daily?path=https://github.com/oe-alliance-plugins/SeriesPlugin&label=Visitors%20Today&countColor=blue&style=flat"></a>
</p>

---

### 📦 Overview

Finds season, episode and title of series and renames timers and recordings. The data comes from the [SerienServer](https://www.serienserver.de) (Wunschliste, Fernsehserien), it covers channels in German-speaking countries.

**Key features**
- **AutoTimer:** labels new timers when "Label Timers with season" is switched on in the AutoTimer
- **Timers:** checks the timer list on request or regularly, also without the AutoTimer
- **Recordings:** renames the selected recordings of the movie list with all their files, optionally into a directory for each series
- **Information:** season, episode and title of an event or a recording, with buttons to record or to rename
- **Patterns:** names, descriptions and directories are built from patterns, own ones can be added to `/etc/enigma2/seriesplugin_patterns.json`
- **Series names:** other names for series that the channel and the SerienServer call differently (`NCIS` = `Navy CIS`)
- **EPG import:** the programme of Wunschliste as source for EPGImport

**First steps**
1. Enable the plugin in its settings
2. Yellow button: open the channel editor, yellow button again: match the channels automatically, check the list, save with green
3. Switch on the labeling in the AutoTimer or select "Rename serie(s)" in the menu of the movie list

**For skinners**

The settings use the screen `Setup`. The plugin has these screens of its own, all with `resolution="1280,720"`:
- `SeriesPluginInfoScreen`: `logo`, `event_title`, `event_episode`, `event_description`, `datetime`, `duration`, `channel`, `key_red` (close), `key_green` (series name), `key_yellow` (record or rename); `cover`, `state` and `key_blue` are not used
- `SeriesPluginChannelEditor`: `list` with the additional attributes `itemHeight`, `iconPosX`, `iconPosY`, `iconSize`, `colWidthStb`, `colWidthWeb` and `margin`, `key_red`, `key_green`, `key_yellow`, `key_blue`
- `SeriesPluginAbout`: `title`, `usage`, `status`, `credits`, `key_red` (source)

Package: `enigma2-plugin-extensions-seriesplugin`

---

<div align="center">
<table>
  <tr>
    <td><b>🏗️ Build</b></td>
    <td>
      <a href="https://github.com/oe-alliance-plugins/SeriesPlugin/actions/workflows/buildbot.yml"><img alt="Build" src="https://github.com/oe-alliance-plugins/SeriesPlugin/actions/workflows/buildbot.yml/badge.svg"></a>
      <a href="https://github.com/oe-alliance-plugins/SeriesPlugin/actions/workflows/compile.yml"><img alt="Compile" src="https://github.com/oe-alliance-plugins/SeriesPlugin/actions/workflows/compile.yml/badge.svg"></a>
      <br>
      <a href="https://github.com/oe-alliance-plugins/SeriesPlugin/actions/workflows/pylint.yml"><img alt="Lint" src="https://github.com/oe-alliance-plugins/SeriesPlugin/actions/workflows/pylint.yml/badge.svg"></a>
      <a href="https://github.com/oe-alliance-plugins/SeriesPlugin/actions/workflows/ruff.yml"><img alt="Ruff" src="https://github.com/oe-alliance-plugins/SeriesPlugin/actions/workflows/ruff.yml/badge.svg"></a>
      <a href="https://github.com/oe-alliance-plugins/SeriesPlugin/actions/workflows/autotag.yml"><img alt="Autotag" src="https://github.com/oe-alliance-plugins/SeriesPlugin/actions/workflows/autotag.yml/badge.svg"></a>
    </td>
  </tr>
  <tr>
    <td><b>🔍 Code quality</b></td>
    <td>
      <a href="https://sonarcloud.io/summary/new_code?id=oe-alliance-plugins_SeriesPlugin"><img alt="Quality Gate" src="https://sonarcloud.io/api/project_badges/measure?project=oe-alliance-plugins_SeriesPlugin&metric=alert_status"></a>
      <a href="https://sonarcloud.io/summary/new_code?id=oe-alliance-plugins_SeriesPlugin"><img alt="Reliability" src="https://sonarcloud.io/api/project_badges/measure?project=oe-alliance-plugins_SeriesPlugin&metric=reliability_rating"></a>
      <a href="https://sonarcloud.io/summary/new_code?id=oe-alliance-plugins_SeriesPlugin"><img alt="Security" src="https://sonarcloud.io/api/project_badges/measure?project=oe-alliance-plugins_SeriesPlugin&metric=security_rating"></a>
      <a href="https://sonarcloud.io/summary/new_code?id=oe-alliance-plugins_SeriesPlugin"><img alt="Maintainability" src="https://sonarcloud.io/api/project_badges/measure?project=oe-alliance-plugins_SeriesPlugin&metric=sqale_rating"></a>
      <br>
      <a href="https://sonarcloud.io/summary/new_code?id=oe-alliance-plugins_SeriesPlugin"><img alt="Bugs" src="https://sonarcloud.io/api/project_badges/measure?project=oe-alliance-plugins_SeriesPlugin&metric=bugs"></a>
      <a href="https://sonarcloud.io/summary/new_code?id=oe-alliance-plugins_SeriesPlugin"><img alt="Vulnerabilities" src="https://sonarcloud.io/api/project_badges/measure?project=oe-alliance-plugins_SeriesPlugin&metric=vulnerabilities"></a>
      <a href="https://sonarcloud.io/summary/new_code?id=oe-alliance-plugins_SeriesPlugin"><img alt="Code smells" src="https://sonarcloud.io/api/project_badges/measure?project=oe-alliance-plugins_SeriesPlugin&metric=code_smells"></a>
      <a href="https://sonarcloud.io/summary/new_code?id=oe-alliance-plugins_SeriesPlugin"><img alt="Duplicated lines" src="https://sonarcloud.io/api/project_badges/measure?project=oe-alliance-plugins_SeriesPlugin&metric=duplicated_lines_density"></a>
      <a href="https://sonarcloud.io/summary/new_code?id=oe-alliance-plugins_SeriesPlugin"><img alt="Lines of code" src="https://sonarcloud.io/api/project_badges/measure?project=oe-alliance-plugins_SeriesPlugin&metric=ncloc"></a>
    </td>
  </tr>
  <tr>
    <td><b>📦 Releases</b></td>
    <td>
      <a href="https://github.com/oe-alliance-plugins/SeriesPlugin/tags"><img alt="Latest version" src="https://img.shields.io/github/v/tag/oe-alliance-plugins/SeriesPlugin?label=Latest%20version&color=darkviolet"></a>
      <a href="https://github.com/oe-alliance-plugins/SeriesPlugin/releases/latest"><img alt="Release date" src="https://img.shields.io/github/release-date/oe-alliance-plugins/SeriesPlugin?label=From&color=darkviolet"></a>
    </td>
  </tr>
  <tr>
    <td><b>📈 Activity</b></td>
    <td>
      <a href="https://github.com/oe-alliance-plugins/SeriesPlugin/commits"><img alt="Last commit" src="https://img.shields.io/github/last-commit/oe-alliance-plugins/SeriesPlugin"></a>
      <a href="https://github.com/oe-alliance-plugins/SeriesPlugin/commits"><img alt="Commits per year" src="https://img.shields.io/github/commit-activity/y/oe-alliance-plugins/SeriesPlugin.svg?label=commits%2Fyear"></a>
      <a href="https://github.com/oe-alliance-plugins/SeriesPlugin/commits"><img alt="Commits per month" src="https://img.shields.io/github/commit-activity/m/oe-alliance-plugins/SeriesPlugin.svg?label=commits%2Fmonth"></a>
      <a href="https://github.com/oe-alliance-plugins/SeriesPlugin/graphs/contributors"><img alt="Contributors" src="https://img.shields.io/github/contributors/oe-alliance-plugins/SeriesPlugin?style=flat"></a>
    </td>
  </tr>
  <tr>
    <td><b>🤝 Community</b></td>
    <td>
      <a href="https://github.com/oe-alliance-plugins/SeriesPlugin/stargazers"><img alt="Stars" src="https://img.shields.io/github/stars/oe-alliance-plugins/SeriesPlugin?style=flat"></a>
      <a href="https://github.com/oe-alliance-plugins/SeriesPlugin/forks"><img alt="Forks" src="https://img.shields.io/github/forks/oe-alliance-plugins/SeriesPlugin?style=flat"></a>
      <a href="https://github.com/oe-alliance-plugins/SeriesPlugin/issues"><img alt="Issues" src="https://img.shields.io/github/issues/oe-alliance-plugins/SeriesPlugin?color=blue&style=flat"></a>
      <a href="https://github.com/oe-alliance-plugins/SeriesPlugin/pulls"><img alt="Pull requests welcome" src="https://img.shields.io/badge/PRs-welcome-brightgreen.svg?style=flat"></a>
    </td>
  </tr>
  <tr>
    <td><b>🧾 Project</b></td>
    <td>
      <a href="LICENSE.txt"><img alt="License GPLv2 or later" src="https://img.shields.io/badge/License-GPLv2%2B-blue.svg"></a>
      <img alt="Platform Enigma2" src="https://img.shields.io/badge/Platform-Enigma2-orange.svg">
      <a href="https://python.org"><img alt="Python 3" src="https://img.shields.io/badge/Python-3.x-darkviolet.svg?style=flat"></a>
    </td>
  </tr>
</table>
<a href="https://sonarcloud.io/summary/new_code?id=oe-alliance-plugins_SeriesPlugin"><img alt="SonarQube Cloud" src="https://sonarcloud.io/images/project_badges/sonarcloud-light.svg"></a>
</div>

---

### 📜 License Information [![License: GPL v2 or later](https://img.shields.io/badge/License-GPLv2%2B-blue.svg)](https://www.gnu.org/licenses/old-licenses/gpl-2.0.html)

This is free software; you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation; either version 2 of the License, or (at your option) any later version.

This plugin is released under GPLv2 or (at your option) any later version. See [LICENSE](LICENSE.txt) for full details.

---

### 🙏 Credits

**🧑‍💻 Author**
- Original idea and created by **betonme**

**Special thanks**
- All contributors and testers
- Open source community
- Enigma2 developers

---

### 🤝 Contributing & Contact

SeriesPlugin is created by users for users and we welcome every contribution. There are no highly paid developers. There are only users who have seen a problem and done their best to fix it. This means SeriesPlugin will always need the contributions of users like you. How can you get involved?

For questions or feedback, feel free and please open an issue or contribute with a Pull Request!

Pull requests are very welcome for:
- **Coding:** Developers can help by fixing a bug, adding new features, Integration improvements, Feature enhancements
- **Localization:** Translate into your native language.
- **Helping users:** Our support process relies on enthusiastic contributors like you to help others.

Your contribution is very welcome! Follow these steps:

1. 🍴 Fork this repository
2. 🔄 Create a branch for your feature
3. 💻 Make your changes
4. ✅ Commit using conventional messages
5. 📤 Push to your branch
6. 🔍 Open a Pull Request

Enjoy and help us improve it today. :)

### 🚨 Disclaimer

The project author is not responsible for how this software is used by others. It is not intended to be used for accessing or distributing copyrighted materials without authorization.
Users are solely responsible for determining the legality of their actions.

This repository has no control over the streams, links, or the legality of the content provided by the different hosts (including all mirror sites). It is the end user's responsibility to ensure the legal use of these streams, and we strongly recommend verifying that the content complies with all applicable laws, including copyright laws and regulations of your country's jurisdiction before use.

---

### 🤝 Contributing Details

For detailed contributing guidelines including testing procedures and AI policy, please see [CONTRIBUTING.md](https://github.com/oe-alliance-plugins/.github/blob/main/docs/CONTRIBUTING.md).

---

⭐️ If you find this plugin useful, please give it a star on GitHub!
Thanks! ❤️ 💞 💖 ❤️‍🔥 💗
