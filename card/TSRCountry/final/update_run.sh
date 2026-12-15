#!/bin/sh
# Run by finalScript.sh on the MMX during the software update:
#   update_run.sh <card path>
# Copies the library to a new card, installs from a prepared card, or uninstalls
# when a file whose name starts with UNINSTALL is in the TSRCountry folder.
# Everything printed goes to update_result.txt.
# An update starts scripts without the usual program folders: set them before
# anything else, even dirname, is used.
PATH=/proc/boot:/bin:/usr/bin:/usr/sbin:/sbin:/mnt/app/armle/bin:/mnt/app/armle/sbin:/mnt/app/armle/usr/bin:/mnt/app/armle/usr/sbin:$PATH
export PATH
PKG=$1/TSRCountry

# Swdlautorun.txt made the update start by itself. Switch it off before
# anything else: otherwise a failure further on would start the update again
# each time the unit sees the card. If that is not possible, do nothing.
AUTORUN=$1/Swdlautorun.txt
NOTE=
if [ -f "$AUTORUN" ]; then
    mv -f "$AUTORUN" "$1/_Swdlautorun.txt" 2>/dev/null
    sync
    if [ -f "$AUTORUN" ]; then
        echo "STOPPED: the automatic start could not be switched off (card write-protected?). Nothing was changed." > "$PKG/update_result.txt"
        exit 1
    fi
    NOTE="Automatic start: switched off"
fi

MODE=collect
if [ -r "$PKG/package.conf" ]; then MODE=install; fi
for f in "$PKG"/*; do
    [ -f "$f" ] || continue
    case "${f##*/}" in
        *.sh) ;;
        [Uu][Nn][Ii][Nn][Ss][Tt][Aa][Ll][Ll]*) MODE=uninstall ;;
    esac
done
VERSION=unknown
if [ -r "$PKG/VERSION" ]; then read -r VERSION < "$PKG/VERSION"; fi
{
    echo "TSR Eastern Europe $VERSION"
    echo "Mode: $MODE"
    if [ -n "$NOTE" ]; then echo "$NOTE"; fi
    sh "$PKG/$MODE.sh"
    echo
    sh "$PKG/status.sh"
} > "$PKG/update_result.txt" 2>&1
sync
