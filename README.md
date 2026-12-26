# TSR Eastern Europe

[![Buy me a coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-optional-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/mortefer)

This tool is free. If it helped you, you can buy me a coffee. A donation does not
buy support or a guarantee.

<img width="1920" height="1080" alt="image" src="https://github.com/user-attachments/assets/cfa52d6c-6d7c-4157-b188-42a163a42c4b" />

Some Audis show **"outside operational area"** instead of speed limit signs in
Eastern Europe. This tool makes the MMI tell the car that it is in **Germany**
(or Italy) while you are in a country you choose. The navigation map, your
position and the map's speed limits stay real.

> ## ⚠️ Read this first
>
> - **You use this at your own risk.** The authors are not responsible for
>   anything that happens: damage, broken ("bricked") control units, repair
>   costs, lost warranty, accidents, fines or anything else. There is no
>   warranty of any kind (see [LICENSE](LICENSE), sections 15 and 16).
> - It is a hobby project, not made or approved by Audi. The change was tried
>   in **two** cars so far (A6 allroad C7.5, firmware K3663 and P3634).
> - The sign display can be wrong. **The real road signs always count.** You are
>   the driver.
> - If you do not understand a step, stop and ask. Do not guess.

## Will it work in my car?

You need **all** of these:

| You need | How to check |
|---|---|
| Sign recognition already in the car (camera, coding) | The cluster has a sign display, and it says "outside operational area" |
| **Sign recognition in the data of control unit 8E** | Many cars already have it: try the tool first. If not, see [below](#the-dataset-in-8e). The standard dataset from VCP is enough: **you do not need to buy the "patched" datasets sold online.** This tool was made for exactly that case |
| MMI **MIB2 High** | The firmware name starts with `MHI2_` or `MIB2_`. The tool checks your car's library itself, not the name |
| PSD version 1.4 or 1.5 | The tool finds out. 1.4 is tried in a car; **1.5 is supported but not tried in a car yet**. See [Status](#the-green-menu-optional) |
| A computer with Python 3.9 or newer. **No extra modules:** nothing to install with `pip` | [python.org/downloads](https://www.python.org/downloads/). To check: `python3 --version` (Windows: `py --version`) |
| An SD card, 2 to 32 GB, **empty** | Format it as FAT32. That erases it |

You cannot pick a wrong firmware: the tool reads your own car's file, and stops
if it does not recognise it.

### Tried so far

| Car | Firmware | Countries | Result |
|---|---|---|---|
| A6 allroad C7.5, 2015 | `MHI2_ER_AU57x_K3663_1` | Lithuania, Latvia, Estonia, Poland, Croatia, Bulgaria, sent as Italy | Signs work in Lithuania, after the 8E dataset with TSR was written with VCP. Also worked sent as Germany |
| A6 allroad C7.5, MY2016 ([report](https://github.com/mortefer/tsr-eastern-europe/issues/1)) | `MIB2_ER_AU57x_P3634` | Lithuania, Latvia, Estonia, sent as Italy | Signs work in Latvia with the tool alone: factory 8E dataset, not changed |

Estonia, Croatia, Bulgaria and Hungary are reported as blocked, but the change
has not been tried there. **Poland** works without the tool in at least one A6
(firmware K3663), so choose it only if signs are blocked there in your car.
Where signs already work, the tool can only make it worse: the car would use
the other country's default limits. Not possible: Kosovo, which the library
does not have.

PSD 1.5 has not been tried in a car yet. If your car has it, please
[report the result](https://github.com/mortefer/tsr-eastern-europe/discussions/new?category=results),
whether it works or not.

### The dataset in 8E

The camera's control unit (8E) holds a dataset. In some cars it has sign
recognition, in others not:

- In the second car above, the factory dataset had it: **the tool alone was
  enough**.
- In the first car it did not: signs stayed blocked **whatever country the MMI
  sent**. They worked after a dataset **with TSR** for "rest of world" was
  written to 8E with VCP (for `4H0907107H`: `WITH_HC_WITH_TSR_RoW`; HC means
  lane assist), together with this tool. The dataset alone is not enough: signs
  stay blocked as long as the MMI sends an eastern European country.

**The dataset number does not tell you which one you have.** Both cars show
`4G0909548G`, version 0008, and writing the dataset did not change that.

So **install the tool first.** If the cluster still says "outside operational
area" after a drive of at least 10 minutes, write the dataset with TSR from VCP.

Writing the dataset is the riskier part: a failed write can leave 8E without
lane assist, ACC or emergency braking until it is repaired. Have it done by
someone who knows it. Datasets are not part of this project.

## How to use it

It takes two trips to the car. The tool tells you what to do at every step.

### 1. At the computer: make the card

1. Open [the latest release](https://github.com/mortefer/tsr-eastern-europe/releases/latest)
   and download `tsr-eastern-europe-<version>.zip` under **Assets**. Unpack it
   (Windows: right-click > `Extract All`).
2. Put the empty SD card in the computer.
3. Start the tool:
   - **Windows:** double-click `start-windows.bat` in the unpacked folder. If
     Windows says it protected your PC, choose `More info` > `Run anyway`.
   - **Mac or Linux:** open a terminal in the unpacked folder and run
     `python3 tsr.py`.
4. Choose your SD card and follow the text. Eject the card properly.

### 2. In the car: copy your car's file

1. Park safely. Connect a battery charger, or leave the engine running outdoors.
2. Switch the MMI on and wait until it is ready.
3. Put the card in SD slot 1. **The update should start by itself.** If nothing
   happens within two minutes, [start it yourself](#start-the-update-yourself).
4. Let it finish. **Do not switch anything off.** If a screen asks for a
   diagnostic tester, press `Cancel`. The MMI may restart.
5. When the normal screen is back, **take the card out**.

This copies one file to the card and adds a screen to the green menu. The
navigation itself is not changed yet.

#### Start the update yourself

1. Open the **red service menu**:
   - Audi with a rotary knob (A6 C7.5): hold **BACK** and the **upper left** of
     the four buttons around the knob, both together, until the menu appears.
   - Other units: hold **MENU** until it appears.
2. Choose the software update (`Update`, or `Software updates/versions` >
   `Update`), then the SD card, then **TSR Country**.

### 3. At the computer: prepare the card

1. Run the tool again, the same way.
2. Choose the countries. Only choose those where signs are **blocked**.
3. Choose Germany or Italy. Eject the card properly.

### 4. In the car: install

1. Do step 2 again, with the same card. The update shows a summary of what it
   installs: press `Continue`. When it asks about a version check, press
   `Cancel`. The MMI restarts up to three times.
2. Look at `TSRCountry/update_result.txt` on the card. It must say
   **`TSRCOUNTRY_INSTALL_OK`**.
3. Hold the MMI power button until it restarts.
4. Lock the car for 10 minutes. Then drive past a few speed limit signs. The
   message used to come back after 2 minutes, so do not judge it too early.

**Keep the card.** You need it to uninstall.

### A new version of the tool

New versions are listed under [Releases](https://github.com/mortefer/tsr-eastern-europe/releases).
If yours works, you do not have to update. The release notes say whether a new
version changes anything for cars that already have the change. The card you
have keeps working for uninstalling. The version is shown when the tool starts,
and in the first line of `update_result.txt`.

## Uninstall

Run the tool with the same card, choose **1. Uninstall**, then do the update in
the car once more. `update_result.txt` must say `TSRCOUNTRY_UNINSTALL_OK`.
Restart the MMI.

Lost the card? Make a new one with steps 1 to 3 (the car keeps a copy of the
original file), then run the tool again and choose Uninstall.

**Uninstall before a firmware update**, and start again from step 1 after it.

## If something is not right

| What you see | What to do |
|---|---|
| `STOPPED` in `update_result.txt` | Nothing was changed. The reason is on the same line |
| `FAILED: the original library is in place` | The change did not work, the car is as before |
| `FAILED: the original could NOT be put back` | **Do not restart the MMI.** [Ask for help](#help-and-contact) with the text. The original is on the unit, and can be put back by SSH |
| "Firmware not supported yet" | Nothing was changed. [Open an issue](https://github.com/mortefer/tsr-eastern-europe/issues/new/choose) with the firmware name |
| Still "outside operational area" after a 10-minute drive | Check `PSD version` in Status. If it is right, 8E needs [the dataset with TSR](#the-dataset-in-8e) |
| "not known whether navigation uses PSD 1.4 or 1.5" | Nothing was changed. Make the card again, and put it in only when the map is shown |
| Navigation does not start | Uninstall |
| The update starts again and again | Take the card out. Put it in the computer, run the tool and answer `yes` to "Has the card been in the car": that switches the automatic start off |
| Fault `B201A00` in the MMI (5F) | Any update from an SD card can leave it. It only says that software was changed |
| Wrong limit after "end of limit" signs | The car may use the rules of the country it is told, for example 100 instead of 90 outside towns |

Still stuck? See [Help and contact](#help-and-contact).

## The green menu (optional)

After the first update, the green engineering menu has a `TSRCountry` screen. It
does the same without an update: 1 Status, 2 Copy library to card, 3 Install,
4 Uninstall. Put the card in SD slot 1 first. To open the menu:

- Audi with a rotary knob (A6 C7.5): hold **BACK** and the **lower left** of the
  four buttons around the knob, both together. (The upper left opens the red
  one.)
- Other units: often hold **MENU** > `Testmode` > `Green Developer Menu`.

It only opens if developer mode is switched on in the MMI's coding (5F). You can
do everything without it.

Status also shows the PSD version in use, and which one the card changes: they must be the same.

## How it is kept safe

- The car's own file is used. No software from another car is ever installed.
- The computer changes one byte per country, then checks that nothing else
  differs. If the country table is not exactly as expected, it stops.
- The car installs only if its firmware name and its file are exactly those the
  card was prepared for, and the files on the card are undamaged.
- The original is copied on the unit and checked before anything is replaced.
  The new file is written beside the old one, checked, and only then swapped in.
- The card starts the update by itself only once: the car switches that off
  before it does anything else. If it cannot, it stops.
- The tool writes only to the SD card, and refuses a card that holds another
  software update.

<details>
<summary>Technical details</summary>

The navigation sends PSD (predictive street data) on CAN `0x3A2`; in messages of
type 0, byte 1 is the country. `/mnt/app/navigation/libATFPSDAdapter14.so` (PSD
1.4) or `libATFPSDAdapter15.so` (PSD 1.5) fills it from a table of about 200
countries, each `mov rN, #number` (or `mvn` with 255 minus the number) and
`strb rN, [r3, #place]`. `tsr.py` finds that table, compares 28 known countries,
and changes the number of the chosen ones: Germany is 82, Italy 106. Road
segments, speed limits and position are other message types and are not
touched.

Both libraries have the same table. In the 1.5 library the compiler uses one
`mov` for Serbia and one other place that have the same number, so Serbia cannot
be changed there without changing the other one too: the tool leaves it out. The
car copies the library navigation actually uses, and refuses to install when
navigation uses the other one.

The update starts by itself through an empty `Swdlautorun.txt` at the top of the
card; the car renames it to `_Swdlautorun.txt`. The unit's software has code for
this. It worked on a Golf, and on an A6 C7.5 (MIB2 High, K3663).

The scripts in `card/` run in the unit's own shell. It has no checksum or
compare tool, which is why the patching is done on a computer.

</details>

## Help and contact

Something does not work, or you are not sure about a step? **Ask before you go
on.**

- **Questions and help: [ask in Discussions (Q&A)](https://github.com/mortefer/tsr-eastern-europe/discussions/new?category=q-a).**
  This is the best way: others with the same problem can find the answer.
- **Tried it? [Report your result](https://github.com/mortefer/tsr-eastern-europe/discussions/new?category=results)**,
  whether it works or not. That is how the "Tried so far" table grows.
- **The tool does something wrong** (stops when it should not, crashes, does not
  know your firmware): [open an issue](https://github.com/mortefer/tsr-eastern-europe/issues/new/choose).
- Or contact me through [my GitHub profile](https://github.com/mortefer).

Please add your car's model and year, the text of `TSRCountry/update_result.txt`,
what you did and what you saw. Remove your VIN, name and position first. **Do not
upload the `car` or `files` folders:** they hold Audi's software.

This is a hobby, so an answer can take a few days.

## Contributing

Help is welcome, and you do not have to write code:

- **[Tell us how it went in your car](https://github.com/mortefer/tsr-eastern-europe/discussions/new?category=results)**,
  also when it did not work. Other cars,
  firmware and countries are what this project needs most.
- **Fix or improve something** with a pull request: fork the project, make the
  change in a branch, and describe what it does and what you tested it on. For
  anything big, start a [discussion](https://github.com/mortefer/tsr-eastern-europe/discussions/categories/ideas)
  first, so we can agree on it.

Rules for pull requests:

1. The car is never changed before the checks and the backup, and uninstall must
   put the original back.
2. No files from Audi, no datasets, no VIN, names or positions.
3. `tsr.py` uses only what comes with Python, and works on Windows, Mac and Linux.
4. The scripts in `card/` run in the unit's old shell, which has no `printf`,
   `cmp`, `diff` or checksum tools. Keep them simple, with LF line ends.
5. Say clearly if it was not tested in a car.

By contributing you agree that your work is published under the
[GPL-3.0](LICENSE).

## My other projects

- [Faultline](https://github.com/mortefer/faultline): reads and clears fault codes on VAG cars
  from an Android phone, through a VNCI 6154A.
- [MIB2 Companion](https://github.com/mortefer/mib2-companion): an Android app that installs MIB Cluster
  Map on an Audi/VW MIB2 High unit over the car's Wi-Fi, without an SD card.

## Licence and credits

[GPL-3.0](LICENSE). The update script and the card metadata are adapted from the
[ClusterMap](https://github.com/mortefer/mib-cluster-map) project (GPL-3.0). The
signed update header comes from the
[MQB Coding MIB2 Toolbox](https://github.com/jilleb/mib2-toolbox) (MIT).

Audi, MMI and other names belong to their owners. This project has nothing to do
with them.
