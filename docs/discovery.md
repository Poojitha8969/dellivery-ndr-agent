# Dellivery NDR Rescue Pilot — Discovery (≤2 pages)

## Users and workflow
- **Customer/recipient:** COD customer whose delivery failed; may respond in English, Hindi (Devanagari), Hinglish (Roman), or Tamil.
- **NDR desk (Fatima/team):** spreadsheet-driven outbound calls; currently reaches ~35%, often after return processing begins. Needs queues, conversation context, takeover and a clear handoff.
- **Ops head (Ritu):** wants measurable rescue, RTO reduction, cost per rescued shipment and safe brand-level controls.
- **TMS engineer (Karan):** NDR feed is paginated (50/page); webhook drops events, so poll is required. API has 30 RPM/key, transient 500s, idempotency-key dedupe on writes, pincode serviceability endpoint.

## Problem and success
Brief says ~18% COD first-attempt failure; current pilot-brand RTO baseline 31%. Manual reach is ~35%. Each RTO costs ₹150–₹200.
4-week target: RTO below 24%, re-attempt success >70%, median resolution <2 hours. Operational pilot target: initiate contact within 30 minutes of NDR.
Dashboard measures: NDRs ingested, contact initiated, customer reply, resolved, rescued, RTO-confirmed, opt-outs, takeover, median resolution time, estimated cost/rescued.

## Scope
- Poll paginated open NDRs; webhook-compatible ingestion path.
- Explain delivery failure in the customer's language and offer only configured actions.
- Collect and validate a reattempt date/slot (today–3 days, no Sunday), address (house/line, landmark, serviceable pincode), prepaid request, or explicit RTO/refusal.
- Confirm action, write to TMS safely, timeline every state transition, one reminder maximum, handoff to desk.
- Ops console: filters, per-shipment transcript/timeline, takeover, metrics.
- Eval hook endpoints and sample conversation outcome harness.

## Non-scope
- Refunds, discounts, free delivery promises; autonomous negotiation.
- Making delivery guarantees, payment collection/card handling, courier dispatch.
- Third-party LLM processing of phone/address. This implementation uses deterministic multilingual templates and rule-based extraction; any later model must receive masked/redacted data only.
- Production WhatsApp delivery: pilot uses a local web chat simulator; deploy a real channel adapter (WhatsApp provider/Twilio) separately.

## Risks and mitigigations
- **Duplicate reattempt on lost write response:** stable Idempotency-Key per shipment+action; persist pending intent before request; on uncertain timeout/5xx query shipment state/timeline before retry; reconcile instead of blindly repeating.
- **TMS flakiness/rate limit:** shared 30-RPM token spacing, bounded exponential backoff+jitter, Retry-After handling, pagination and cursor/page checkpoint.
- **Wrong address/pincode:** require line1, landmark, 6-digit pincode; validate serviceability before write; never invent missing fields.
- **Language or intent misclassification:** conservative rules, ask clarification, offer human takeover; evaluate all 300 labeled examples.
- **PII leakage:** mask phone and address in application logs; don't send raw PII to an LLM; secure database and restrict console access in production.
- **Consent/STOP:** opt-out endpoint immediately, persist suppression locally, no further outbound messages.
- **Abuse / fraud / “never ordered”:** politely close or mark RTO when explicit; no argument or repeated outreach.
- **False promises / Sundays / invalid slot:** allow-list actions, validate dates and slots server-side, confirm only after TMS success.
