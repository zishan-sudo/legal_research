# Product Requirements Document (PRD) v2.0
## Legal Research Assistant - AI Agent Take-Home Task

**Version:** 2.0  
**Date:** February 14, 2026  
**Author:** Senior AI Engineer Candidate  
**Target:** Libra (Wolters Kluwer) - AI Engineering Take-Home Assignment

---

## Executive Summary

Build a **single-agent legal research assistant** with **Streamlit UI** that decomposes complex research goals into structured tasks, executes them using real tools with **LangFuse tracing**, and synthesizes findings into comprehensive reports. The system demonstrates production-grade context management, deep research agent patterns, and clean agent loop design without framework dependencies.

**Time Budget:** 4-6 hours  
**Constraint:** No agent frameworks (LangChain, LangGraph, AutoGen, CrewAI)  
**Key Updates v2.0:**
- **OpenAI GPT-5.2** as primary LLM (replacing Claude)
- **LangFuse** integration for complete observability
- **Streamlit UI** as primary interface (CLI as fallback)
- **Comprehensive testing guide** with automated scenarios
- **Example transcript** included

---

## Business Context

### Target Company: Libra (Wolters Kluwer)
- **Domain:** Legal AI assistant software
- **Acquired by:** Wolters Kluwer (November 2025, $105M)
- **Product Focus:** AI-powered legal research and document analysis
- **Team Need:** Senior AI Engineers who understand agentic systems, context management, and production reliability

### Strategic Alignment

This take-home demonstrates:
1. Understanding of legal domain workflows
2. Ability to build practical agentic systems from scratch
3. Production engineering mindset (context management, reliability, evaluation)
4. Trade-off awareness and time-constrained delivery
5. **Modern observability practices** (LangFuse tracing)
6. **User-friendly interface design** (Streamlit)

---

## Problem Statement

Legal professionals need to conduct multi-step research tasks that require:
- Breaking down complex questions into actionable sub-tasks
- Gathering information from multiple sources
- Synthesizing findings with proper attribution
- Managing context efficiently across long research sessions

### Current Pain Points
- Manual research is time-intensive and error-prone
- Existing tools lack transparency in reasoning
- Context limits in LLMs prevent deep research
- No clear audit trail of research steps
- **Limited observability** into agent decision-making
- **Poor user experience** for monitoring progress

---

## Goals & Success Metrics

### Primary Goals

1. **Demonstrate Agent Loop Mastery** (45% of evaluation)
   - Goal → structured plan → execution → synthesis
   - Tool integration with at least one real external tool
   - Transparent logging of agent decisions
   - **Full LangFuse tracing** of all LLM calls

2. **Show Context Engineering Excellence** (35% of evaluation)
   - Efficient context management strategy
   - Avoid prompt bloat in multi-step workflows
   - Handle conversations that exceed typical context windows

3. **Prove System Thinking** (20% of evaluation)
   - Clear evaluation framework
   - Ability to explain design trade-offs
   - Production-ready code structure
   - **Interactive UI** for better UX

### Success Metrics

**Functional Metrics:**
- **Task Decomposition Quality:** 90% of generated sub-tasks are relevant and actionable
- **Tool Execution Success Rate:** 95% successful tool calls
- **Context Efficiency:** Maintain <70% context fill rate across 10+ tool calls
- **Synthesis Quality:** Generated reports include proper source attribution and no hallucinations
- **Tracing Coverage:** 100% of LLM calls captured in LangFuse
- **UI Responsiveness:** Real-time updates in Streamlit with <2s latency

**Non-Functional Metrics:**
- **Code Quality:** Type-hinted, documented, follows Python best practices
- **Setup Time:** <5 minutes from clone to first run
- **Response Time:** <30 seconds per task execution (excluding tool latency)
- **Token Efficiency:** 40% token reduction through context management vs. naive approach

---

## Target Users & Use Cases

### Primary Persona: Legal Researcher

**Profile:**
- Needs to research complex legal topics quickly
- Values accuracy and source attribution
- Requires audit trail for compliance
- Works with GDPR, contracts, case law, regulations

### Use Cases

#### Use Case 1: Regulatory Compliance Research

**Goal:** Research GDPR requirements for AI systems in healthcare

**Expected Flow:**
1. System breaks into: GDPR AI provisions, healthcare-specific rules, compliance checklists
2. Executes web searches for current regulations
3. Synthesizes requirements with citations
4. **Displays progress in real-time Streamlit UI**
5. **All LLM calls traced in LangFuse**
6. Produces structured report

**Success Criteria:**
- Identifies key GDPR articles (e.g., Article 22 on automated decisions)
- Finds healthcare-specific guidance (e.g., from EDPB)
- Cites official sources (EUR-Lex, government sites)
- Produces actionable compliance checklist
- **User can monitor progress live**
- **Traces are accessible in LangFuse dashboard**

#### Use Case 2: Case Law Analysis

**Goal:** Find precedents on employment contract non-compete clauses in Germany

**Expected Flow:**
1. Breadth: General overview of German non-compete law
2. Depth: Recent court decisions, enforceability criteria
3. Synthesis: Summary with case citations

**Success Criteria:**
- Finds relevant court decisions
- Extracts key legal principles
- Provides proper case citations

#### Use Case 3: Long Research Session (Context Management Test)

**Goal:** Multi-part research requiring 15+ tool calls

**Expected Flow:**
1. System maintains context efficiency
2. Prunes stale tool outputs
3. Retains critical findings
4. Completes without context overflow

**Success Criteria:**
- Context fill rate stays <70%
- Agent remembers findings from early tasks
- No information loss from pruning

---

## Scope

### In Scope (MVP for 4-6 hours)

#### Core Agent Loop
- ✅ Goal → structured task plan (JSON format)
- ✅ Task execution with state tracking
- ✅ Dynamic replanning (1-2 iterations max)
- ✅ Final synthesis with citations

#### Context Management
- ✅ Token counting and monitoring
- ✅ Proactive context pruning at 70% fill
- ✅ Pinned context (goal, current task, recent findings)
- ✅ External memory store for archived results
- ✅ File-based context for large tool outputs

#### Tools
- ✅ Web search (Tavily API) - primary tool
- ✅ Web page reader (simple URL scraping with BeautifulSoup)
- ✅ Context file reader (for retrieving archived content)

#### Planning Strategy
- ✅ Single-agent multi-role design (Planner → Worker → Synthesizer)
- ✅ Breadth-first then depth-first task ordering
- ✅ Task dependencies and milestone tracking

#### User Interface (NEW in v2.0)
- ✅ **Streamlit web UI** - primary interface
  - Real-time progress tracking
  - Interactive task visualization
  - Live LLM call monitoring
  - Downloadable reports
- ✅ **CLI interface** (Click/Typer) - fallback option
- ✅ Structured logging with timestamps
- ✅ Progress indicators

#### Observability (NEW in v2.0)
- ✅ **LangFuse integration**
  - Trace all LLM calls
  - Track token usage per task
  - Monitor latency and performance
  - Session-based organization
- ✅ **LLM Provider: OpenAI GPT-5.2**
  - Model: `gpt-5.2` (128K context window, native reasoning)
  - Temperature: 0.7 for planning/synthesis, 0.2 for extraction
  - Native JSON mode support

#### Documentation
- ✅ README with architecture explanation
- ✅ EVALUATION.md with test scenarios
- ✅ **TESTING_GUIDE.md** with automated test instructions (NEW)
- ✅ **Example session transcript** (NEW)
- ✅ Demo video (3-5 minutes)

### Out of Scope (Future Work)

**Not Implementing:**
- Web UI Dashboard (beyond Streamlit)
- Persistent database (use in-memory only)
- True multi-agent orchestration
- Graph RAG (Graphiti)
- Vector similarity search
- Authentication/user management
- Advanced error recovery (basic retry only)
- Streaming responses (batch mode for MVP)
- Cost tracking/rate limiting

**Mentioned as Future Enhancements in README:**
- Graph-based memory (Graphiti) for entity relationships
- Hybrid vector + graph retrieval
- Persistent sessions (resume capability)
- Advanced verification (multi-source cross-checking)
- Production observability (metrics, alerts)

---

## User Stories

### Epic 1: Goal Decomposition

**US-001:** As a user, I want to input a high-level research goal and receive a structured plan
- **Acceptance Criteria:**
  - System generates 3-8 actionable sub-tasks
  - Tasks are ordered logically (breadth → depth)
  - Each task has: ID, description, dependencies, type (breadth/depth)
  - Plan displayed in **Streamlit UI** with interactive visualization
  - **LangFuse trace** captured for planning LLM call
- **Priority:** P0 (Must Have)

**US-002:** As a user, I want the agent to dynamically adjust the plan based on findings
- **Acceptance Criteria:**
  - After breadth phase, system can add depth tasks
  - Can remove tasks that become irrelevant
  - Limited to 1-2 replanning iterations
  - Replanning is logged transparently
  - **UI updates** show plan changes in real-time
- **Priority:** P0 (Must Have)

### Epic 2: Task Execution

**US-003:** As a user, I want the agent to execute tasks using real tools
- **Acceptance Criteria:**
  - Web search returns current information
  - Results are parsed and structured
  - Tool failures are handled gracefully (retry + fallback)
  - Each execution logged with: tool name, input, output summary
  - **Streamlit UI** shows live tool execution status
- **Priority:** P0 (Must Have)

**US-004:** As a user, I want to see progress as tasks execute
- **Acceptance Criteria:**
  - **Streamlit UI** shows current task being executed
  - Progress indicator (e.g., "Task 3/7")
  - Intermediate findings displayed in real-time
  - **LangFuse dashboard** accessible for detailed traces
- **Priority:** P0 (Must Have)

### Epic 3: Context Management

**US-005:** As a user, I want the agent to handle long research sessions without context overflow
- **Acceptance Criteria:**
  - System monitors token usage continuously
  - Automatically prunes context at 70% fill rate
  - Always retains: goal, current task, recent findings
  - Archived content retrievable on-demand
  - **UI displays** context fill percentage
- **Priority:** P0 (Must Have)

**US-006:** As a user, I want large tool outputs stored efficiently
- **Acceptance Criteria:**
  - Outputs >1000 tokens converted to file references
  - Summary included in main context
  - Agent can read full content if needed (via tool call)
- **Priority:** P1 (Nice to Have)

### Epic 4: Synthesis & Output

**US-007:** As a user, I want a final research report with proper citations
- **Acceptance Criteria:**
  - Structured report format (Markdown)
  - All claims attributed to sources
  - Source URLs included
  - Executive summary + detailed sections
  - **Downloadable** from Streamlit UI (MD, PDF, TXT)
- **Priority:** P0 (Must Have)

**US-008:** As a user, I want to review the research audit trail
- **Acceptance Criteria:**
  - Structured log file (JSON) with all steps
  - Includes: tasks, tool calls, findings, replanning decisions
  - Timestamps for each event
  - **LangFuse traces** provide detailed LLM interaction history
  - **Streamlit UI** shows session summary
- **Priority:** P0 (Must Have)

---

## Technical Constraints

### Hard Requirements

1. **No Agent Frameworks:** Cannot use LangChain, LangGraph, AutoGen, CrewAI
2. **Single Process:** Must run as one Python process
3. **Time Budget:** 4-6 hours total implementation time
4. **Real Tools:** At least one external tool (web search) required

### Soft Requirements

1. **LLM:** OpenAI GPT-5.2 (`gpt-5.2`) with 128K context window and native reasoning
2. **Python Version:** 3.10+
3. **Type Safety:** Use type hints throughout
4. **Logging:** Structured logging (JSON or structured text)
5. **Observability:** LangFuse integration for all LLM calls
6. **UI Framework:** Streamlit for web interface

### Dependencies

**Minimize external dependencies:**
- Use standard library where possible
- Pin versions in `requirements.txt`
- Document all API requirements (OpenAI, Tavily, LangFuse)

---

## Non-Functional Requirements

### Performance
- **Response Time:** <30 seconds per task (excluding tool latency)
- **Token Efficiency:** <70% context fill throughout session
- **Startup Time:** <2 seconds (CLI/Streamlit ready)
- **UI Responsiveness:** <2s update latency in Streamlit

### Reliability
- **Tool Failure Handling:** Retry 3x with exponential backoff
- **Graceful Degradation:** Continue execution even if one task fails
- **Data Validation:** Validate all tool outputs before processing

### Maintainability
- **Code Structure:** Clear separation of concerns (agent, tools, LLM, context)
- **Documentation:** Docstrings for all public functions
- **Type Safety:** Type hints on all function signatures
- **Testing:** Test scenarios documented in EVALUATION.md + TESTING_GUIDE.md

### Security
- **API Keys:** Never commit to git, use `.env` file
- **Input Validation:** Sanitize all user inputs
- **Output Escaping:** Escape special characters in outputs

---

## Design Principles

### 1. Simplicity Over Complexity
- Single-agent design mimicking multi-agent patterns
- Minimal dependencies
- Clear, readable code over clever abstractions

### 2. Production Mindset
- Type safety, error handling, logging
- Configuration management
- Evaluation framework built-in
- **Observability-first** design with LangFuse

### 3. Transparency
- Every agent decision logged
- Clear reasoning chain
- Source attribution on all facts
- **Real-time visibility** in Streamlit UI

### 4. Efficiency
- Proactive context management
- Token counting everywhere
- Lazy loading of large content

### 5. Pragmatism
- Time-boxed implementation
- Document trade-offs explicitly
- Identify future work clearly

---

## Deliverables Checklist

### Code
- ✅ Source code in public GitHub repository
- ✅ Clean project structure (`agent/`, `tools/`, `llm/`, `ui/`, `utils/`)
- ✅ `requirements.txt` with pinned versions
- ✅ `.env.example` for API keys (OpenAI, Tavily, LangFuse)
- ✅ Type hints throughout
- ✅ Docstrings on key functions

### Documentation
- ✅ **README.md** with:
  - Architecture explanation
  - Setup instructions
  - Usage examples (Streamlit + CLI)
  - Context management strategy
  - Tools integrated
  - LangFuse setup guide
  - Future enhancements
- ✅ **EVALUATION.md** with:
  - 3-5 test scenarios
  - Success criteria per scenario
  - Metrics definition
  - Evaluation approach
- ✅ **TESTING_GUIDE.md** (NEW) with:
  - Automated test setup
  - Manual test procedures
  - Performance benchmarks
  - Edge case validation
- ✅ **Example session transcript** (Markdown) (NEW)
- ✅ Demo video (3-5 minutes)

### Testing
- ✅ Manual testing of 3-5 scenarios
- ✅ Document test results
- ✅ Edge case handling validated
- ✅ LangFuse traces for all test runs

---

## Success Criteria & Evaluation Rubric

### Context & Prompt Engineering (35%)

**Excellent (90-100):**
- Clear, concise prompts with structured outputs
- Sophisticated context pruning (multi-strategy)
- Token usage monitored and optimized
- Maintains performance at high context fill rates
- **LangFuse traces** show optimal token usage

**Good (70-89):**
- Clear prompts with good structure
- Basic context management (sliding window)
- Some token optimization

**Acceptable (50-69):**
- Working prompts, functional
- Minimal context management
- No major prompt bloat issues

### Agent Loop & Tool Use (45%)

**Excellent (90-100):**
- Sophisticated planning (breadth → depth, dependencies)
- Dynamic replanning based on findings
- Multiple real tools integrated
- Excellent error handling
- Transparent, structured logging
- **Complete LangFuse tracing**
- **Streamlit UI** with real-time updates

**Good (70-89):**
- Clear goal → tasks → execution flow
- At least one real tool working
- Basic replanning or adaptation
- Good logging

**Acceptable (50-69):**
- Basic linear execution
- One tool integrated
- Minimal adaptation
- Some logging

### Evaluation & Communication (20%)

**Excellent (90-100):**
- Comprehensive evaluation framework
- Clear success metrics
- Excellent README and documentation
- Thoughtful discussion of trade-offs
- Professional demo video
- **TESTING_GUIDE.md** with automated tests
- **Example transcript** included

**Good (70-89):**
- 3-5 test scenarios defined
- Clear README
- Good explanation of approach
- Decent demo

**Acceptable (50-69):**
- Basic evaluation approach
- Working README
- Can explain system

---

## Open Questions & Decisions

### Resolved Decisions

1. **Use single-agent multi-role design** (not true multi-agent)
2. **Legal research domain** aligns with Libra
3. **Tavily API** for web search (better than SerpAPI for this use case)
4. **OpenAI GPT-5.2** as LLM (replaces Claude 3.5 Sonnet) ✅ v2.0
5. **LangFuse** for observability (production-grade tracing) ✅ v2.0
6. **Streamlit UI** as primary interface (better UX than CLI alone) ✅ v2.0
7. No Graph RAG (time constraint, mention as future work)

### To Be Decided During Implementation

1. Exact prompt templates (refine during testing)
2. Token thresholds for file conversion (test with real data)
3. Number of replanning iterations (1 or 2 max)
4. Retry logic parameters (3x with exponential backoff?)
5. **Streamlit layout** (sidebar vs. tabs vs. single page)
6. **LangFuse project structure** (traces, sessions, users)

---

## Timeline & Milestones

### Hour 0-1: Setup & Planning (60 min)
- Project structure created
- Dependencies installed (`openai`, `langfuse`, `streamlit`, `tavily`, etc.)
- Basic Streamlit scaffold working
- API keys configured (OpenAI, Tavily, LangFuse)

### Hour 1-2.5: Core Agent Loop (90 min)
- Planner implemented (goal → tasks)
- Executor loop working
- State management in place
- Basic logging functional
- **LangFuse tracing** integrated

### Hour 2.5-3.5: Context Management (60 min)
- Token counting integrated
- Context pruning logic implemented
- Pinned context working
- External memory store functional

### Hour 3.5-4.5: Tool Integration (60 min)
- Web search tool working (Tavily)
- Document reader implemented
- Error handling added
- Results structured correctly

### Hour 4.5-5.25: Streamlit UI (45 min) ✅ NEW
- Real-time task progress display
- LLM call monitoring
- Context fill rate visualization
- Report download functionality

### Hour 5.25-6: Testing & Polish (35 min)
- 3 test scenarios run successfully
- Bugs fixed
- Edge cases handled
- **TESTING_GUIDE.md** written

### Hour 6-6.5: Documentation (30 min)
- README written
- EVALUATION.md completed
- Session transcript created
- Code commented

### Hour 6.5-7: Demo Video (30 min)
- Script prepared
- Screen recorded (Streamlit UI demo)
- Video uploaded

**Buffer:** 30 min - Unexpected issues, final polish

---

## Appendix

### Glossary

- **Breadth Task:** Initial exploratory task (e.g., general web search)
- **Depth Task:** Detailed investigation task (e.g., read specific document)
- **Context Fill Rate:** (Current tokens / Max tokens) × 100 - monitor <70%
- **Finding:** Compressed, structured result from a task execution
- **Milestone:** A task in the research plan with trackable state
- **Pinned Context:** Critical information always kept in context window
- **External Memory:** Storage for archived tool outputs outside main context
- **LangFuse Trace:** Complete record of LLM call with inputs, outputs, metadata

### Risks & Mitigation

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| Context overflow during long sessions | High | Medium | Proactive pruning at 70%, external memory store |
| Tool API failures | Medium | Medium | Retry logic (3x), fallback responses, continue on failure |
| LLM hallucination in synthesis | High | Low | Require source attribution, add verification step |
| Time overrun | Low | High | Strict prioritization (P0 only), cut scope to MVP |
| Complex task decomposition fails | Medium | Medium | Provide few-shot examples in prompt, validate structure |
| Streamlit UI performance issues | Medium | Low | Async updates, caching, limit refresh rate |
| LangFuse integration delays | Low | Medium | Implement as non-blocking, fallback to local logs |

### References

- Anthropic: "How we built our multi-agent research system" (June 2025)
- Anthropic: "Effective context engineering for AI agents" (September 2025)
- Cursor: "Dynamic context discovery" (January 2026)
- Microsoft: "Building Enterprise-Grade Deep Research Agents" (July 2025)
- arXiv: "Multi-Step Planning and Reasoning Improves Acting in LLM Agents" (May 2025)
- LangFuse Docs: "Tracing OpenAI Agents" (2026)
- Streamlit Docs: "Best Practices for Agent UIs" (2025)

---

**Document Status:** Final v2.0 - Ready for Implementation  
**Next Steps:** Review with team, begin implementation following TECH_SPEC_v2.md
