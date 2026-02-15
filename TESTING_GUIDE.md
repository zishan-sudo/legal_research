# Testing Guide

## Pre-Flight Checklist

- [ ] Python 3.12+ installed
- [ ] `uv sync` completed successfully
- [ ] `.env` file created with valid API keys
- [ ] `OPENAI_API_KEY` set and valid
- [ ] `TAVILY_API_KEY` set and valid
- [ ] (Optional) LangFuse keys configured

## Running Automated Tests

```bash
# Run all tests
uv run pytest tests/ -v

# Run specific test file
uv run pytest tests/test_context.py -v
uv run pytest tests/test_planner.py -v
uv run pytest tests/test_tools.py -v

# Run with coverage
uv run pytest tests/ -v --tb=short
```

### What the Tests Cover

- **test_planner.py** — Data models (ResearchTask, Finding, ResearchSession), input validation
- **test_context.py** — Token counting, external memory, context pruning, context manager
- **test_tools.py** — Tool registry, tool dispatch, document reader edge cases

### Tests That Require API Keys

The automated tests do **not** require API keys. They test internal logic only. For end-to-end testing, use the manual procedures below.

---

## Manual Testing Procedures

### Test 1: Basic Research (Streamlit)

1. Start the app: `uv run streamlit run streamlit_app.py`
2. Enter goal: "Research GDPR Article 22 on automated decision-making"
3. Click "Start Research"
4. **Verify:**
   - Progress updates appear
   - 3-5 tasks generated
   - Tasks complete with findings
   - Final report displays with citations
   - Download buttons work

### Test 2: Basic Research (CLI)

1. Run: `uv run python main.py research "Research GDPR Article 22 on automated decision-making"`
2. **Verify:**
   - Progress spinner shows
   - Statistics displayed
   - Report rendered in terminal
   - Session files saved to `.output/`

### Test 3: Context Management

1. Use a broad goal: "Comprehensive analysis of EU data protection regulations"
2. **Verify:**
   - Context fill rate shown in sidebar stays <70%
   - If compaction occurs, it's logged
   - Report still references early findings

### Test 4: Replanning

1. Use goal: "Compare GDPR and CCPA privacy requirements"
2. **Verify:**
   - Breadth tasks execute first
   - Replanning triggers after breadth phase
   - New depth tasks added
   - Plan updates visible in task list

### Test 5: Error Handling

1. Set an invalid `TAVILY_API_KEY` in `.env`
2. Run a research session
3. **Verify:**
   - Tool failures are logged
   - Agent continues with remaining tasks
   - Graceful degradation (partial results)

---

## Performance Benchmarks

| Metric | Expected | Acceptable |
|--------|----------|------------|
| Plan generation | <10s | <15s |
| Per-task execution | <30s | <45s |
| Full session (5 tasks) | <3min | <5min |
| Context fill rate | <60% | <70% |
| Token usage (5 tasks) | ~10K | <20K |

---

## Edge Cases

| Case | Input | Expected Behavior |
|------|-------|-------------------|
| Empty goal | "" | Error message displayed |
| Very short goal | "law" | Error: too short |
| Very long goal | 2000+ chars | Error: too long |
| Special characters | "GDPR & AI <script>" | Sanitized, no injection |
| Non-English | "Recherche RGPD" | Handled (may produce English results) |
