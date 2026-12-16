#!/bin/sh
# Shows what is installed. Changes nothing.
# An update starts scripts without the usual program folders: set them before
# anything else, even dirname, is used.
PATH=/proc/boot:/bin:/usr/bin:/usr/sbin:/sbin:/mnt/app/armle/bin:/mnt/app/armle/sbin:/mnt/app/armle/usr/bin:/mnt/app/armle/usr/sbin:$PATH
export PATH
PKG=`cd "\`dirname "$0"\`" && pwd`
if [ ! -r "$PKG/common.sh" ]; then
    echo "This TSRCountry folder is incomplete."
    exit 1
fi
. "$PKG/common.sh"

find_train
echo "Firmware: $TRAIN"
if [ $PREPARED = 1 ]; then
    echo "Card: prepared for $WANT_TRAIN, $LIB_NAME"
    if package_ok; then echo "Files on the card: good"; else echo "Files on the card: check failed: $PROBLEM"; fi
    find_state
    case "$STATE" in
        stock) echo "Library: original (every country is sent as itself)" ;;
        changed) echo "Library: changed ($FROM: sent as $COUNTRY)" ;;
        unknown) echo "Library: not the original or the change on this card" ;;
        *) echo "Library: $STATE" ;;
    esac
elif [ -f "$PKG/car/info.txt" ]; then
    echo "Card: library copied, not prepared yet (run tsr.py prepare on a computer)"
else
    echo "Card: new, library not copied yet"
fi
if [ -f "$BACKUP" ]; then echo "Backup on the unit: yes"; else echo "Backup on the unit: no"; fi
find_psd
if [ $PREPARED = 1 ]; then
    echo "PSD version in use: $PSD (this card changes `lib_psd`)"
else
    echo "PSD version in use: $PSD"
fi
exit 0
