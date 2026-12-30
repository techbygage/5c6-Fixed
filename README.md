# iPhone 5c iOS 6 Tool

A tool for running **iOS 6.1.3 / 6.1.4 on the iPhone 5c**. It takes an original iPhone 5 IPSW, applies the port patches, builds a restore image, and handles flashing and tethered boot.

Hacktivation and jailbreak (Cydia / Substrate) are enabled by default. You can turn them off when building the firmware.

**A computer is required to boot after every restart or power-off.** Enter DFU and use this tool to boot again. Flashing erases your data, so back up first. Baseband updating is enabled by default inside the complete restore flow; use `--no-baseband` to disable it.

## Supported devices and hardware

- **iPhone5,3 / N48**: tested on hardware with iOS 6.1.4; individual features have not been verified.
- **iPhone5,4 / N49**: completly tested on hardware, as listed below.

| Feature | Status on N49 |
| --- | --- |
| Display and touch | Tested and working |
| Manual / automatic screen sleep and wake | Tested and working |
| USB | Communication tested in both the system and restore environment |
| Wi-Fi | Networking worked in a development build; the latest combined firmware still needs retesting |
| Bluetooth | Other devices can discover and connect to it; no Bluetooth accessories available to test other features |
| Speaker | Playback tested |
| Microphone | Captured nonzero audio and responses to test tones; speech and individual microphones still need testing |
| Earpiece | Playback routing tested; audible output still needs confirmation |
| Baseband / SIM | Enabled by default; complete OS restore, native baseband update and version 7.60.00 verified on N49; network service remains unverified |
| GPS | Not enabled by default. Optional patch can track satellites and output NMEA; no valid position fix yet |
| Cameras, flash and sensors | Compatibility patches included; individual features still need testing |

These results come from development testing, including separate patches and RAM boots. The latest combined firmware has not been fully tested. The table above covers N49 only; it does not describe N48.

Other hardware features and potential bugs have not been fully tested. Feedback and bug reports are welcome!

## Requirements

- Linux x86_64 / arm64 or macOS Intel / Apple Silicon (macOS untested). Bundled Linux x86_64 host tools require glibc 2.38+.
- Command-line tools: Bash 3.2+, jq, curl, OpenSSL, bsdtar, unzip and zip.
- Native build dependencies: a C compiler, pkg-config, libplist 2.3+, libzip, libcurl, OpenSSL, zlib, bzip2, libxml2 and libarchive development libraries. The native helper is compiled automatically on first use.
- USB data cable, internet access and several GB of free space.
- macOS also requires Homebrew and Command Line Tools. The tool installs other missing dependencies automatically on supported systems.

## Usage

Download the whole tool directory and run inside it:

```sh
chmod +x tool.sh
./tool.sh
```

1. Connect one iPhone 5c in DFU, or unlock it and trust the computer.
2. Follow the menu to choose an iOS version and build options. Let the tool download the source IPSW, or select an original **iPhone 5 (iPhone5,1 / iPhone5,2) iOS 6.1.3 / 6.1.4 IPSW**.
3. Build the firmware, then choose flash and type `ERASE`. Enter DFU when prompted.
4. After flashing, **manually enter DFU again** and select **Tethered boot**.

Keep the tool and its `runtime/` directory for future boots. After every restart, enter DFU and use **Tethered boot** again.

Common commands:

```sh
# Download and build firmware
./tool.sh prepare --version 6.1.3 --download

# Or build from a local original IPSW
./tool.sh prepare --version 6.1.4 --source-ipsw '/path/to/source.ipsw'

# Flash prepared firmware (use the same version and build options; erases data)
./tool.sh flash --version 6.1.3 --erase

# Restore only the OS, with baseband support disabled (use a separate workspace)
./tool.sh flash --version 6.1.4 --no-baseband --erase

# Boot after entering DFU
./tool.sh boot

# Show all options
./tool.sh --help
```

`boot` executes directly. `flash` requires `--erase` and erases system and data.

## Ubuntu setup and troubleshooting

### Ubuntu version

The bundled x86_64 tools need glibc 2.38+. Ubuntu 22.04 (glibc 2.35) fails with `GLIBC_2.38 not found`. Use Ubuntu 24.04 or newer. Check with:

```sh
ldd --version
```

On a live USB, set up persistence when writing the USB, or back up this folder (including `runtime/`) to another drive before shutting down.

### Package lock during dependency install

For `Could not get lock /var/lib/dpkg/lock-frontend ... packagekitd`, let any running updates finish, then:

```sh
sudo systemctl stop packagekit
```

Then run your command again.

### `Unable to connect to device` in DFU

Check that Ubuntu sees the phone (`05ac:1227` is DFU, `05ac:1281` is recovery):

```sh
lsusb | grep -i 05ac
```

If `irecovery -q` works only with `sudo`, add a USB rule:

```sh
printf 'SUBSYSTEM=="usb", ATTR{idVendor}=="05ac", ATTR{idProduct}=="%s", MODE="0666"\n' 1227 1281 | sudo tee /etc/udev/rules.d/39-apple-dfu.rules
```

```sh
sudo udevadm control --reload-rules
```

```sh
sudo udevadm trigger --subsystem-match=usb
```

Check again without `sudo`:

```sh
LD_LIBRARY_PATH=bin/linux/x86_64/lib bin/linux/x86_64/irecovery -q
```

### Entering DFU

Hold Power + Home for 10 seconds, release Power, and keep holding Home for 8 seconds. The screen stays black. An iTunes or cable picture means recovery mode, so try again.

### `Physical DFU was not detected` on boot

The phone is probably in recovery mode. Enter DFU again, then boot with the version you flashed, for example:

```sh
./tool.sh boot --version 6.1.4
```

## After first boot

### Cydia sources

In Cydia, go to **Sources → Edit → Add** and enter:

```
http://cydia.skyglow.es/
```

```
https://techbygage.github.io/repo/
```

### 5c6 Fixes (experimental)

A Settings page with switches to restart the Home screen, turn off over-the-air updates and open the new certificate profile. It is not tested much.

1. In Cydia, install **PreferenceLoader**.
2. Restart the phone (tethered boot). Newly built firmware then installs 5c6 Fixes.

For app fixes, add `http://cydia.skyglow.es/` in Cydia and install TLSFix, Weather & Stocks, MapsX and iTunesStoreX. These are not installed automatically.

## Recommended after flashing

Install the new root certificates: open <https://tlsroot.litten.ca/> in Safari and tap Install.

Install the tweaks from Cydia: PreferenceLoader, TLSFix, Weather & Stocks, MapsX and iTunesStoreX (source `http://cydia.skyglow.es/`). Weather & Stocks also needs a server set in its settings.

## Credits

- [Legacy iOS Kit / LukeZGD](https://github.com/LukeZGD/Legacy-iOS-Kit)
- [a6meowing](https://github.com/LukeZGD/a6meowing), [gaster](https://github.com/LukeZGD/gaster), [iBoot32Patcher](https://github.com/LukeZGD/iBoot32Patcher)
- [libimobiledevice](https://github.com/libimobiledevice), [libirecovery](https://github.com/libimobiledevice/libirecovery), [idevicerestore](https://github.com/libimobiledevice/idevicerestore)
- [xpwn](https://github.com/xerub/xpwn), [daibutsuCFW](https://github.com/LukeZGD/daibutsuCFW)
- Everyone who helped with hardware testing and feedback
- [Skeuse / KiwiOnGit](https://github.com/KiwiOnGit/Skeuse): source of the 5c6 Fixes modules

## 5c6 Fixes 1.3

Settings → 5c6 Fixes. Experimental: the newest options have not been tested on a phone.

**Performance and Savings**
- Hibernate + Battery saver: turns Wi-Fi off and pauses background services while locked
- Battery saver, Disable search indexing, Disable Game Center, Disable crash reports, Disable diagnostics

**Tools**
- Respring, Safe Mode, Refresh app icons, Disable OTA updates, Get new certificates, Delete crash logs

Also available from the Cydia source `https://techbygage.github.io/repo/`.

Known issue: the screen may be very dim after a respring.
