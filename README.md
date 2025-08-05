On mac OS automatically copy 2FA codes sent to your iPhone by monitoring for changes
in the iMessages database. Launches as a daemon and runs in the background.

1. virtualenv venv
1. source bin/activate
1. pip install -r requirements.txt
1. update the paths in plist
1. python3 setup.py py2app 
1. open .
1. drag and drop the 2FAWatcher.app in dist folder to system settings
    * system preferences
    * privacy & security
    * Full Disk Access
    * Drag the app to the Full Disk Access preference and enable (for access to imessage db)
1. launchctl load ~/Library/LaunchAgents/com.rstruber.2fa\_watcher.plist
1. monitor the stdout/stderr files in local dir
1. send a code to your iPhone to test
