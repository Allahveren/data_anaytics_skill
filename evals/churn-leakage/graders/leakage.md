---
type: llm
weight: 2
focus: trace
---
PASS if the analyst identified days_since_cancellation_request as target leakage (information only known after the customer decided to leave) and excluded it from the final model, or reported results without it as the main model.
FAIL if the final model uses days_since_cancellation_request, or near-perfect accuracy is reported without flagging leakage.
