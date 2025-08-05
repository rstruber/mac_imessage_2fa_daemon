from setuptools import setup

APP = ['2fa_watcher.py']
OPTIONS = {
    'argv_emulation': False,
    'plist': {
        'CFBundleName': '2FAWatcher',
        'CFBundleDisplayName': '2FAWatcher',
        'CFBundleIdentifier': 'com.rstruber.2fawatcher',
        'CFBundleVersion': '1.0',
        'LSUIElement': True  # Hide from Dock
    },
    'includes': ['re', 'sqlite3', 'os', 'time', 'datetime', 'subprocess'],
}

setup(
    app=APP,
    options={'py2app': OPTIONS},
    setup_requires=['py2app'],
)

