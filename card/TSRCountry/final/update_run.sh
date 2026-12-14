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
MODE=collect
if [ -r "$PKG/package.conf" ]; then MODE=install; fi
for f in "$PKG"/*; do
    [ -f "$f" ] || continue
    case "${f##*/}" in
        *.sh) ;;
        [Uu][Nn][Ii][Nn][Ss][Tt][Aa][Ll][Ll]*) MODE=uninstall ;;
    esac
done
{
    echo "Mode: $MODE"
    sh "$PKG/$MODE.sh"
    echo
    sh "$PKG/status.sh"
} > "$PKG/update_result.txt" 2>&1
sync
