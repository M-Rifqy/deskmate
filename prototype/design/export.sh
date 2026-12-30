#!/bin/sh
# Exports design_white.png and design_transparent.png with headless Edge.
D="$(cd "$(dirname "$0")" && pwd -W)"
E="/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
[ -f "$E" ] || E="/c/Program Files/Google/Chrome/Application/chrome.exe"
U="file:///$(echo "$D" | sed 's/ /%20/g')/sheet.html"
T="$(cygpath -m "${TMPDIR:-/tmp}")/deskmate-cursor-edge"
shot() { "$E" --headless=new --disable-gpu --user-data-dir="$T" --window-size=1840,1160 --hide-scrollbars "$@" 2>/dev/null; }
shot --screenshot="$D/design_white.png" "$U?bg=white"
shot --default-background-color=00000000 --screenshot="$D/design_transparent.png" "$U"
