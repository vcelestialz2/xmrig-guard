# Test xmrig-guard

Start in the project directory. You can test the control logic without mining or heating a CPU.

## Offline demo on any Python 3.9+ machine

```sh
./xmrig-guard --demo
./xmrig-guard --demo --high 80 --low 60 --cooldown 10
```

The first run should pause at simulated second 5 and resume at second 45. The second should pause at 80 °C and resume at second 25. Both use the same decision logic as the daemon with a simulated clock and miner.

## Linux laptop, desktop or VM

A VM may have no hardware temperature inputs. To test discovery-independent readings, use a temporary file.

```sh
sensor=$(mktemp)
printf '64500\n' > "$sensor"
./xmrig-guard --check --sensor "$sensor"
printf 'invalid\n' > "$sensor"
./xmrig-guard --check --sensor "$sensor"
rm -f "$sensor"
```

Expect **64.5 °C** followed by a sensor error and exit code 1. Only use artificial files in offline modes.

For real hardware, run `./xmrig-guard --monitor --interval 1`. Expect one line per second with COOL, WARM or HOT. Stop with Ctrl+C. To identify thermal zones when discovery fails, run the following.

```sh
for zone in /sys/class/thermal/thermal_zone*; do
    [ -r "$zone/type" ] && echo "$zone/temp  $(cat "$zone/type")"
done
```

Choose a CPU zone by its type. For example, if zone 0 is the CPU, run `./xmrig-guard --check --sensor /sys/class/thermal/thermal_zone0/temp`.

## Automated tests and HTTP integration

```sh
python3 -m unittest -v
REQUIRE_LOOPBACK=1 python3 -m unittest -v test_loopback
```

The suite covers thermal boundaries, interrupted cooldowns, existing pauses, sensor loss, rejected commands, API response validation and read-only modes. The integration test starts a fake server on an ephemeral loopback port, checks authentication and verifies the pause and resume sequence. It never connects to your miner. Restricted environments may skip that test. The second command requires it to pass, as does CI on Ubuntu with Python 3.9, 3.12 and 3.14.

## Read-only test with XMRig

After [configuring the local API](INSTALL.md#3-configure-xmrig), run `./xmrig-guard --status`. Compare the reported state to the miner console. This checks read access only. The first real pause also requires write access.

| Symptom | What to check |
| --- | --- |
| Connection refused | Verify XMRig is running and both ports match. |
| HTTP 401 or 403 | Check the token, restart XMRig after edits and verify the local HTTP settings. |
| No CPU sensor | Verify the kernel exposes CPU inputs and the service can read them. |
| Guard cannot resume | Check for a pre-existing pause, a sensor fault or a reading above the low threshold. |
