# Install xmrig-guard on Linux

Use Python 3.9 or newer. No pip packages are needed. Any Linux distribution with Python and readable CPU temperature files can run the guard. The optional background service requires systemd.

## 1. Get the program

Download the tarball and SHA256SUMS from the [release page](https://github.com/vcelestialz2/xmrig-guard/releases/tag/v0.2.0) into an empty folder. Open a terminal in that folder.

```sh
sha256sum -c SHA256SUMS
tar -xzf xmrig-guard-v0.2.0.tar.gz
cd xmrig-guard-v0.2.0
python3 --version
./xmrig-guard --demo
```

Stop if the checksum fails. If you already have the source checkout, run the last two commands from its root. Use `chmod +x xmrig-guard` if your download lost executable permissions.

## 2. Check the hardware

```sh
./xmrig-guard --check
./xmrig-guard --monitor
```

Check that the readings match your CPU. Press Ctrl+C to leave the monitor. Both commands work without XMRig. Automatic discovery looks for coretemp, k10temp, k8temp, zenpower, cpu_thermal and cpu-thermal under /sys/class/hwmon.

If discovery fails, inspect the available thermal zones with the [testing guide](TESTING.md). Select a verified CPU input in millidegrees Celsius. Repeat `--sensor` for more inputs and include the same options in the final command or service. Paths can change after reboot.

## 3. Configure XMRig

Use an existing XMRig installation. Generate a private token locally.

```sh
python3 -c 'import secrets; print(secrets.token_hex(32))'
```

Edit the [HTTP section](https://xmrig.com/docs/miner/config/http) of XMRig's config.json. Merge the following block into the existing object, keeping your other settings. Replace REPLACE_ME with the generated token. Keep the file private and restart XMRig. Write access allows control of the miner, so keep the listener on loopback.

```json
{
  "http": {
    "enabled": true,
    "host": "127.0.0.1",
    "port": 18088,
    "access-token": "REPLACE_ME",
    "restricted": false
  }
}
```

## 4. Verify and start

```sh
./xmrig-guard --status
./xmrig-guard
```

Each interactive command asks for the token with input hidden. The first reads the miner state. Continue to the second only after you see **XMRig enabled** or **XMRig paused** and have reviewed the [thresholds](../README.md#how-automatic-control-works). The second command stays in the foreground. Ctrl+C stops the guard. For a different port, pass `--port` to both commands. For unattended use, supply XMRIG_TOKEN through the environment.

## 5. Optional systemd service

Stop the foreground guard first. Install the files and open a root-only environment file.

```sh
sudo install -m 755 xmrig-guard /usr/local/bin/
sudo install -m 644 xmrig-guard.service /etc/systemd/system/
sudo touch /etc/xmrig-guard.env
sudo chmod 600 /etc/xmrig-guard.env
sudoedit /etc/xmrig-guard.env
```

Save one line containing `XMRIG_TOKEN=REPLACE_ME` with your actual token. Add any custom flags to ExecStart in the installed service before starting. The service runs as a dynamic user and needs readable sensors.

```sh
sudo systemctl daemon-reload
sudo systemctl enable --now xmrig-guard
systemctl status xmrig-guard
journalctl -u xmrig-guard -f
```

Ctrl+C exits the log viewer. To stop the service and disable automatic startup, run `sudo systemctl disable --now xmrig-guard`. To uninstall, remove the three installed files and run `sudo systemctl daemon-reload`. Disable the XMRig HTTP listener if you no longer use it.
