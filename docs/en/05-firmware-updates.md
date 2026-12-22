# 5. Firmware updates

A router with firmware several years old contains flaws that are publicly documented. Updating is the single most effective step, and at the same time the only one that can put the device out of service. Hence the procedure.

Most home routers do not update themselves. Our Wi-Fi router had firmware from 2018; in the meantime the manufacturer had released six years of fixes.

## Procedure

1. **Find the exact model and hardware version.** It is on the label underneath, for example "Archer C20 Ver: 5.0". The same model in a different hardware version has different firmware.
2. **Download the firmware only from the manufacturer's website**, from the support page for the exact hardware version and your region (EU). The file is usually a `.bin` inside a ZIP archive.
3. **Connect the computer by cable** to a LAN port of the router. An update over Wi-Fi can be interrupted in the middle of writing.
4. **Save a backup of the settings** to a file.
5. **Upload the firmware:** on TP-Link, System Tools → Firmware Upgrade.
6. **Wait and do not switch it off.** Writing and restarting take several minutes.
7. **Verify the version** in the administration and go through the settings: mode, Wi-Fi, channels, open services ([chapter 4](04-unneeded-services.md)).

## When the router does not come back up

After the write, our router stopped responding and did not come back up by itself even after 12 minutes; almost all the lights were on. Unplugging the power for 10 seconds and plugging it back in helped. The settings were preserved.

Recommended procedure:

1. Wait at least 10 minutes. Do not unplug the power during the write.
2. Only then unplug the power for 10 seconds.
3. If the router comes up with factory settings, load the backup from step 4.
4. If it does not come up at all, look for the manufacturer's recovery procedure (recovery, TFTP) for your model.

Have an alternative route to the internet at hand, for example mobile data, so that you can look for advice.

## What may change

- The login method: in our case the new version asked only for a password, without a user name.
- The default values of some options.
- The look of the administration; items may be in a different place.

## Devices without a new version

If the manufacturer released the last firmware years ago, the device is out of support. An update will not save it; the procedure is in [chapter 6](06-unsupported-devices.md).

## How not to forget

No general tool can check firmware; the version has to be compared by hand with the manufacturer's page. Once every six months is enough. The tool in this repository records the date of the last manual check for each device and reminds you after 180 days.
