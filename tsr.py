#!/usr/bin/env python3
"""TSR Eastern Europe: the computer part. Run it, and answer the questions.

    python3 tsr.py            finds the SD card and does the next step
    python3 tsr.py <card>     the same, with the card's folder given

Needs Python 3.9 or newer and no extra modules.

It only ever writes to the SD card. Nothing reaches the car until the card is
used in it. See README.md. The metadata follows make_metainfo.py of the
ClusterMap project (GPL-3.0).
"""
import hashlib
import os
import pathlib
import re
import shutil
import string
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
HEADER = HERE / "thirdparty/mib2-toolbox/metainfo2_signed_header.bin"
FOLDER = "TSRCountry"
VERSION = (HERE / "card" / FOLDER / "VERSION").read_text("ascii").strip()
RELEASE = b'release = "TSR Country"'
# With this file on the card the unit starts the update by itself. The car
# renames it to the second name before it does anything else.
AUTORUN, AUTORUN_OFF = "Swdlautorun.txt", "_Swdlautorun.txt"
LARGEST_CARD = 256 * 10**9

# The library gives each country a number. Code: (name, place in the library's
# country record, number). Read from the code of MHI2_ER_AU57x_K3663_1 and
# matched with the navigation's own ISO list.
COUNTRIES = {
    "LT": ("Lithuania", 14, 124),
    "LV": ("Latvia", 13, 118),
    "EE": ("Estonia", 11, 68),
    "PL": ("Poland", 48, 172),
    "HR": ("Croatia", 85, 241),
    "BG": ("Bulgaria", 59, 33),
    "CZ": ("Czechia", 1, 57),
    "SK": ("Slovakia", 2, 191),
    "HU": ("Hungary", 36, 98),
    "RO": ("Romania", 40, 177),
    "SI": ("Slovenia", 86, 192),
    "RS": ("Serbia", 82, 238),
    "BA": ("Bosnia and Herzegovina", 87, 243),
    "ME": ("Montenegro", 83, 244),
    "MK": ("North Macedonia", 89, 242),
    "AL": ("Albania", 55, 2),
    "GR": ("Greece", 30, 85),
    "MD": ("Moldova", 15, 141),
    "UA": ("Ukraine", 17, 222),
    "BY": ("Belarus", 18, 20),
}
# Countries that owners report as blocked.
EASTERN = ["LT", "LV", "EE", "HR", "BG", "HU"]
SEND_AS = {"DE": ("Germany", 49, 82), "IT": ("Italy", 39, 106)}
OTHERS = [(43, 14), (32, 21), (33, 74), (31, 151), (41, 206), (44, 224)]  # AT BE FR NL CH GB
EXPECTED = dict([(p, n) for _, p, n in [*COUNTRIES.values(), *SEND_AS.values()]] + OTHERS)


class Stop(Exception):
    """Something is not as expected: say why, and change nothing more."""


# ---------------------------------------------------------------- library

LIBRARIES = {"libATFPSDAdapter14.so": "1.4", "libATFPSDAdapter15.so": "1.5"}


def is_move(word):
    """mov or mvn of a number into a register (the number shifted by nothing)."""
    return word & 0xFFBF0F00 == 0xE3A00000


def is_store(word):
    """strb register, [register, #place]."""
    return word & 0xFFF00000 == 0xE5C00000


def number_of(word):
    return 255 - (word & 255) if word & 0x00400000 else word & 255


def writes(word):
    """The registers an instruction may change, or None when it cannot be told."""
    kind = (word >> 25) & 7
    if word >> 28 != 0xE:
        return None
    if kind in (0, 1) and word & 0x0FC000F0 != 0x00000090:      # data processing
        if (word >> 23) & 3 == 2 and not word & 0x00100000:     # tst, teq, cmp, cmn
            return set() if kind == 1 or not word & 0x00400000 else None
        return {(word >> 12) & 15}
    if kind in (2, 3):                                           # load or store
        changed = {(word >> 16) & 15} if word & 0x00200000 or not word & 0x01000000 else set()
        return changed | ({(word >> 12) & 15} if word & 0x00100000 else set())
    return None


def set_before(lib, at, register, limit=16):
    """Offset of the mov or mvn that last set a register before at, or None."""
    for back in range(at - 4, max(at - 4 * limit, 0) - 4, -4):
        word = struct.unpack_from("<I", lib, back)[0]
        changed = writes(word)
        if changed is None:
            return None
        if register in changed:
            return back if is_move(word) and (word >> 12) & 15 == register else None
    return None


def read_run(lib, start):
    """The stores from start on: [(place, offset of the mov that set the value)]."""
    stores, moves, base, at = [], {}, None, start
    while at + 4 <= len(lib):
        word = struct.unpack_from("<I", lib, at)[0]
        register = (word >> 12) & 15
        if is_move(word) and register != base:
            moves[register] = at
        elif is_store(word) and base in (None, (word >> 16) & 15) and register != (word >> 16) & 15:
            if register not in moves:
                # Set before the table: nothing in the table changes it.
                moves[register] = set_before(lib, start, register)
                if moves[register] is None:
                    break
            base = (word >> 16) & 15
            stores.append((word & 0xFFF, moves[register]))
        else:
            break
        at += 4
    return stores, at


def read_table(lib):
    """{place in the record: (offset of the number's byte, number, inverted, own)}

    The library fills a record with one number per country: "mov rN, #number"
    or "mvn rN, #(255 - number)", then "strb rN, [r3, #place]". About 200 such
    stores in a row are the table. The compiler may use one mov for two
    countries with the same number: those have own = False and are never
    changed, because changing one would change the other too.
    """
    if lib[:7] != b"\x7fELF\x01\x01\x01" or struct.unpack_from("<HH", lib, 16) != (3, 40):
        raise Stop("the copied file is not a navigation library of this kind of unit.")
    tables, start = [], 0
    while start + 4 <= len(lib):
        stores, end = read_run(lib, start)
        if len(stores) >= 100:
            tables.append((stores, end))
        start = end if stores else start + 4
    if len(tables) != 1:
        raise Stop(f"the country table was found {len(tables)} times instead of once. "
                   "This firmware is not supported yet.")
    stores, end = tables[0]
    users = {}
    for _, move in stores:
        users[move] = users.get(move, 0) + 1
    # After the table the function must return, so no value is used again.
    if end + 8 > len(lib):
        raise Stop("the copied library is cut short. Copy it again in the car.")
    after = struct.unpack_from("<II", lib, end)
    returns = after[0] in (0xE12FFF1E, 0xE8BD8000) or (after[0] & 0xFFFF0000 == 0xE8BD0000
                                                       and after[1] == 0xE12FFF1E)
    table = {}
    for place, move in stores:
        word = struct.unpack_from("<I", lib, move)[0]
        table[place] = (move, number_of(word), bool(word & 0x00400000), users[move] == 1 and returns)
    if len(table) != len(stores):
        raise Stop("the country table has a country twice. This firmware is not supported yet.")
    return table


def can_change(table):
    """The country codes that have a number of their own in this library."""
    return [c for c, (_, place, _) in COUNTRIES.items() if table[place][3]]


def is_original(table):
    return all(p in table and table[p][1] == n for p, n in EXPECTED.items())


def find_original(library, backup):
    """The unit's original library: the one in use, or the backup if our change
    is already installed."""
    if is_original(read_table(library)):
        return library
    if backup is None:
        raise Stop("the country table in this car's library is not the expected one: it was changed "
                   "by something else, or this firmware is not supported yet.")
    if (len(backup) != len(library) or not is_original(read_table(backup))
            or sum(a != b for a, b in zip(library, backup)) > 100):
        raise Stop("the library in this car is changed, and the backup on the unit does not belong to it.")
    return backup


def change(original, codes, send_as):
    table = read_table(original)
    changed = bytearray(original)
    new = SEND_AS[send_as][2]
    for code in codes:
        at, _, inverted, own = table[COUNTRIES[code][1]]
        if not own:
            raise Stop(f"{COUNTRIES[code][0]} cannot be changed in this library.")
        changed[at] = 255 - new if inverted else new
    changed = bytes(changed)

    # Check the result from scratch: these countries changed, nothing else.
    after = read_table(changed)
    places = {COUNTRIES[c][1] for c in codes}
    wanted = {p: (at, new if p in places else n, i, o) for p, (at, n, i, o) in table.items()}
    differ = {i for i, (a, b) in enumerate(zip(original, changed)) if a != b}
    if (after != wanted or len(changed) != len(original)
            or differ != {table[p][0] for p in places}):
        raise Stop("the changed library did not pass its check. Please report this.")
    return changed


# ---------------------------------------------------------------- card

def sha1(data):
    return hashlib.sha1(data).hexdigest()


def metainfo(files):
    """metainfo2.txt, which makes the card a software update for the unit."""
    final = {n: d for n, d in files.items() if n.startswith("final/")}
    hashes = "".join(f'FileName = "{n[6:]}"\nFileSize = "{len(d)}"\nCheckSum = "{sha1(d)}"\n\n'
                     for n, d in sorted(final.items())).encode()
    size = sum(map(len, final.values())) + len(hashes)
    esd = files["GEM/tsr-country.esd"]
    regions = "".join(f'region{i} = "{r}"\n' for i, r in enumerate(
        ["RoW", "USA", "Japan", "China", "Taiwan", "Korea"], 2))
    body = f'''[common]
skipSaveTrainName = "true"
vendor = "MQB.Coding"
skipCheckSignatureAndVariant = "true"
region = "Europe"
{regions}variant = "FM?-*-*-*-*"
release = "TSR Country"
skipMetaCRC = "true"
skipFileCopyCrc = "true"
skipCheckVariant = "true"
skipCheckRegion = "true"
FinalScript = "./TSRCountry/final/finalScript.sh"
FinalScriptChecksum = "{sha1(files['final/finalScript.sh'])}"
FinalScriptMaxTime = "30"
FinalScriptName = "Final Script"

[TSRCountry\\final\\Dir]
FileSize = "{size}"
CheckSum = "{sha1(hashes).upper()}"

[TSRCountry]
VendorInfo = "MQB.Coding"
DeviceDescription = "TSR Country"
DownloadGroup = "TSRCountry"

[TSRCountry\\GEM\\0\\default\\File]
checkUpdate = "true"
CheckSumSize = "524288"
CheckSum = "{sha1(esd)}"
FileSize = "{len(esd)}"
Version = "5"
Source = "../../tsr-country.esd"
Destination = "/net/mmx/mnt/app/eso/hmi/engdefs/tsr-country.esd"
DisplayName = "TSR Country"
DeleteDestinationDirBeforeCopy = "false"
UpdateOnlyExisting = "false"
'''
    return hashes, HEADER.read_bytes() + body.replace("\n", "\r\n").encode("ascii")


def write(path, data):
    """Write a file and read it back."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    if path.read_bytes() != data:
        raise Stop(f"{path.name} was not written correctly. Try another SD card.")


def remove(path):
    if path.is_dir():
        shutil.rmtree(path)
    elif path.exists():
        path.unlink()


def autorun_off(card):
    """Always before the card is changed: a half-written card must not start."""
    remove(card / AUTORUN)
    remove(card / AUTORUN_OFF)


def autorun_on(card):
    """Always last."""
    write(card / AUTORUN, b"")


def unprepare(pkg):
    # package.conf first: without it the car installs nothing.
    for name in ("package.conf", "files", "update_result.txt"):
        remove(pkg / name)
    for p in pkg.glob("[Uu][Nn][Ii][Nn][Ss][Tt][Aa][Ll][Ll]*"):
        if p.suffix != ".sh":
            remove(p)


def other_update(card):
    """True when the card is already a software update of something else."""
    info = card / "metainfo2.txt"
    return info.exists() and RELEASE not in info.read_bytes()


def new_card(card):
    """Step 1: the scripts that copy the library off the car."""
    source = HERE / "card" / FOLDER
    files = {p.relative_to(source).as_posix(): p.read_bytes()
             for p in sorted(source.rglob("*")) if p.is_file() and not p.name.startswith(".")}
    for name, data in files.items():
        if b"\r" in data or not data.isascii():
            raise Stop(f"{name} was changed by an editor or by git. Download the project again as a zip.")
    hashes, info = metainfo(files)
    pkg = card / FOLDER
    autorun_off(card)
    unprepare(pkg)
    remove(pkg / "car")
    for name, data in files.items():
        write(pkg / name, data)
    write(pkg / "final/hashes.txt", hashes)
    write(card / "metainfo2.txt", info)
    autorun_on(card)


def car_info(pkg):
    """The firmware name, PSD version and library name the car wrote, or None."""
    path = pkg / "car/info.txt"
    if not path.is_file():
        return None
    info = dict(line.split("=", 1) for line in path.read_text("ascii", "replace").splitlines() if "=" in line)
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", info.get("TRAIN", "")) or info["TRAIN"] == "unknown":
        raise Stop("the car did not write a usable firmware name. Copy the library again in the car.")
    # Cards from before PSD 1.5 support always copied the 1.4 library.
    info.setdefault("LIB", "libATFPSDAdapter14.so")
    if info["LIB"] not in LIBRARIES:
        raise Stop("the car wrote an unknown library name. Copy the library again in the car.")
    return info


def load_original(pkg):
    library = pkg / "car/library.so"
    backup = pkg / "car/backup.so"
    if not library.is_file():
        raise Stop("the copied library is missing. Copy it again in the car.")
    return find_original(library.read_bytes(), backup.read_bytes() if backup.is_file() else None)


def prepare(pkg, info, original, codes, send_as):
    """Step 3: the changed library, ready to install in this car."""
    changed = change(original, codes, send_as)
    autorun_off(pkg.parent)
    unprepare(pkg)
    write(pkg / "files/stock.so", original)
    write(pkg / "files/changed.so", changed)
    write(pkg / "files/changed.copy", changed)
    names = ", ".join(COUNTRIES[c][0] for c in codes)
    # Last: the car installs only when this file is there.
    write(pkg / "package.conf",
          (f"WANT_TRAIN={info['TRAIN']}\nLIB_NAME={info['LIB']}\nLIB_SIZE={len(original)}\n"
           f"FROM='{names}'\nCOUNTRY={SEND_AS[send_as][0]}\n").encode("ascii"))
    autorun_on(pkg.parent)


# ---------------------------------------------------------------- questions

def ask(question, allowed):
    while True:
        answer = input(f"{question} ").strip().lower()
        if answer in allowed:
            return answer
        print(f"  Please type one of: {', '.join(a or 'Enter' for a in allowed)}")


def find_cards():
    if os.name == "nt":
        system = os.environ.get("SystemDrive", "C:")
        roots = [pathlib.Path(f"{d}:\\") for d in string.ascii_uppercase[2:] if f"{d}:" != system]
    else:
        user = os.environ.get("USER", "")
        places = ["/Volumes", f"/media/{user}", f"/run/media/{user}", "/media"]
        roots = [p for d in places if os.path.isdir(d) for p in sorted(pathlib.Path(d).iterdir())]
    cards = []
    for root in roots:
        try:
            if root.is_symlink() or not os.path.ismount(root) or root.name.startswith("."):
                continue
            if shutil.disk_usage(root).total <= LARGEST_CARD:
                cards.append(root)
        except OSError:
            continue
    return cards


def label(card):
    """The card's name. On Windows the drive letter alone says little."""
    if os.name != "nt":
        return ""
    import ctypes
    name = ctypes.create_unicode_buffer(261)
    ok = ctypes.windll.kernel32.GetVolumeInformationW(str(card), name, 261, None, None, None, None, 0)
    return f"  {name.value}" if ok and name.value else ""


def plain(text):
    """Text that every Windows console can show."""
    return text.encode("ascii", "replace").decode()


def card_path(text):
    """The folder given on the command line. "E:" means the top of drive E."""
    text = text.strip('"')
    return pathlib.Path(text + "\\" if re.fullmatch("[A-Za-z]:", text) else text)


def choose_card():
    cards = find_cards()
    if not cards:
        raise Stop("no SD card found. Insert it and run this again, or give its folder: "
                   + ("py tsr.py E:" if os.name == "nt" else "python3 tsr.py <card folder>"))
    print("Which one is your SD card?")
    for i, card in enumerate(cards, 1):
        size = shutil.disk_usage(card).total / 10**9
        mark = "  (already has TSR Country on it)" if (card / FOLDER).is_dir() else ""
        print(plain(f"  {i}. {card}{label(card)}  {size:.1f} GB{mark}"))
    answer = ask("Type its number, or q to quit:", [*map(str, range(1, len(cards) + 1)), "q"])
    return None if answer == "q" else cards[int(answer) - 1]


def choose_countries(codes):
    print("\nIn which countries should sign recognition be unblocked?")
    for i in range(0, len(codes), 2):
        print("  " + "".join(f"{c}  {COUNTRIES[c][0]:<28}" for c in codes[i:i + 2]).rstrip())
    print("Choose only countries where it is blocked. Where it already works, this can only make it worse.")
    print("Poland, for example, works in some cars without this tool.")
    print(f"Type the codes with commas (example: LT,LV), or 'eastern' for {','.join(EASTERN)}.")
    while True:
        answer = input("Countries: ").strip().upper()
        chosen = EASTERN if answer == "EASTERN" else [c for c in re.split(r"[\s,;]+", answer) if c]
        wrong = [c for c in chosen if c not in codes]
        if chosen and not wrong:
            return [c for c in codes if c in chosen]
        print(f"  Not in the list: {', '.join(wrong)}" if wrong else "  Type at least one code.")


WARNING = """
------------------------------------------------------------------------
 PLEASE READ
 This changes a file in your car's MMI. The change was tried in FEW cars.
 It can go wrong: navigation, the MMI or driver assistance may stop working.
 You do this at your own risk. The authors are not responsible for any
 damage, broken control units, repair costs, accidents or fines.
 The sign display can be wrong. The real road signs always count.
------------------------------------------------------------------------"""


def accept():
    print(WARNING)
    return ask("Type 'yes' if you understand and accept this, or 'no' to stop:", ["yes", "no"]) == "yes"


def in_car(result):
    print(f"""
DONE. Now eject the card properly, then in the car:
  1. Park safely. Connect a battery charger, or leave the engine running outdoors.
  2. Switch the MMI on and wait until it is ready.
  3. Put the card in SD slot 1. The update should START BY ITSELF.
     Nothing after two minutes? Start it yourself: open the red service menu
     (Audi with a rotary knob: hold BACK and the upper left of the four buttons
     around the knob, both together. Other units: hold MENU), choose the
     software update, then the SD card, then TSR Country.
  4. Let it finish. Do not switch anything off. If a screen asks for a
     diagnostic tester, press Cancel.
  5. When the normal screen is back, take the card out. If the update ever
     starts again by itself, take the card out at once.
  6. Open TSRCountry/update_result.txt on the card with this computer.
     It must say {result}
     If it says STOPPED or FAILED, read the reason there and go no further.""")


def step_new(card):
    print("\nStep 1: make the card that copies the navigation library from your car.")
    print("This step changes nothing in the car except for adding a menu screen.")
    if not accept():
        return
    new_card(card)
    in_car("TSRCOUNTRY_COPY_OK")
    print("  7. Run this program again with the card in the computer.")


def step_prepare(pkg):
    info = car_info(pkg)
    print(f"\nStep 2: prepare the card for your car.\nFirmware: {info['TRAIN']}")
    original = load_original(pkg)
    psd = LIBRARIES[info["LIB"]]
    print(f"Library: PSD {psd}, supported, all countries found.")
    if info.get("PSD") not in ("1.4", "1.5"):
        print("Not known: whether this car uses this library (PSD 1.4). If it does not, the change has no\n"
              "effect. With navigation running, Status in the green menu shows it (see README.md).")
    if psd == "1.5":
        print("PSD 1.5 is supported, but has NOT been tried in a car yet. The same safety checks apply,\n"
              "and uninstall puts the original back. Please report the result (see README.md).")
    available = can_change(read_table(original))
    left_out = [COUNTRIES[c][0] for c in COUNTRIES if c not in available]
    if left_out:
        print(f"Cannot be changed in this library: {', '.join(left_out)}.")
    codes = choose_countries(available)
    print("\nWhich country should the car think it is in?")
    print("  1. Germany (tried in a car)\n  2. Italy (tried in a car; town and country road limits are closer\n"
          "     to Eastern Europe)")
    send_as = {"": "DE", "1": "DE", "2": "IT"}[ask("Type 1 or 2 (Enter = 1):", ["", "1", "2"])]
    print(f"\n{', '.join(COUNTRIES[c][0] for c in codes)} will be sent as {SEND_AS[send_as][0]}.")
    if not accept():
        return
    prepare(pkg, info, original, codes, send_as)
    in_car("TSRCOUNTRY_INSTALL_OK")
    print("""  7. Back in the car: hold the MMI power button until it restarts.
  8. Lock the car for 10 minutes, then drive past some speed limit signs.
     The message can come back after 2 minutes, so give it time.
Keep this card: you need it to uninstall.""")


def step_uninstall(pkg):
    autorun_off(pkg.parent)
    write(pkg / "UNINSTALL.txt", b"The next update with this card uninstalls TSR Country.\n")
    autorun_on(pkg.parent)
    in_car("TSRCOUNTRY_UNINSTALL_OK")
    print("  7. Back in the car: hold the MMI power button until it restarts.")


def run(card):
    pkg = card / FOLDER
    if other_update(card):
        raise Stop("this card is already a software update for something else. Use another, empty card.")
    if not (pkg / "collect.sh").is_file():
        return step_new(card)
    if (card / AUTORUN).exists():
        print("\nThe automatic start on this card is still on.")
        if ask("Has the card been in the car since you last used this program? (yes/no)", ["yes", "no"]) == "yes":
            autorun_off(card)
            print("Then the update did not get as far as this project's part, or the card is write-protected.\n"
                  "The automatic start is now off, so it cannot start again by itself. Nothing was changed in\n"
                  "the car by this project. Next time, start the update from the red service menu.")
    info = car_info(pkg)
    if info is None:
        print("\nThis card has not copied a library from a car yet.")
        result = pkg / "update_result.txt"
        if result.is_file():
            print("The car wrote this:\n")
            print("".join(f"    {line}\n" for line in plain(result.read_text("utf-8", "replace")).splitlines()))
        if ask("Make the card again from the start? (yes/no)", ["yes", "no"]) == "yes":
            step_new(card)
        return None
    if not (pkg / "package.conf").is_file():
        return step_prepare(pkg)
    print(f"\nThis card is prepared for {info['TRAIN']}. What do you want to do?")
    print("  1. Uninstall: put the original back in the car")
    print("  2. Choose other countries")
    print("  3. Start again for another car, or after a firmware update")
    print("  q. Nothing")
    answer = ask("Type 1, 2, 3 or q:", ["1", "2", "3", "q"])
    if answer == "1":
        step_uninstall(pkg)
    elif answer == "2":
        step_prepare(pkg)
    elif answer == "3":
        print("If the change is still installed in your car, uninstall it first: this card is needed for that.")
        if ask("Erase what is on this card for that car? (yes/no)", ["yes", "no"]) == "yes":
            step_new(card)
    return None


def main():
    print(f"TSR Eastern Europe {VERSION}")
    if len(sys.argv) > 2 or (len(sys.argv) == 2 and sys.argv[1].startswith("-")):
        sys.exit(__doc__)
    try:
        card = card_path(sys.argv[1]) if len(sys.argv) == 2 else choose_card()
        if card is not None:
            if not card.is_dir():
                raise Stop(f"{card} is not a folder.")
            run(card)
    except Stop as e:
        sys.exit(f"\nSTOPPED: {e}")
    except OSError as e:
        sys.exit(f"\nSTOPPED: the card could not be read or written ({e}). Is it full or write-protected?")
    except (KeyboardInterrupt, EOFError):
        sys.exit("\nStopped. Run this again to continue.")


if __name__ == "__main__":
    if sys.version_info < (3, 9):  # noqa: UP036
        sys.exit("Python 3.9 or newer is needed: https://www.python.org/downloads/")
    main()
