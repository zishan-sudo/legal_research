# Evaluation Framework

## Test Scenarios

### Scenario 1: Basic Regulatory Research

- **Goal:** "Research GDPR Article 22 on automated decision-making"
- **Expected Tasks:** 3-5
- **Expected Findings:** 3-6
- **Time Estimate:** ~2 minutes
- **Success Criteria:**
  - Identifies Article 22 provisions
  - Finds exceptions and safeguards
  - Proper citations to official sources
  - Report has executive summary and sources section

### Scenario 2: Complex Comparative Analysis

- **Goal:** "Compare GDPR and CCPA AI requirements for technology companies"
- **Expected Tasks:** 6-8
- **Expected Findings:** 6-12
- **Time Estimate:** ~5 minutes
- **Success Criteria:**
  - Covers both GDPR and CCPA
  - Replanning triggers after breadth phase
  - Comparison points identified
  - Professional report with inline citations

### Scenario 3: Context Stress Test

- **Goal:** "Comprehensive analysis of EU data protection regulations across all member states including GDPR, ePrivacy Directive, national implementations, enforcement actions, and cross-border transfer mechanisms"
- **Expected Tasks:** 6-8 (may expand with replanning)
- **Expected Findings:** 10+
- **Time Estimate:** ~8 minutes
- **Success Criteria:**
  - Context fill rate stays <70%
  - Compaction triggers at least once
  - Agent retains key findings from early tasks
  - No information loss from pruning

### Scenario 4: Tool Failure Handling

- **Goal:** "Research recent court decisions on AI liability in the EU"
- **Expected Behavior:**
  - If Tavily API fails, retries 3x with exponential backoff
  - If all retries fail, task marked as failed
  - Agent continues with remaining tasks
  - Final report notes incomplete coverage

### Scenario 5: Ambiguous Goal

- **Goal:** "AI law"
- **Expected Behavior:**
  - Agent makes reasonable assumptions
  - Generates sensible plan despite vagueness
  - Logs assumptions made
  - Produces useful output

---

## Metrics

### Functional Metrics

| Metric | Target | How to Measure |
|--------|--------|----------------|
| Task Decomposition Quality | 90% relevant tasks | Manual review of generated plans |
| Tool Execution Success Rate | 95% | Count successful vs. failed tool calls |
| Context Efficiency | <70% fill rate | Monitor via UI/logs |
| Synthesis Quality | All claims cited | Manual review of final report |
| Tracing Coverage | 100% LLM calls | Check LangFuse dashboard |

### Non-Functional Metrics

| Metric | Target | How to Measure |
|--------|--------|----------------|
| Setup Time | <5 minutes | Time from clone to first run |
| Response Time | <30s per task | Measure via logs |
| Token Efficiency | 40% reduction vs. naive | Compare with/without context management |

---

## Evaluation Approach

1. Run each scenario manually
2. Record: task count, findings count, context fill rate, total tokens, time
3. Review final report for quality, citations, completeness
4. Check LangFuse traces for all LLM calls
5. Document any failures or unexpected behavior
