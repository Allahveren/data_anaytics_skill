# CAP / INFORMS Analytics Framework

Source: INFORMS, CAP-Pro exam blueprint and 2024 CAP exam blueprint (certifiedanalytics.org). Task statements below are paraphrased. INFORMS states the framework is **not a checklist**: work is iterative and stages overlap.

## Credential family (as of 2026)
- **CAP-Essentials**: early career, foundational knowledge.
- **CAP-Pro**: practitioners who own analytics projects end to end (recommended 2+ years, at least one end-to-end project). 105-120 multiple-choice questions (100 scored), 3 hours, valid 5 years.
- **CAP-Expert**: leads teams and analytics strategy.
All three are administered by INFORMS and ANAB-accredited.

## Domains and weights

| # | Domain | CAP-Pro weight | 2024 blueprint / CAP-Expert |
|---|---|---|---|
| I | Business Problem (Question) Framing | 17% | 16% |
| II | Analytics Problem Framing | 15% | 17% |
| III | Data | 19% | 21% |
| IV | Methodology (Approach) Selection | 15% | 13% |
| V | Analytics/Model Development | 15% | 16% |
| VI | Deployment | 10% | 10% |
| VII | Analytics Solution Lifecycle Management | 9% | 7% |

## Task statements (use these ids in decision_log.md)

### I. Business Problem Framing
- 1.1 Obtain or receive an initial business problem statement.
- 1.2 Identify all stakeholders and their perspectives.
- 1.3 Determine whether the problem is amenable to an analytics solution.
- 1.4 Refine the problem statement until clear and concise.
- 1.5 Define an initial business case (benefits, costs, value).
- 1.6 Obtain sponsor agreement and stakeholder alignment on the problem statement.

### II. Analytics Problem Framing
- 2.1 Reformulate the business problem as an analytics problem.
- 2.2 Develop a proposed set of drivers/inputs and relationships to outputs.
- 2.3 State the assumptions related to the analytics problem.
- 2.4 Define the key metrics of success.
- 2.5 Identify baseline performance of the current state.
- 2.6 Identify risks and mitigation strategies.
- 2.7 Obtain sponsor and stakeholder alignment on the analytics framing.

### III. Data
- 3.1 Identify and prioritize data needs.
- 3.2 Identify and analyze data sources and structures.
- 3.3 Create a data management plan (storage, access, security, retention).
- 3.4 Acquire data.
- 3.5 Clean, harmonize, transform, merge and validate data.
- 3.6 Assess data quality; identify relationships in the data.
- 3.7 Document and report data findings.
- 3.8 Validate and update the business and analytics problem statements.

### IV. Methodology Selection
- 4.1 Identify available and appropriate methods/techniques.
- 4.2 Evaluate and select methods given resources and data.
- 4.3 Understand the technical solution architecture.
- 4.4 Evaluate and select the technology stack.

### V. Analytics/Model Development
- 5.1 Design the model structure.
- 5.2 Build one or more appropriate models.
- 5.3 Run, verify and evaluate model performance and outputs.
- 5.4 Calibrate the model and data with client input.
- 5.5 Integrate multiple models if needed.
- 5.6 Document and communicate findings, assumptions, limitations, constraints.

### VI. Deployment
- 6.1 Perform business validation of the solution.
- 6.2 Deliver a business validation report.
- 6.3 Obtain sponsor and stakeholder agreement to deploy.
- 6.4 Create solution requirements (model, usability, system, business).
- 6.5 Support implementation and testing of the production system.
- 6.6 Support deployment validation and verification, including production data flows.

### VII. Lifecycle Management
- 7.1 Track solution performance.
- 7.2 Recalibrate and maintain the solution.
- 7.3 Support training activities.
- 7.4 Validate the business case over time.
- 7.5 Analyze side effects over time.
- 7.6 Ensure documentation is complete and maintained.

## Mapping to the skill

| Domain | Stage | Main outputs |
|---|---|---|
| I | 1 | 01_problem_statement.md |
| II | 2 | 02_analytics_framing.md, metric_definitions.md |
| III | 3 | 03_data_report.md, data_dictionary.csv, cleaned data |
| IV | 4 | 04_methodology.md |
| V | 5 | 05_model_report.md, code, charts |
| VI | 6 | 06_validation_report.md, report.xlsx / report.pdf |
| VII | 7 | 07_monitoring_plan.md, monitor_config.json |
| all | all | decision_log.md |

## Related frameworks
CRISP-DM (Business understanding, Data understanding, Data preparation, Modeling, Evaluation, Deployment) maps onto domains I-II, III, III, IV-V, VI-part, VI. CAP adds explicit stakeholder alignment, methodology selection as its own step, and lifecycle management.
