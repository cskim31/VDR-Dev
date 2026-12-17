# Distribution and vulnerability monitoring proposal

**Status:** Planning only; no monitoring worker, crawler, email integration, or production VDR download flow exists. This document records the product owner's preference to receive distribution/security-event information without collecting downloader identity or other unnecessary personal data.

## What can and cannot be detected

### Public GitHub source and release artifacts

- A public GitHub repository can be cloned or downloaded without executing project code. Project code cannot reliably detect that event from the recipient's device.
- GitHub may expose aggregate traffic or release-download counts, but those do not identify an individual downloader and are not a reliable per-download email trigger.
- After an artifact is copied, redistribution can only be detected if a copy is found on a monitored public source or reported. Private messages, private repositories, offline copies, renamed/repacked files, or materially modified copies may not be found.

### Future VDR files

- The VDR can reliably record an authorized download only when that download passes through our controlled service.
- A later external repost can be flagged only if a permitted public-source monitor finds a matching document/fingerprint or a person reports it. Detection is not guaranteed and does not prove who posted it.
- Future download notices should be visible before download. The owner notification may omit the recipient's name, email, IP address, and device details by default; access-control audit records and their retention require a separate privacy/security decision.

## Proposed transparent alerts

When implemented after Phase 0B approval, alerts may be sent for:

1. A successful download served by the VDR: event ID, room/document/version reference, UTC time, outcome, and policy decision. Do not include personal identity in the email by default.
2. A likely public redistribution match: public URL, first-seen UTC time, matched artifact/document fingerprint, match confidence, and source platform.
3. A private vulnerability report or public vulnerability/advisory record: repository version/commit, advisory or report reference, public URL if any, observed time, and severity when available.

A configured notification recipient and delivery credentials must live in a managed secret store/environment configuration, never in source control. Deduplicate alerts, rate-limit delivery, preserve only the minimum evidence needed for review, and provide a human verification step before treating a match as confirmed.

## No covert client tracking

Do not add hidden scripts, document beacons, phone-home code, or obfuscated telemetry that runs on a downloader's device. Do not collect downloader names, email addresses, IP addresses, cookies, or device identifiers for the purpose of discovering who copied a public source file. Use clear notices, repository access control, server-side event logging for controlled VDR deliveries, and public-source monitoring instead.

## Vulnerability research and reporting

- The product owner did not grant a blanket noncommercial security-research exception. Security testing against any service requires prior written authorization from its owner.
- Provide a private vulnerability-reporting channel and minimize public exposure of exploit details. A vulnerability report is information to assess; it is not evidence of redistribution or proof of the reporter's identity or intent.
- Legal review is required before publishing a vulnerability disclosure policy, authorizing testing, or making response-time commitments.

## Limits and operational gate

Exact public sources to monitor, fingerprint/matching method, false-positive handling, email recipient, retention, and review process remain undecided. Do not build a crawler or connect an email service until privacy/legal review, hosting boundaries, and alert ownership are approved. This proposal cannot prevent or reliably detect copies that remain private or offline.
