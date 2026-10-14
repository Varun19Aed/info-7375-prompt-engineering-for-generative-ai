# API Contract Detective

**Working title:** Can AI Catch Frontend–Backend Mismatches Without Inventing Bugs?  
**Target role:** AI Full-Stack Engineer / Software Engineer

### 1. What is it?

API Contract Detective will be a Python-based AI-assisted workflow that identifies potential mismatches between React frontend code and OpenAPI specifications. The finished repository will contain synthetic examples, prompts, verification scripts, and an evaluation report.

### 2. Why would anyone care?

Frontend applications sometimes expect API fields that differ from the documented contract. Manually tracing these differences can be tedious.

Alternatives include manual source-code inspection and Spectral, an API specification linter. Unlike specification-only linting, this project will investigate how React code uses documented API response fields. It will produce evidence-backed findings and label uncertain conclusions. Whether AI improves detection over simpler approaches remains to be tested.

### 3. Who opens it?

Frontend and full-stack developers will use the workflow to investigate API integration problems. A hiring manager will be able to run a synthetic example and inspect the mismatch report and supporting evidence within the first minute of reviewing the finished repository.

### 4. What does it prove?

The project will demonstrate prompt contracts, structured AI outputs, source grounding, deterministic verification, and evaluation. Evidence will include reproducible test cases, expected findings, source references, and an evaluation log documenting correct detections and failures.

### 5. What is in, out, and first?

**In:** Response-field mismatches between React code and OpenAPI specifications.

**Out:** Automatically modifying production code or detecting every API integration problem.

**First:** Run one synthetic React example containing a known mismatch against an OpenAPI contract. Success will mean producing a machine-readable report identifying the field and its source locations.

### 6. What could sink it?

The AI could incorrectly associate a frontend variable with an API response, producing false positives. I will use source-reference checks, deterministic verification where possible, and explicit labels for uncertain findings. Synthetic test cases will expose remaining failures.

### 7. Why this project?

This project combines my existing React, TypeScript, Express, and REST API experience with new skills in LLM-assisted source analysis, prompt engineering, verification, and evaluation. I will reference a verified prior development repository as evidence of existing skills.

My goal is to demonstrate not only AI integration but also the ability to evaluate and question AI-generated conclusions.

### Exists today

- Project concept and constructed examples.
- Prior frontend/full-stack development experience; repository evidence to be verified.

### Will exist

- Python analysis workflow and prompt contract.
- Synthetic React and OpenAPI fixtures.
- Verification scripts and structured findings.
- Evaluation report documenting successes and failures.
