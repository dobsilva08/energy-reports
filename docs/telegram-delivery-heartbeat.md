# Telegram Delivery Heartbeat (central ledger design)

This ledger protocol is intended to record **confirmed Telegram API delivery**, rather than Actions job status.

## Daily report keys (BRT)
- energy — 06:02
- onchain — 06:07
- metals — 06:12
- bonds — 06:17
- btc-intelligence — 06:22

## Required record
Each successful send must report:
- report key and local date (America/Sao_Paulo)
- timestamp UTC and BRT
- Telegram message_id (or message IDs for multi-message reports)
- workflow run ID and repository
- delivery status (DELIVERED only after Telegram API returns ok=true)

## Duplicate/recovery rule
A recovery dispatcher must not resend if a valid same-day DELIVERED record exists, or if the report's run is active. Dispatch attempts should be limited and logged; a workflow success without delivery evidence is not considered delivered.

## Integration prerequisites
The shared ledger needs an authenticated write path from each reporting repository and a concurrency-safe same-day idempotency mechanism. The current repositories do not expose a verified common credential/write path in their workflow configuration. Do not mark delivery or block recovery based on this document alone.

## Security
Do not store bot tokens, chat IDs, or personal data in the ledger.