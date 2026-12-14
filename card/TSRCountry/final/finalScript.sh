#!/bin/ksh
# Final script of the "TSR Country" software update package, adapted from the
# ClusterMap project (GPL-3.0). Runs on the RCC
# processor, which has very few programs: only ksh builtins, touch and "on"
# are used here. The work is done on the MMX by final/update_run.sh.

echo FinalScript for HW ${1} on medium ${2}...

VOLUME="${2}"
if [ -z "$VOLUME" ] || [ ! -d "$VOLUME/TSRCountry" ]; then
    if [ -d /net/mmx/fs/sda0/TSRCountry ]; then
        VOLUME=/net/mmx/fs/sda0
    elif [ -d /net/mmx/fs/sdb0/TSRCountry ]; then
        VOLUME=/net/mmx/fs/sdb0
    else
        echo TSRCountry folder not found on an SD card.
        touch /tmp/SWDLScript.Result
        exit 0
    fi
fi
# The same card as the MMX sees it: everything up to the node name removed.
case "$VOLUME" in
    /net/*/*) LOCAL=/${VOLUME#/net/*/} ;;
    *) LOCAL=$VOLUME ;;
esac

on -f mmx /bin/mount -uw $VOLUME
on -f mmx /bin/sh $LOCAL/TSRCountry/final/update_run.sh $LOCAL
on -f mmx /bin/mount -ur $VOLUME

echo Done.
touch /tmp/SWDLScript.Result
