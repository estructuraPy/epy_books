"""PyInstaller entry point: start the epy_books GUI.

The installed application uses the gui-script instead.
"""

from epy_books._design._widgets.app import main

raise SystemExit(main())
