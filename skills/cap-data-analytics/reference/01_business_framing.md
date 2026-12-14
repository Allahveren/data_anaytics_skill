# Stage 1: Business problem framing (Domain I)

Goal: a clear, agreed statement of the business problem before any analysis. Wrong framing is the most common root cause of failed analytics and AI projects.

## How to ask: smart intake
Read the data and memory first, infer the answers below, show them in one block for confirmation, and ask at most 3 questions about what you could not infer and what would change the analysis. Offer "continue with these assumptions". The list below is what you need to know, not a questionnaire to send.

## What you need to know
1. **Decision:** What decision or action will this analysis inform? What would you do differently depending on the answer?
2. **Owner:** Who makes that decision (sponsor)? Who else is affected (stakeholders)?
3. **Symptom vs problem:** What exactly did you observe? (e.g. "Q3 sales down 12% vs Q2") Is that the problem or a symptom?
4. **Size:** How big is it in money, units, customers? How was it measured?
5. **Time:** By when is the answer needed? One-off or recurring?
6. **Success:** What would a useful answer look like? What would make you say "this was worth it"?
7. **Constraints:** Budget, tools, data access, regulations, politics.
8. **History:** What has been tried already? What do people believe the cause is?

## Is it amenable to analytics? (1.3)
Yes when: data exists or can be collected, the outcome is measurable, there is a decision to inform.
No or not yet when: the answer is a value judgment, no data and no way to get it, the decision is already made, or the cost of analysis exceeds the value.
If not amenable, say so and suggest what would make it so (e.g. start collecting X).

## Stakeholder map (1.2)
For each stakeholder: role, interest, influence (H/M/L), what they believe, what they need from the result. Watch for conflicting definitions of the same metric.

## Initial business case (1.5)
- Value if solved (estimate, with assumption).
- Cost of the analysis (time, data, tools).
- Cost of being wrong (false positive vs false negative).
- Rough ROI or a qualitative justification.

## Good problem statement
One paragraph: **who** needs to decide **what**, **by when**, because of **what observed situation**, measured **how**, with success meaning **what**.
Bad: "Analyse sales data." Good: "Regional managers need to decide by 15 January which stores get extra stock in Q1, because Q3 sales fell 12% vs Q2 (POS data); success = identifying the stores/categories responsible for at least 80% of the drop."

## Gate (1.6)
Show the statement and ask: "Is this the right problem? Anything missing or wrong?" Log approval in decision_log.md as [1.6]. If metric definitions or stakeholders came from memory, say so, so the person can correct stale knowledge.
