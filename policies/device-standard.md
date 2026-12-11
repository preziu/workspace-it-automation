# Company device standard

Applies to every laptop and phone the company buys. The goal: any device can be lost, stolen or handed to a new person without putting company data at risk.

## Before a device is handed over

- [ ] Enrolled in MDM (zero-touch or automated enrolment where the platform supports it)
- [ ] Full-disk encryption on (FileVault on macOS, BitLocker on Windows), recovery key escrowed in MDM
- [ ] Operating system on a supported version, automatic updates on
- [ ] Endpoint protection (EDR or antivirus) installed and reporting
- [ ] Screen lock after 5 minutes or less; password or biometrics required
- [ ] Firewall on
- [ ] User account without local admin rights by default; admin rights on request, for a reason, recorded
- [ ] Standard apps installed through MDM
- [ ] Recorded in the asset inventory

## Asset inventory fields

Asset tag · serial number · model · assigned person · date assigned · purchase date · warranty end · MDM status · condition notes.

## Lifecycle

| Stage | Rule |
|---|---|
| Purchase | Standard models per role; exceptions approved by the IT lead |
| Use | Replacement or repair through a request, never by swapping devices informally |
| Reuse | Wiped through MDM and re-enrolled before going to a new person |
| Refresh | Every 3–4 years, or earlier when the device can no longer get security updates |
| Disposal | Wipe through MDM, then certified data destruction or recycling; recorded in the inventory |

## Lost or stolen device

1. The employee reports it to IT within one hour, by any channel.
2. IT locks the device through MDM, signs the person out of all sessions and changes their password.
3. If the device is not recovered within 24 hours, IT wipes it through MDM.
4. IT records the incident as a request and notes whether personal data may be affected, so the data protection officer can assess it.
