#!/bin/sh
# Makes navigation report another country to the car when the map says
# one of those in package.conf: one byte each in the PSD 1.4 or 1.5 library.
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

echo "TSR country: install"
if ! package_ok; then
    echo "STOPPED: $PROBLEM. Nothing was changed."
    exit 1
fi
echo "$FROM: sent as $COUNTRY"
find_train
if [ "$TRAIN" != "$WANT_TRAIN" ]; then
    echo "STOPPED: the card was prepared for $WANT_TRAIN, this unit has $TRAIN. Nothing was changed."
    exit 1
fi
# Navigation must use the library this card changes. Unknown is accepted:
# during an update navigation may not run, and the card was prepared from the
# library that was in use when it was copied.
find_psd
if [ "$PSD" != unknown ] && [ "$PSD" != "`lib_psd`" ]; then
    echo "STOPPED: navigation uses PSD $PSD, this card changes $LIB_NAME. Nothing was changed."
    exit 1
fi
find_state
# Another version of this change, with our good backup beside it: replace it.
if [ "$STATE" = unknown ] && same "$BACKUP" "$STOCK"; then
    echo "Another version is installed: replacing it."
    STATE=older
fi
case "$STATE" in
    changed) echo "Already installed. Nothing to do."; echo "TSRCOUNTRY_INSTALL_OK"; exit 0 ;;
    stock|older) ;;
    *) echo "STOPPED: the library is $STATE, not the one this card was prepared for. Nothing was changed."; exit 1 ;;
esac
# The path navigation really loads from must be the same file.
if ! run_lib_is "$LIB"; then
    echo "STOPPED: $RUN_LIB is not the same file as $LIB. Nothing was changed."
    exit 1
fi

if ! app_rw; then
    echo "STOPPED: /mnt/app could not be made writable. Nothing was changed."
    exit 1
fi
if ! same "$BACKUP" "$STOCK"; then
    cp -p "$LIB" "$BACKUP"
    sync
fi
if ! same "$BACKUP" "$STOCK"; then
    rm -f "$BACKUP" 2>/dev/null
    app_ro
    echo "STOPPED: no backup could be made on the unit. The library was not changed."
    exit 1
fi
echo "Original kept as $BACKUP"

if put_library "$CHANGED" && run_lib_is "$CHANGED"; then
    put_menu
    app_ro
    echo "TSRCOUNTRY_INSTALL_OK"
    echo "Restart the unit for it to take effect."
    exit 0
fi
# Put the original back, whatever went wrong.
if [ "$STATE" = older ] && put_library "$BACKUP"; then STATE=stock; fi
if same "$LIB" "$STOCK" || put_library "$BACKUP"; then
    echo "FAILED: the original library is in place."
else
    echo "FAILED: the original could NOT be put back. Do not restart the unit."
    echo "Copy $BACKUP over $LIB by SSH first."
fi
app_ro
exit 1
