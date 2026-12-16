# Sourced by the other scripts. Runs on the multimedia
# processor (MMX), in PD KSH 5.2.14. The unit has no cmp, diff or checksum
# tool, so files are compared with awk. The caller has set PATH.
LC_ALL=C
export LC_ALL

# package.conf is written by "tsr.py prepare": WANT_TRAIN, LIB_NAME, LIB_SIZE,
# FROM, COUNTRY. Cards from before PSD 1.5 support have no LIB_NAME.
LIB_NAME=
PREPARED=0
if [ -r "$PKG/package.conf" ]; then
    . "$PKG/package.conf"
    PREPARED=1
fi

# set_lib NAME: the library this card works on, its backup and its new copy.
set_lib()
{
    LIB_NAME=$1
    LIB=/mnt/app/navigation/$LIB_NAME
    RUN_LIB=/navigation/$LIB_NAME
    NEW=$LIB.tsr-new
    BACKUP=$LIB.tsr-original
}
case "$LIB_NAME" in
    libATFPSDAdapter14.so|libATFPSDAdapter15.so) set_lib "$LIB_NAME" ;;
    *) set_lib libATFPSDAdapter14.so ;;
esac
MENU=/mnt/app/eso/hmi/engdefs/tsr-country.esd
STOCK=$PKG/files/stock.so
CHANGED=$PKG/files/changed.so
CHANGED_COPY=$PKG/files/changed.copy

# The green menu and SSH start with a read-only card; results are saved on it.
mount -uw "`dirname "$PKG"`" 2>/dev/null

size_of() { wc -c < "$1" 2>/dev/null | sed 's/ //g'; }

# same A B: true when both files exist and hold the same bytes. Whole lines
# only: on QNX even the C locale is UTF-8, so awk's length and substr count a
# program file wrongly. No line read at all counts as different.
same()
{
    [ -f "$1" ] && [ -f "$2" ] || return 1
    [ "`size_of "$1"`" = "`size_of "$2"`" ] || return 1
    awk -v other="$2" '
        { if ((getline x < other) <= 0 || ($0 "") != (x "")) { bad = 1; exit } }
        END {
            if (!bad && (NR == 0 || (getline x < other) > 0)) bad = 1
            exit bad + 0
        }' "$1" 2>/dev/null
}

# The card's files: both sizes right, stock and changed different, and the
# changed library equal to its second copy (a damaged card would differ).
# This also proves that the comparison works on this unit. PROBLEM says what
# failed.
package_ok()
{
    PROBLEM=
    if [ $PREPARED != 1 ]; then PROBLEM="the card is not prepared yet: run tsr.py prepare on a computer"
    elif [ "`size_of "$STOCK"`" != "$LIB_SIZE" ]; then PROBLEM="size of stock.so is `size_of "$STOCK"`"
    elif [ "`size_of "$CHANGED"`" != "$LIB_SIZE" ]; then PROBLEM="size of changed.so is `size_of "$CHANGED"`"
    elif ! same "$STOCK" "$STOCK"; then PROBLEM="stock.so does not equal itself: the comparison does not work"
    elif same "$STOCK" "$CHANGED"; then PROBLEM="stock.so and changed.so look equal"
    elif ! same "$CHANGED" "$CHANGED_COPY"; then PROBLEM="changed.so differs from its second copy"
    else return 0
    fi
    return 1
}

# STATE: stock, changed, missing or unknown.
find_state()
{
    if [ ! -f "$LIB" ]; then STATE=missing
    elif same "$LIB" "$STOCK"; then STATE=stock
    elif same "$LIB" "$CHANGED"; then STATE=changed
    else STATE=unknown
    fi
}

find_train()
{
    TRAIN=unknown
    for f in /net/rcc/dev/shmem/version.txt /dev/shmem/version.txt; do
        if [ -r "$f" ]; then
            TRAIN=`grep "Current train" "$f" | sed 's/Current train = //' | sed -e 's|["'"'"']||g' | sed 's/\r//' | sed 's/ //g'`
            break
        fi
    done
}

# Navigation loads the library through /navigation, another name for the same
# folder. That name may not exist while a software update runs; then there is
# nothing to compare.
run_lib_is()
{
    [ -e "$RUN_LIB" ] || return 0
    same "$RUN_LIB" "$1"
}

app_rw() { mount -uw /mnt/app 2>/dev/null; }
app_ro() { sync; mount -ur /mnt/app 2>/dev/null; }

# put_menu: the menu screen from the card, so new entries show up after a
# restart without a software update. /mnt/app must be writable.
put_menu()
{
    if cp "$PKG/GEM/tsr-country.esd" "$MENU" 2>/dev/null; then return 0; fi
    echo "Note: the menu screen could not be updated."
}

# put_library FILE: replace the unit's library with FILE. The new copy is
# written beside it and checked first; the old file is only replaced by a
# rename, so the unit never has a half-written library. The running
# navigation keeps using the old file until the unit restarts.
put_library()
{
    rm -f "$NEW" 2>/dev/null
    # A copy of the original carries its owner and permissions over.
    FROM_FILE=$LIB
    if [ -f "$BACKUP" ]; then FROM_FILE=$BACKUP; fi
    if cp -p "$FROM_FILE" "$NEW" && cat "$1" > "$NEW" && sync && same "$NEW" "$1"; then
        if mv -f "$NEW" "$LIB" && sync && same "$LIB" "$1"; then return 0; fi
        echo "ERROR: the library could not be replaced."
    else
        echo "ERROR: the new copy could not be written (is the partition full?)."
    fi
    rm -f "$NEW" 2>/dev/null
    return 1
}

# PSD: the version navigation uses, 1.4 or 1.5, otherwise unknown
# (navigation not running, for example during an update, or another version).
find_psd()
{
    PSD=unknown
    if pidin ar 2>/dev/null | grep "SignalMapper-1.4.cfg" >/dev/null; then PSD=1.4
    elif pidin ar 2>/dev/null | grep "SignalMapper-1.5.cfg" >/dev/null; then PSD=1.5
    fi
}

# lib_psd: the PSD version of the library this card works on.
lib_psd()
{
    case "$LIB_NAME" in
        libATFPSDAdapter15.so) echo 1.5 ;;
        *) echo 1.4 ;;
    esac
}
