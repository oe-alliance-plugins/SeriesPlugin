from re import search
from setuptools import setup
import setup_translate

pkg = 'Extensions.SeriesPlugin'
with open('SeriesPlugin/__init__.py', encoding='utf-8') as f:
    version = search(r'__version__ = "([^"]+)"', f.read()).group(1)  # The version is only kept there.

setup(name='enigma2-plugin-extensions-seriesplugin',
      version=version,
      description="Find and rename series",
      package_dir={pkg: 'SeriesPlugin'},
      packages=[pkg],
      package_data={pkg: ['*.png', '*.xml', '*.json', 'Images/*.png', 'Logos/*.png', 'locale/*/LC_MESSAGES/*.mo', 'LICENSE']},
      cmdclass=setup_translate.cmdclass,  # for translation
      )
