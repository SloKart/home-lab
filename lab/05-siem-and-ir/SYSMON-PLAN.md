# Sysmon deployment plan

**State: READY FOR DEPLOYMENT.** This plan targets WS01 and WS02 only. It
does not claim that Sysmon is installed, configured or forwarded in the lab.
Do not install it on DC01 as part of the first pilot.

## Safe installation boundary

1. Obtain the reviewed Microsoft Sysmon package and record its publisher
   signature and SHA-256 privately. Do not commit the binary or a proprietary
   configuration to this repository.
2. On each endpoint, check for an existing standalone or built-in installation
   before changing anything:

   ```powershell
   Get-Service sysmon*
   Get-WinEvent -ListLog 'Microsoft-Windows-Sysmon/Operational'
   ```

   Built-in Sysmon and standalone Sysmon must not be treated as two
   independent installations. Resolve an existing installation first.
3. Use the supported Microsoft installation mode for the Windows release.
   A reviewed configuration is required before enabling high-volume rules;
   begin with process creation, network connection and file-creation
   visibility, then tune exclusions from ordinary lab activity.
4. Forward only the approved Sysmon channel through the dedicated WEF
   subscription after local event generation is confirmed. Sysmon records
   activity; it does not analyze or block it.

## Validation

```powershell
Get-Service sysmon*
Get-WinEvent -LogName 'Microsoft-Windows-Sysmon/Operational' -MaxEvents 20 |
  Select-Object TimeCreated, Id, ProviderName, Message
wevtutil qe Microsoft-Windows-Sysmon/Operational /c:10 /f:text
```

The first benign validation should produce a Process Create record. Validate
additional records only when enabled by the reviewed configuration:

| Sysmon event | Exercise use |
| ---: | --- |
| 1 | Process creation and command-line correlation |
| 3 | Network connection context |
| 11 | File creation |
| 12–14 | Registry change context |
| 22 | DNS query context |

Correlate timestamps with Security 4688, PowerShell 4104 and WEF runtime
status. Do not interpret an absent event as proof that the activity did not
occur; check the active configuration and filtering first.

## Rollback

Capture the current configuration and a small sanitized event sample before
reconfiguration. Disable or uninstall only the approved endpoint's Sysmon
installation using the matching Microsoft-supported command, then verify the
channel and WEF subscription state. Do not clear event logs as a cleanup
shortcut. Preserve the change ticket and hashes privately.

References: [Microsoft: enable and configure Sysmon](https://learn.microsoft.com/windows/security/operating-system-security/sysmon/how-to-enable-sysmon),
[Sysmon event reference](https://learn.microsoft.com/windows/security/operating-system-security/sysmon/sysmon-events),
and [Sysinternals Sysmon](https://learn.microsoft.com/sysinternals/downloads/sysmon).
