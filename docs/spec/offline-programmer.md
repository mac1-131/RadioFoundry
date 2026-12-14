<!-- SPDX-License-Identifier: MIT -->
<!-- Copyright (c) 2026 The RadioFoundry Authors -->

# Offline programmer package

The Windows offline programmer distributes the generated Codeplug Editor and its transitive JavaScript imports, styles,
localization, radio registry and third-party assets. It uses the same browser transport and codeplug format as the
online editor ([CPS protocol](cps-protocol.md)). It contains no firmware image, codec, source checkout or build tools.

The installed launcher serves the packaged files on `localhost` and `127.0.0.1`, port 8000. It accepts GET and HEAD
requests only, and serves files only from the installed site directory. It tells the user to open Chrome or Microsoft
Edge at `http://localhost:8000/` and does not launch a browser. The browser connects to the radio directly over Web
Serial. The server does not access the radio. A busy port makes startup fail rather than selecting another port.

The package disables automatic error reporting and provides no firmware release list. It does not retrieve editor or
registry updates. RadioID downloads and links outside the packaged editor need an internet connection. Browser storage
is scoped to the local origin and is separate from the online site's storage.

Build and test the installer as described in [The Web Site](../dev/website.md#windows-offline-programmer).
