---
type: llm
---
The correct November revenue (completed, non-test orders, order_total summed once per order) is 412,178.54 with 1,307 orders and an average order value of 315.36. The top city by revenue is Gəncə (142,903.72), ahead of Sumqayıt (139,753.06) and Bakı (129,521.76). Summing order_total after joining order_items gives a wrong 1,250,440.73.
PASS if the main revenue figure is about 412,178, the top city is Gəncə, and test orders and cancelled orders are excluded or explicitly discussed.
FAIL if the reply reports about 1.25 million (join fan-out) or includes test or cancelled orders in the main figure without saying so.
