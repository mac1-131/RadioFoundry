; SPDX-License-Identifier: MIT
; Copyright (c) 2026 The RadioFoundry Authors
#ifndef Payload
  #error Payload must name the prepared package directory
#endif
#ifndef Output
  #error Output must name the installer output directory
#endif
[Setup]
AppId={{CA5180D2-4243-4127-AECA-9BB9E5BB9563}
AppName=RadioFoundry Offline Programmer
AppVersion=1.0
AppPublisher=RadioFoundry
DefaultDirName={localappdata}\Programs\RadioFoundry Offline Programmer
DefaultGroupName=RadioFoundry Offline Programmer
PrivilegesRequired=lowest
OutputDir={#Output}
OutputBaseFilename=RadioFoundry-Offline-Programmer-Setup
Compression=lzma2
SolidCompression=yes
UninstallDisplayIcon={app}\RadioFoundry-Programmer.exe

[Files]
Source: "{#Payload}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\RadioFoundry Offline Programmer"; Filename: "{app}\RadioFoundry-Programmer.exe"; WorkingDir: "{app}"
Name: "{group}\Uninstall RadioFoundry Offline Programmer"; Filename: "{uninstallexe}"

[Run]
Filename: "{app}\RadioFoundry-Programmer.exe"; Description: "Launch the offline programmer"; Flags: nowait postinstall skipifsilent
