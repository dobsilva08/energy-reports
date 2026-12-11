"""Pure decision policy for Energy contingency recovery."""

def classify_receipt(receipt):
    """Return (decision, explanation) without performing network or dispatch actions."""
    if not isinstance(receipt, dict) or not receipt:
        return "UNKNOWN", "missing or unreadable receipt"

    status = str(receipt.get("status", "")).upper()
    if status == "DELIVERED":
        return "SKIP_DELIVERED", "receipt confirms complete delivery"
    if status == "PARTIAL":
        return "PARTIAL_HOLD", "partial delivery requires manual/selective review"
    if status != "FAILED":
        return "UNKNOWN", "receipt status is not authoritative"

    delivered = receipt.get("delivered_assets", receipt.get("delivered_components", []))
    evidence = receipt.get("delivery_evidence", [])
    if delivered or evidence:
        return "PARTIAL_HOLD", "FAILED receipt contains delivery evidence"
    return "RECOVERY_ELIGIBLE", "explicit FAILED receipt has no delivery evidence"

def is_preview_run(run):
    """Identify validation-only manual runs that must not affect delivery recovery."""
    return (
        isinstance(run, dict)
        and run.get("event") == "workflow_dispatch"
        and "preview" in str(run.get("display_title", "")).lower()
    )


def is_contingency_attempt(run):
    """Only a deliberately named contingency dispatch blocks later windows."""
    return (
        isinstance(run, dict)
        and run.get("event") == "workflow_dispatch"
        and "contingency" in str(run.get("display_title", "")).lower()
    )
