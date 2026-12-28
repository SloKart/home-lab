# Joining a Windows 11 workstation to Active Directory

**December 27, 2026 · Domain membership confirmed**

I built a Windows Server 2025 domain controller on Fedora KVM and joined a Windows 11 workstation to it. After restarting the workstation, I verified its domain membership and computer secure channel.

The practical challenge was getting the client enrolled without internet access or a shared clipboard. I packaged the PowerShell steps on a virtual CD so I could run them from File Explorer and enter credentials only when prompted.

## What I tested

| Question | What I observed |
| --- | --- |
| Could I build the Windows environment on Linux? | I created both guests with KVM/QEMU and libvirt, then installed Windows through Virtual Machine Manager. |
| Could the workstation discover the domain controller? | The enrollment helper checked DNS service records before attempting the join. The join completed. |
| Did the workstation retain its trust relationship after restart? | The membership check passed. It verifies the computer name, domain and secure channel. |
| Can a standard domain user read policy files and receive policy? | Still open. A server diagnostic reported a SYSVOL warning. The workstation trust check alone cannot establish policy delivery. |

## How I built it

1. Prepared the Fedora host and checked the virtual switch in Open vSwitch before starting the guests.
2. Installed Windows Server 2025. Used Server Manager to add Active Directory Domain Services and DNS, create a forest and promote the server.
3. Verified the Windows 11 installation image against Microsoft's SHA-256 checksum. Installed the workstation and completed initial setup with a local account.
4. Built the [enrollment CD](ws01.py) with Python and xorriso. The join launcher configures the client, checks DNS, prompts for credentials and requests a restart after a successful join.
5. Ran the verification launcher after restart. It reports machine trust separately from access to the policy folder.

## Problems I ran into

| Symptom | Fix | Result |
| --- | --- | --- |
| NetworkManager rejected the preflight query | Listed saved profiles first and requested each profile's settings separately. | The preflight advanced to dependency checks. |
| The package manager reported a canceled transaction | The preview declined the installation by design. I installed the missing dependencies separately and repeated the preview. | The dependency check completed. |
| Open vSwitch could not reach its database | Started the service and confirmed that the database responded. | Virtual switch setup completed. |
| The console refused a direct connection | Attached the viewer through libvirt. | I could complete Windows Setup without opening a display listener. |
| PowerShell could not find the forest promotion command | Used the Server Manager promotion wizard. | The server promoted and restarted. I did not determine why the command was unavailable. |
| Clipboard sharing was unavailable | Delivered the join and verification launchers on a read-only virtual CD. | I could run both from Explorer without retyping the commands. |

## Rebuild the enrollment media

From the development branch's repository root, review the [Python generator](ws01.py) and run it as a normal user with xorriso installed. Use a directory without an existing output image.

```bash
python3 -I lab/03-windows-ad-gpo/ws01.py
xorriso -indev WS01-tools.iso -ls /
```

After Windows setup, mount the resulting image in the guest's virtual DVD drive. Use **JOIN.CMD** on a fresh lab workstation. It changes the workstation configuration and restarts Windows after enrollment. Use **CHECK.CMD** for subsequent verification. The image contains no passwords.

## Next check

Sign in with a standard domain test account, verify read access to SYSVOL and apply a test Group Policy. Compare the expected policy with the result of `gpresult /r`. If the policy folder is unavailable, check share availability and DFS Replication events on the server first.

This is a sanitized build record based on my setup session. Machine identifiers, live network settings, credentials and raw logs are omitted.

[Portfolio](../../README.md) · [Build guide](../README.md) · [Guest creation code](../virtlab.py)
