![xmrig-guard — automatic pause and recovery for XMRig on Linux](docs/images/header.svg)

# xmrig-guard

Keep an eye on your hottest CPU sensor and automatically pause XMRig when it gets too hot. Runs on Linux with Python 3.9+ and the standard library.

**[Installation guide](docs/INSTALL.md) · [Testing guide](docs/TESTING.md) · [Release notes](RELEASE.md)**

## Try it without a miner

From the extracted release or repository directory, run the offline demo. It simulates 45 seconds in an instant and requires no hardware sensors, credentials or network access.

```sh
./xmrig-guard --demo
```

![Terminal preview of the demo pausing at 75 °C and resuming after 30 seconds at 65 °C](docs/images/demo.svg)

## Choose a mode

| Command | What happens | Sends control commands |
| --- | --- | --- |
| `./xmrig-guard --demo` | Runs a simulated heat and recovery cycle | No |
| `./xmrig-guard --check` | Lists your sensors and the hottest reading | No |
| `./xmrig-guard --monitor` | Displays live temperatures until Ctrl+C | No |
| `./xmrig-guard --status` | Checks sensors and reads the local miner state | No |
| `./xmrig-guard` | Starts automatic thermal control | Yes |

## How automatic control works

Every **2 seconds**, the guard samples the selected CPU sensors. At **75 °C or above**, it pauses the entire XMRig instance, including any GPU workers. It resumes only after all readings stay at or below **65 °C for 30 seconds**. A warmer reading resets the timer. Missing or invalid readings trigger a pause attempt.

These defaults are examples. Check your CPU specifications and adjust the thresholds for your cooling system.

```sh
./xmrig-guard --high 75 --low 65 --cooldown 30 --interval 2 --port 18088
```

**Keep hardware thermal protections enabled.** If the API is unreachable, the guard logs the error and retries but cannot stop XMRig. Exiting leaves the current miner state unchanged. The guard remembers its own pauses only while running. After restarting it, resume an already paused miner manually once cool. XMRig exposes a single pause flag, so an additional manual pause during a thermal pause is indistinguishable. Stop the guard first if you need a lasting manual pause.
