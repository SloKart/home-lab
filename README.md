# Home lab | Jason Lang

Linux troubleshooting, network diagnostics and small tools for figuring out what broke. I keep the observations, the conclusions and the next checks separate so someone else can pick up where I left off.

| Start here | Question | Evidence |
| --- | --- | --- |
| [USB device identification](#which-board-did-linux-detect) | Did Linux detect the board I meant to connect? | Two device IDs and a successful chip identification |
| [Wi-Fi firmware](#why-start-below-networkmanager) | Why investigate the driver before changing network settings? | A kernel firmware error with an unresolved outcome |
| [Service check exercise](#when-did-service-recover) | Which failures cleared, and which one stayed open? | [Python tool](checks/triage.py), [synthetic data](checks/checks.csv) and [six tests](checks/test_triage.py) |

The first two cases are reconstructed from my own troubleshooting notes. The exercise uses invented hosts and timestamps. No live topology, device serial numbers or production logs are included.

## Which board did Linux detect?

While working with a CrowPanel ESP32-P4 and an ESP32-C5, I needed to confirm which device I was talking to over USB. Seeing `/dev/ttyACM0` only told me that Linux had a serial interface.

| Observation | What it established |
| --- | --- |
| The P4 was connected without an independent C5 connection. Linux showed `303a:0012` and `/dev/ttyACM0`. | A serial port existed. I still needed to identify the target. |
| With the C5 connected independently, Linux showed `303a:1001`, an Espressif USB JTAG/serial interface. | The USB interface changed. That ID alone does not uniquely identify the chip model. |
| The chip identification step in esptool returned ESP32-C5 revision 1.0. | The selected connection reached the intended chip. |

**A repeatable check on Linux**

Run these commands before and after connecting one board at a time. Substitute the actual port if Linux assigns a different name.

```bash
lsusb
ls -l /dev/serial/by-id/
udevadm info --query=property --name=/dev/ttyACM0 |
  grep -E '^(ID_VENDOR_ID|ID_MODEL_ID|ID_USB_DRIVER)='
```

The by-ID directory may be absent. Compare the device list and port properties, then confirm the chip with the vendor tool before making any changes. Port numbers can be reused after reconnecting a device.

## Why start below NetworkManager?

NetworkManager was running, but the Qualcomm QCNFA765 adapter had a firmware loading error. The useful clues were the `ath11k` driver, the requested `WCN6855/hw2.1/amss.bin` firmware and error `-2` (file not found).

```mermaid
flowchart TD
    A["Is the adapter on the PCI bus?"] -->|No| B["Check hardware detection"]
    A -->|Yes| C["Check driver and firmware logs"]
    C --> D{"Did a wireless interface appear?"}
    D -->|No| E["Check firmware package and requested path"]
    D -->|Yes| F["Check link state and connection profile"]
```

**Diagnostic sequence**

```bash
lspci -nnk | grep -A3 -Ei 'network controller|wireless'
journalctl -k -b --no-pager | grep -Ei 'ath11k|wcn6855|amss\.bin'
find /usr/lib/firmware/ath11k -iname 'amss.bin*' -print
ip -brief link
nmcli device status
```

Compare the exact path requested at boot with the installed firmware, accounting for compressed files and distribution-specific directories. Check later log lines for a successful fallback. An early failed request by itself does not prove the device stayed offline.

**Status:** The failed request was observed. My notes do not establish a final repair. To close this case I would verify firmware initialization on a fresh boot, confirm the interface is present and test connectivity after reconnecting.

## When did service recover?

This offline exercise models two workstations reporting DNS lookups and HTTP checks against a service by IP. The script reads a CSV file and makes no network requests. It requires Python 3.11 or newer and uses only the standard library.

```bash
git clone https://github.com/SloKart/home-lab.git
cd home-lab/checks
python3 -m unittest -v
python3 triage.py checks.csv
```

**Expected output**

```text
HOST CHECK FIRST_FAILURE_UTC FAILURES RECOVERY_INTERVAL
desk-01 dns 2026-01-10T09:01:00Z 2 120s
desk-02 http-ip 2026-01-10T09:02:00Z 1 120s
desk-01 dns 2026-01-10T09:04:00Z 1 OPEN
```

A failure opens an event for one host and check. Further failures increment its count. Only an OK for the same pair closes it. The interval runs from the first observed failure to the first observed recovery, so it is an estimate bounded by the sample times.

- **desk-01:** At 09:01 the DNS check failed while HTTP by IP worked. The next check would be the configured resolver and the response for the affected name. The data does not establish a network-wide outage.
- **desk-02:** Its DNS success at 09:03 did not close the HTTP failure. The HTTP check recovered at 09:04.
- **Still open:** The second DNS failure on desk-01 began at 09:04. No later observation confirms recovery.

**Try it:** Append the following row to a copy of the CSV and rerun the script against the copy. Only the final interval should change, from `OPEN` to `60s`.

```csv
2026-01-10T09:05:00Z,desk-01,dns,OK
```

The input must be ordered by time and include UTC offsets. The exercise tracks failed checks only. It cannot detect a silent monitoring agent or determine root cause on its own.
