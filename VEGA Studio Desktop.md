# VEGA Studio for Windows

Double-click **VEGA Studio.exe**. Python and the two VEGA108 definitions are bundled. The app starts offline. Close other keyboard drivers, wake the keyboard, select **2.4G** or **USB** and click **Connect keyboard**.

## Working with the keyboard

In **Settings → Firmware**, click **Check for updates** to compare the connected keyboard with WEIKAV's firmware catalog. The request uses the model, connection type, vendor and product IDs, plus two hardware codes for 2.4G. It excludes serial numbers and profiles. An empty result means that no matching firmware was listed. Use **Official driver** for installation. Studio does not flash firmware or update itself.

**User Manual** lists the factory Fn shortcuts offline. Search for a key such as **Fn + R** or a function such as **battery**. Use the right numeric keypad for LCD controls. The **Official guide** button opens the [WEIKAV VEGA108 Start Guide](https://drive.google.com/file/d/15POVAhHq-tJCQ47hqxBXMJt1wp3Ew3Rd/view) online. Sections 02–05 cover Fn shortcuts, lighting, pairing and display modes.

For one-touch Windows shortcuts, open **Key mapping → Standard**, select a physical key, then choose **Shortcuts → File Explorer (Win + E)** or **Show desktop (Win + D)**. Select **Apply layer** and review the changes. Win + E follows the Windows File Explorer start location. To request the dedicated computer key, choose **This PC** under **Shortcuts** or **Media**. Its behavior depends on firmware and Windows support.

Shortcut presets share the 40 advanced bindings with **Advanced keys**. For other combinations, use **Advanced keys → CB · Shortcut**. The Fn layer supports the **Media** option on eligible keys.

- **Key mapping** reads both layers on connection. Select Standard or Fn, click a source key, then choose its new action. Clear edit removes a pending change. Reset → Factory key restores a single key when applied. Review the confirmation before writing. Undo last write works once per layer during the same connection.
- **Lighting** and **Settings** initially show local preferences. Click Read lighting or Read settings before changing values to preserve other choices. The lighting preview displays color only. Choose the color checkbox to override the device color mode.
- **Advanced keys** stages SOCD pairs, tap/hold, toggle or shortcut assignments on the standard layer. SOCD modes use firmware numbers.
- **Macros** uses slots 0–99. Slot 0 is M1 in Key mapping. Select Read device macros first. Reading replaces unsaved slot drafts, so save any draft you want to keep locally. Pick a slot, record keystrokes or type one action per line. Stop recording before saving. Validate checks syntax and byte size. Save macro rewrites the device table and data, checks other slots for changes and verifies the result. Keep the keyboard powered. Bind slot stages a key assignment for Apply layer.
- **Clock & status** shows Windows local time and lock indicators offline. Connect the keyboard and click Sync time to LCD. The display uses local time and date. An acknowledgement confirms that the keyboard responded, not that the LCD was visually checked. USB connection sync is on by default. Hourly sync is optional. Turn on lock notifications for two-second popups.
- **Settings** offers automatic switching with USB priority, Windows sign-in startup, starting minimized, and closing to the tray. All four start disabled. Disconnect pauses automatic switching until you re-enable it or connect manually. Click the tray icon to reopen or right-click to exit. Keep the EXE in place after enabling Windows startup.
- **Key test** works offline. Windows and keyboard firmware can intercept some keys. Windows may report numpad and navigation keys identically.
- **06 LCD Display** opens GIF, PNG, JPEG and WebP files. Choose **Fit inside** for black borders or **Fill & crop** for a center crop. The preview is twice the LCD size. Export GIF saves the preview animation and Export PNG saves the first frame.

### Uploading an animation

1. Connect a USB data cable, press **Fn + T** and wait for USB ready. Close the web driver first.
2. Select **Open GIF / image**. Check the frame count and preview. The app samples up to 100 frames and reduces this further to the limit reported by the keyboard. Timing can differ on the device, especially for delays over 510 ms.
3. Select **Upload to LCD** and confirm only if you want to replace your current custom artwork. There is no undo. Keep the keyboard connected until it acknowledges the transfer.
4. On the right numeric keypad use **Fn + Num 4** to turn on the screen if needed, **Fn + Num 3** to show the animation and **Fn + Num 0** to cycle pictures. **Fn + Num 2** returns to the clock.

If a packet fails, reconnect over USB and inspect the LCD before retrying. Acknowledgements confirm packet delivery. Playback needs to be checked on the screen.

Local files are stored under %LOCALAPPDATA%\VEGA Studio. Export profile includes pending edits, preferences and saved macros, excluding the full device memory. Import replaces the current local profile. Macro bindings refer to slot numbers on the keyboard.

This is an independent utility. Reading was tested on a VEGA108 2.4G receiver. Macro writes, clock commands and wired mode were tested with simulated hardware. If verification fails, reconnect and read the device before attempting another write.

## Action script

    TEXT "Hello from VEGA108!"
    TAP KC_ENT
    DOWN KC_LCTL
    TAP KC_C
    UP KC_LCTL
    DELAY 250

TEXT uses US keyboard characters and JSON string quoting. DELAY replaces the preceding event's pause in milliseconds (1–60000). Release every held key. Up to 120 events are supported per script. Raw hex includes the four-byte device macro header. Only validated keyboard events can be saved from hex. Unrecognized device blocks are preserved when editing other slots. Capacity is the data budget used by the driver, excluding the 400-byte index.

## Source

On Windows with Python 3.12, install Pillow, hidapi and pystray. Run python vega_studio.py from the project folder. Run python test_vega.py --gui for the simulated transport and Tkinter checks. Install PyInstaller and run python build_vega.py with the app closed to rebuild the executable. Keep both original JSON files alongside the Python source.

## Version 1.4

Manual launches show the window, even when tray startup is enabled. A second launch restores the running window. Windows sign-in uses the --startup flag. If upgrading an older login entry, turn Start with Windows off and on once in the unnumbered VEGA Studio.exe to refresh that flag. Close to tray is independent.

Advanced keys lists current and pending assignments, counts physical keys toward 40, and includes an input test after applying. In Macros, Action list edits keyboard events, including the delay after each event. Minimum uses 1 ms. Fixed prompts for a delay. Import and Export use Studio text scripts. Use Load copy and Save locally for a duplicate.

In Settings, Read settings before editing the 1–30 minute light timeout. Apply device settings writes locks, key delay and the selected timer. Use the official driver for firmware updates and factory reset.

For USB or 2.4G, close the web driver and choose **Read rate**. Review the current device setting, select a target and confirm **Apply rate**. Keep the keyboard connected during the brief reconnect. Studio checks the reported value afterward. If verification fails, reconnect and read again before retrying. This setting does not measure actual report timing. Importing an older profile or applying other device settings leaves the rate unchanged.
