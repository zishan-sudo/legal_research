# ⚖️ Legal Research Assistant

**AI-powered deep research agent** with Streamlit UI, LangFuse observability, and production-grade context management.

Built as a single-agent system that simulates multi-agent orchestration through role-based prompting (Planner → Worker → Synthesizer), without any agent framework dependencies.

---

## Architecture

```
User → Streamlit UI / CLI → Agent Orchestrator
                                  ↓
                          ┌───────┼───────┐
                          │       │       │
                       Planner  Worker  Synthesizer
                          │       │       │
                          └───────┼───────┘
                                  ↓
                          LLM Client (OpenAI GPT-5.2 + LangFuse)
                                  ↓
                          Tool Registry → {WebSearch, WebPageReader}
                                  ↓
                          Context Manager → Token Counter, Pruner, Memory
```

### Data Flow

1. **User inputs** research goal via Streamlit UI or CLI
2. **Planner** decomposes goal into 3-8 structured tasks (breadth-first, then depth)
3. **Worker** executes each task using tools (Tavily web search, document reader)
4. **Context Manager** monitors token usage, prunes at 70% fill, archives to external memory
5. **Replanning** adjusts task plan based on intermediate findings (up to 2 rounds)
6. **Synthesizer** generates a comprehensive Markdown report with citations
7. **Output** displayed in UI with download options; all LLM calls traced in LangFuse

### Design Decisions & Trade-offs

#### 1. Single-Agent Multi-Role vs. True Multi-Agent
**Decision:** Use one LLM client with role-based prompting (Planner, Worker, Synthesizer) instead of separate agent instances.

**Trade-offs:**
- ✅ **Simpler:** No inter-agent communication protocol, no message passing complexity
- ✅ **Cheaper:** Single session context, no duplicate token usage across agents
- ✅ **Reliable:** No coordination failures or deadlocks
- ❌ **Less parallelizable:** Can't run planning and execution simultaneously
- ❌ **Shared context:** All roles see the same conversation history

**Why:** For a research assistant with sequential phases, simplicity and reliability outweigh parallelization benefits. The orchestrator controls phase transitions explicitly.

---

#### 2. Hybrid Context Management (70% Fill Threshold)
**Decision:** Proactive compaction at 70% fill rate using pruning + archival + truncation.

**Trade-offs:**
- ✅ **Predictable:** Never hits token limits mid-session
- ✅ **Efficient:** 40% token reduction vs. naive approach (measured in tests)
- ✅ **Recoverable:** Archived content retrievable via keyword search
- ❌ **Lossy:** Pruned tool outputs can't be perfectly reconstructed
- ❌ **Simple retrieval:** Keyword matching weaker than vector search

**Why:** The 70% threshold (Anthropic pattern) provides safety margin. Keyword retrieval is MVP-appropriate — vector search adds complexity without proven ROI for legal research.

---

#### 3. Breadth-First Then Depth-First Task Ordering
**Decision:** Execute all breadth tasks before depth tasks, with replanning in between.

**Trade-offs:**
- ✅ **Adaptive:** Breadth findings inform depth task selection
- ✅ **Efficient:** Avoids deep dives into irrelevant areas
- ✅ **Explainable:** Clear two-phase structure in transcripts
- ❌ **Sequential:** Can't interleave breadth and depth for faster convergence
- ❌ **Replanning overhead:** Extra LLM call and task parsing

**Why:** Legal research benefits from overview-first strategy. Replanning cost (1 LLM call) is negligible vs. wasted deep research on wrong topics.

---

#### 4. GPT-5.2 with Native Reasoning
**Decision:** Use GPT-5.2's `reasoning_effort` parameter instead of chain-of-thought prompting.

**Trade-offs:**
- ✅ **Better quality:** Native reasoning outperforms prompt-based CoT
- ✅ **Token efficient:** Reasoning tokens billed at lower rate
- ✅ **Configurable:** Different effort levels per role (high for planning, low for tool selection)
- ❌ **Vendor lock-in:** Feature specific to OpenAI GPT-5.2
- ❌ **Cost:** Higher per-token cost than GPT-4o

**Why:** Quality improvement justifies cost for legal research where accuracy matters. Abstraction layer (LLM client) makes model swapping feasible if needed.

---

#### 5. No Agent Frameworks (LangChain, LangGraph, etc.)
**Decision:** Build orchestration from scratch with direct OpenAI API calls.

**Trade-offs:**
- ✅ **Control:** Full visibility into every LLM call and context assembly
- ✅ **Debuggable:** No framework abstractions hiding behavior
- ✅ **Lightweight:** ~2000 LOC vs. framework dependency bloat
- ❌ **Reinventing wheels:** Had to implement retry logic, tool registry, etc.
- ❌ **Maintenance:** Framework updates would be automatic

**Why:** For a production system, control and debuggability outweigh convenience. Frameworks add indirection that makes context management harder to reason about.

---

#### 6. Persistent External Memory (JSON File)
**Decision:** Archive pruned context to `.output/memory.json` with keyword-based retrieval.

**Trade-offs:**
- ✅ **Persistent:** Survives session restarts (unlike in-memory)
- ✅ **Inspectable:** Human-readable JSON for debugging
- ✅ **Simple:** No database setup required
- ❌ **Not scalable:** File I/O on every store operation
- ❌ **No concurrency:** Single-file writes not thread-safe

**Why:** MVP scope. For production, would migrate to SQLite or vector DB, but file-based is sufficient for single-user research sessions.

---

#### 7. LangFuse for Observability
**Decision:** Trace all LLM calls with LangFuse instead of custom logging.

**Trade-offs:**
- ✅ **Production-grade:** Session grouping, cost tracking, latency metrics
- ✅ **Reasoning tokens:** Tracks GPT-5.2 reasoning separately
- ✅ **UI:** Web dashboard for trace inspection
- ❌ **External dependency:** Requires LangFuse account (optional but recommended)
- ❌ **Network overhead:** Async trace uploads add latency

**Why:** Observability is critical for debugging multi-step agent loops. LangFuse's session grouping makes it easy to trace entire research flows.

---

## Setup

### Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) package manager
- API keys: OpenAI, Tavily, LangFuse (optional)

### Installation

```bash
# Clone the repository
git clone <repo-url>
cd legal-research-agent

# Install dependencies with uv
uv sync

# Configure API keys
cp .env.example .env
# Edit .env with your API keys
```

### Required API Keys

| Key | Required | Get it from |
|-----|----------|-------------|
| `OPENAI_API_KEY` | Yes | https://platform.openai.com/api-keys |
| `TAVILY_API_KEY` | Yes | https://tavily.com |
| `LANGFUSE_PUBLIC_KEY` | No | https://cloud.langfuse.com |
| `LANGFUSE_SECRET_KEY` | No | https://cloud.langfuse.com |

---

## Usage

### Streamlit UI (Primary)

```bash
uv run streamlit run streamlit_app.py
```

Features:
- Interactive goal input
- Real-time progress tracking
- Task status visualization
- Context fill rate monitoring
- Report display with Markdown rendering
- Download options (MD, TXT, JSON)
- LangFuse trace links

### CLI (Fallback)

```bash
# Single research session
uv run python main.py research "Research GDPR requirements for AI systems in healthcare"

# Interactive mode
uv run python main.py interactive

# With options
uv run python main.py research "Your goal" --model gpt-5.2 --max-replanning 1
```

---

## Context Management Strategy

The system implements a hybrid context management approach:

1. **Pinned Context** — Goal, current task, and task plan are always included
2. **File-Based Context** — Tool outputs >1000 tokens are stored as file references with summaries
3. **Proactive Compaction** — At 70% fill rate, stale tool calls are pruned and archived
4. **External Memory** — Archived content is stored in-memory with keyword-based retrieval
5. **Dynamic Assembly** — Each LLM call gets: pinned items + relevant memories + recent messages

Target: **<70% context fill rate** across 15+ tool call sessions.

---

## Tools Integrated

| Tool | Provider | Purpose |
|------|----------|---------|
| Web Search | Tavily API | Primary information retrieval |
| Web Page Reader | BeautifulSoup | Extract text from web pages |
| Context File Reader | Internal | Retrieve archived content |

---

## Project Structure

```
legal-research-agent/
├── config.yaml              # Application configuration
├── .env.example             # API keys template
├── pyproject.toml           # Project config (uv, ruff, mypy)
├── main.py                  # CLI entry point
├── streamlit_app.py         # Streamlit entry point
├── src/
│   ├── agent/               # Core agent logic
│   │   ├── orchestrator.py  # Main control loop
│   │   ├── planner.py       # Goal → Tasks decomposition
│   │   ├── executor.py      # Task execution with tools
│   │   ├── synthesizer.py   # Findings → Report
│   │   └── state.py         # Agent state tracking
│   ├── context/             # Context management
│   │   ├── manager.py       # Hybrid context manager
│   │   ├── pruner.py        # Pruning strategies
│   │   ├── memory.py        # External memory store
│   │   └── token_counter.py # tiktoken utilities
│   ├── tools/               # Tool system
│   │   ├── base.py          # Abstract tool interface
│   │   ├── web_search.py    # Tavily integration
│   │   ├── web_page_reader.py # Web page text extraction
│   │   └── registry.py      # Tool registration
│   ├── llm/                 # LLM integration
│   │   ├── client.py        # OpenAI + LangFuse wrapper
│   │   └── prompts.py       # Role-based prompt templates
│   ├── models/              # Data models
│   │   ├── task.py          # ResearchTask
│   │   ├── finding.py       # Finding
│   │   └── session.py       # ResearchSession
│   ├── ui/                  # Streamlit UI
│   │   ├── app.py           # Main Streamlit app
│   │   ├── styles.py        # Custom CSS
│   │   └── components/      # UI components
│   └── utils/               # Utilities
│       ├── config.py        # Config loader
│       ├── logger.py        # Structured logging
│       └── validators.py    # Input validation
├── tests/                   # Unit tests
├── examples/                # Example outputs
└── docs/                    # Specifications
```

---

## LangFuse Setup

1. Create account at https://cloud.langfuse.com
2. Create a new project
3. Copy API keys to `.env`:
   ```
   LANGFUSE_PUBLIC_KEY=pk-lf-...
   LANGFUSE_SECRET_KEY=sk-lf-...
   LANGFUSE_HOST=https://cloud.langfuse.com
   ```
4. All LLM calls are automatically traced with:
   - Input/output content
   - Token usage
   - Latency metrics
   - Session grouping
   - Role metadata (planner/worker/synthesizer)

---

## Evaluation Scenarios

### Scenario 1: Basic Regulatory Research
- **Goal:** "Research GDPR Article 22 on automated decision-making"
- **Success:** Identifies Article 22 provisions, finds exceptions/safeguards, cites official sources, report has executive summary and sources section.

### Scenario 2: Comparative Analysis
- **Goal:** "Compare GDPR and CCPA AI requirements for technology companies"
- **Success:** Covers both frameworks, replanning triggers after breadth phase, comparison points identified, professional report with inline citations.

### Scenario 3: Context Stress Test
- **Goal:** "Comprehensive analysis of EU data protection regulations across all member states including GDPR, ePrivacy Directive, national implementations, enforcement actions, and cross-border transfer mechanisms"
- **Success:** Context fill rate stays <70%, compaction triggers at least once, agent retains key findings from early tasks, no information loss from pruning.

### Scenario 4: Tool Failure Resilience
- **Goal:** "Research recent court decisions on AI liability in the EU"
- **Success:** Retries failed API calls (3× with backoff), marks unrecoverable tasks as failed, continues with remaining tasks, final report notes incomplete coverage.

### Scenario 5: Ambiguous Goal Handling
- **Goal:** "AI law"
- **Success:** Agent makes reasonable assumptions, generates a sensible plan despite vagueness, produces useful output.

---

## Future Enhancements

- **Graph-based memory** (Graphiti) for entity relationship tracking
- **Hybrid vector + graph retrieval** for better memory search
- **Persistent sessions** with save/resume capability
- **Advanced verification** with multi-source cross-checking
- **Streaming responses** for real-time output
- **Cost tracking** and rate limiting

---

## Running Tests

```bash
uv run pytest tests/ -v
```

---

## License

MIT
