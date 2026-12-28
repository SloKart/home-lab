# Incident notebook | Network visibility and recovery

**Status:** Exercise specification. No live incident or capture is claimed. Use only lab-owned endpoints and synthetic records.

See the [defensive monitoring plan](MONITORING-PLAN.md) and run the offline
fixture review with `python3 lab/05-siem-and-ir/analyze_events.py --high-signal`.
For an evidence-friendly handoff, use
`python3 lab/05-siem-and-ir/analyze_events.py --json`; it adds deterministic
event risk weights and a priority-ordered copy of the synthetic records.

## Case 01 · Is it DNS or the web service?

**Ticket:** A user can reach the status page by address but not by name. Decide whether the problem is the name, route, service or endpoint. Reuse the [offline exercise](../../README.md#when-did-service-recover) to practice the distinction.

1. Record UTC time on WS01, DC01, FW01 and SOC01. Resolve clock differences before correlating events.
2. On DC01, create a lab DNS A record for `portal.ad.slokart.lab` pointing to SRV01 at `10.10.30.10`. On FW01 allow only WS01 to that address on TCP 80 for the exercise. Verify Nginx is listening and UFW permits the request. Keep all other CORP to DMZ traffic denied.
3. On SOC01 use Security Onion **Standalone**. Use the management NIC for SOC and the unnumbered capture NIC for the mirror. Allow only lab agents and the admin workstation in the relevant host groups. Confirm Fleet health separately from network capture. On FW01 check the firewall log, and verify syslog ingestion separately with the receiver configured.
4. On WS01 run the following benign controls. The missing hostname should have no record or wildcard. Confirm it returns NXDOMAIN rather than a timeout.

```powershell
(Get-Date).ToUniversalTime()
Resolve-DnsName portal.ad.slokart.lab -Server 10.10.20.10 -DnsOnly
curl.exe --noproxy "*" --max-time 5 http://10.10.30.10/
curl.exe --noproxy "*" --max-time 5 http://portal.ad.slokart.lab/
Resolve-DnsName missing-01.ad.slokart.lab -Server 10.10.20.10 -DnsOnly
```

5. Match the DNS query and answer in Zeek by name and time. Match a successful HTTP request to the Nginx access log. The client and DC share a VLAN, so do not expect the firewall to see their direct DNS exchange. A routed request can appear on both sides of the mirror. Count application requests using the server log.
6. Repeat the working name and HTTP checks, then remove the temporary allow and lab record. The missing-name control is a comparison, not a real outage. If direct HTTP failed too, check listener, host firewall and inter-VLAN logs before attributing it to DNS.

## Case 02 · Evidence handoff

From your own exercise, export a small sanitized CSV of timestamps, test host aliases, result codes and record types. Keep the raw export private. Compute a SHA-256 digest on the source, transfer a **copy** on read-only media to offline DFIR01, and compare its digest before analysis. Build a UTC timeline on a working copy. A matching digest checks byte equality only. Document who collected the original and when. Do not publish raw logs, memory images or PCAPs.

## Publish only after a real run

| Field | What to record |
| --- | --- |
| Run | UTC start/end, version, lab-only aliases |
| Hypothesis | One expected result and one competing explanation |
| Evidence | A redacted DNS response, one matching HTTP log line and a policy decision |
| Gap | Which source was silent and why |
| Recovery | Working control, cleanup and independent retest |
| Outcome | Pass, fail or inconclusive with a next action |

References: [Security Onion hosts and ports](https://docs.securityonion.net/en/3/main/firewall/) · [Elastic Agent requirements](https://docs.securityonion.net/en/3/main/elastic-agent/)
