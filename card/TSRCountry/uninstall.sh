#!/bin/sh
# Puts the original library back and removes the backup and the menu screen.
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

echo "TSR country: uninstall"
if ! package_ok; then
    echo "STOPPED: $PROBLEM. Nothing was changed."
    exit 1
fi
find_state
# A damaged or missing library is replaced too, but only when this installer's
# backup is there and good, on the same firmware: then the original is known.
find_train
if [ "$STATE" = unknown ] || [ "$STATE" = missing ]; then
    if [ "$TRAIN" = "$WANT_TRAIN" ] && same "$BACKUP" "$STOCK"; then
        echo "The library is $STATE, and the backup is good: restoring it."
        STATE=repair
    fi
fi
case "$STATE" in
    stock|changed|repair) ;;
    *) echo "STOPPED: $LIB is $STATE: neither the original nor this change. Nothing was changed."; exit 1 ;;
esac
if ! app_rw; then
    echo "STOPPED: /mnt/app could not be made writable. Nothing was changed."
    exit 1
fi
if [ "$STATE" != stock ]; then
    if ! put_library "$STOCK"; then
        app_ro
        echo "FAILED: the original was not put back. The backup is kept: $BACKUP"
        exit 1
    fi
    echo "Original library restored."
else
    echo "The library is already the original."
fi
rm -f "$BACKUP" "$NEW" "$MENU" 2>/dev/null
app_ro
echo "TSRCOUNTRY_UNINSTALL_OK"
echo "Restart the unit for it to take effect."
exit 0
