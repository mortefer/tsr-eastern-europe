#!/bin/sh
# Copies the navigation library and the firmware name to car/ on the card, for
# "tsr.py prepare". Changes nothing on the unit.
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

echo "TSR country: copy the library to the card"
find_train
if [ "$TRAIN" = unknown ] || [ -z "$TRAIN" ]; then
    echo "STOPPED: the firmware name was not found. Try again from the green menu."
    exit 1
fi
# The library navigation uses: PSD 1.4 or 1.5. When that cannot be told and
# the unit has both, stop rather than guess.
find_psd
if [ "$PSD" = 1.5 ]; then set_lib libATFPSDAdapter15.so
elif [ "$PSD" = 1.4 ]; then set_lib libATFPSDAdapter14.so
elif [ -f /mnt/app/navigation/libATFPSDAdapter15.so ]; then
    echo "STOPPED: it is not known whether navigation uses PSD 1.4 or 1.5. Nothing was changed. Run the tool on a computer again, make the card again, and wait until the map is shown before you put it in."
    exit 1
else set_lib libATFPSDAdapter14.so
fi
if [ ! -f "$LIB" ]; then
    echo "STOPPED: this unit has no $LIB. It is not supported."
    exit 1
fi
# The path navigation really loads from must be the same file.
if ! run_lib_is "$LIB"; then
    echo "STOPPED: $RUN_LIB is not the same file as $LIB. This unit is not supported."
    exit 1
fi

CAR=$PKG/car
rm -rf "$CAR" 2>/dev/null
mkdir -p "$CAR" 2>/dev/null
# copy FILE NAME: to car/ on the card, and compare.
copy()
{
    if cp "$1" "$CAR/$2" 2>/dev/null && sync && same "$1" "$CAR/$2"; then return 0; fi
    echo "STOPPED: $1 could not be copied. Is the card full or write-protected?"
    exit 1
}
copy "$LIB" library.so
# If the change is already installed, the original is the backup.
if [ -f "$BACKUP" ]; then copy "$BACKUP" backup.so; fi
# Written last: without it the copy is not complete.
if ! { echo "TRAIN=$TRAIN"; echo "PSD=$PSD"; echo "LIB=$LIB_NAME"; } > "$CAR/info.txt"; then
    echo "STOPPED: the card could not be written."
    exit 1
fi
sync
echo "Firmware: $TRAIN"
echo "Library: $LIB_NAME (PSD in use: $PSD)"
echo "TSRCOUNTRY_COPY_OK"
echo "Next: put the card in a computer and run: tsr.py prepare"
exit 0
