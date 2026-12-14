# Integrity gate

| Situation | Result |
|---|---|
| `claim_type: allegation`, footage not actual or archive, or `verified_context` not true | blocked, window is an error-level gap |
| `claim_type: specific_event`, context unverified | warning plus `verify_context_with_source` |
| `claim_type: specific_event`, stock, reconstruction or AI footage | warning plus a disclosure treatment |
| `footage_kind: reconstruction` or `ai_generated`, any claim | disclosure treatment |
| `rights: restricted` | blocked |
| `rights: unknown` or missing | warning plus `confirm_rights_before_delivery` |
| `watermark` defect | blocked (undeliverable) |

The gate depends on what the editor declares. It cannot detect a mislabelled clip. A rights field of `cleared` means "I hold a licence", not that the tool has seen one.
