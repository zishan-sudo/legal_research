# Features Specification v2.0
## Legal Research Assistant - AI Agent

**Version:** 2.0  
**Date:** February 14, 2026

**Priority Legend:**
- **P0** = Must Have
- **P1** = Nice to Have
- **P2** = Future

**Key Updates v2.0:**
- **OpenAI GPT-5.2** as LLM provider
- **LangFuse** observability integration
- **Streamlit UI** features
- **Testing guide** requirements
- **Example transcript** specification

---

## Feature Overview

The Legal Research Assistant implements a **deep research agent pattern** within a **single-agent architecture**. It mimics multi-agent orchestration through role-based prompting while maintaining simplicity and meeting the 4-6 hour time constraint.

**NEW in v2.0:** Real-time Streamlit UI with LangFuse tracing integration provides production-grade observability and user experience.

---

## F1: Intelligent Goal Decomposition

**Priority:** P0 (Must Have)  
**Complexity:** Medium  
**Estimated Time:** 45 minutes

### Description

Transforms high-level research goals into structured, executable task plans using LLM-based planning with breadth-first then depth-first strategy.

### User Flow

1. User inputs research goal via **Streamlit text area** (or CLI)
   - Example: "Research GDPR requirements for AI systems in healthcare"
2. System analyzes goal and generates structured plan
3. **Tasks displayed in Streamlit UI** with dependencies and type labels
4. User can view plan structure interactively

### Functional Requirements

#### FR-1.1: Structured Task Generation

**Input:** Natural language research goal (string)

**Output:** List of structured tasks in JSON format

**Task Structure:**
```json
{
  "id": "task1",
  "description": "Search for GDPR AI regulations overview",
  "type": "breadth",  // "breadth" | "depth" | "synthesis"
  "depends_on": [],  // List of task IDs
  "priority": "high"  // "high" | "medium" | "low"
}
```

**Validation:**
- Must generate 3-8 tasks (if fewer than 3, prompt warns user goal may be too simple)
- No circular dependencies
- At least one breadth task must exist
- Task descriptions must be actionable (contain verb)
- **LangFuse trace** captured for planning LLM call

#### FR-1.2: Breadth-First Then Depth-First Ordering

**Breadth Tasks:** General exploration, overview searches
- Examples: "Overview of GDPR AI provisions", "General healthcare data protection rules"

**Depth Tasks:** Detailed investigation, specific document analysis
- Examples: "Analyze Article 22 (automated decision-making)", "Review EDPB healthcare guidance"

**Execution Order:**
1. Execute all breadth tasks first (can be logically parallel, executed sequentially)
2. Execute depth tasks that depend on breadth results
3. Execute synthesis task last

#### FR-1.3: Dependency Management

- Tasks can specify dependencies using `depends_on` field
- Executor respects dependencies (topological sort)
- If dependency fails, dependent tasks can be:
  - **Skipped** (default)
  - **Executed anyway** (if user overrides)

#### FR-1.4: Few-Shot Prompt Engineering

- Planner prompt includes 2-3 examples of good task decomposition
- Examples cover different research types:
  - Regulatory research
  - Case law analysis
  - Comparative legal analysis

### Non-Functional Requirements

- **Performance:** Plan generation <10 seconds
- **Quality:** 90% of generated tasks must be relevant (manual evaluation)
- **Token Usage:** Planner prompt ~2000 tokens
- **Tracing:** All planning calls traced in LangFuse with metadata

### Acceptance Criteria

- ✅ Given a complex legal research goal, system generates 3-8 structured tasks
- ✅ Tasks are correctly ordered (breadth before depth)
- ✅ Dependencies are valid (no cycles, valid task IDs)
- ✅ Task descriptions are clear and actionable
- ✅ **Plan displayed in Streamlit UI** with interactive visualization
- ✅ **LangFuse trace link** available for debugging

### Edge Cases

- **Empty Goal:** Reject with error message
- **Overly Broad Goal:** Add warning, still attempt decomposition
- **Single-Step Goal:** Generate 1-2 tasks, warn "may not need agent"
- **Ambiguous Goal:** Ask clarifying questions OR make reasonable assumptions (log assumption)

---

## F2: Dynamic Replanning

**Priority:** P0 (Must Have)  
**Complexity:** Medium  
**Estimated Time:** 30 minutes

### Description

Agent can adjust the task plan based on intermediate findings, adding depth tasks or removing irrelevant tasks.

### User Flow

1. Agent completes breadth phase
2. System analyzes findings and determines if replanning needed
3. Calls planner with: original goal + completed tasks + findings
4. Planner outputs updated task list
5. **Streamlit UI updates** with notification: "Plan updated: added 2 depth tasks, removed 1 task"

### Functional Requirements

#### FR-2.1: Replanning Triggers

- **After Breadth Phase:** Mandatory replan after all breadth tasks complete
- **Optional Mid-Depth Replan:** If major discovery changes research direction
- **Max Replanning Rounds:** 2 (prevent infinite loops)

#### FR-2.2: Replanning Logic

**Input to Planner:**
- Original goal
- Completed tasks (with findings compressed)
- Remaining tasks
- Explicit question: "Should we add/remove/modify tasks?"

**Output:**
- Updated task list
- Changelog (added, removed, modified tasks)
- Reasoning for changes
- **LangFuse trace** for replanning call

#### FR-2.3: State Preservation

- Completed tasks remain completed
- In-progress tasks continue unless explicitly removed
- New tasks inserted at appropriate position (respect dependencies)

### Acceptance Criteria

- ✅ After breadth phase, system triggers replan
- ✅ Planner adds relevant depth tasks based on findings
- ✅ Planner removes tasks that became irrelevant
- ✅ **Streamlit UI notified** of plan changes with clear explanation
- ✅ System respects max replanning limit (2 rounds)

### Edge Cases

- **No Changes Needed:** Planner returns empty changelog, execution continues
- **Major Pivot:** Planner can mark all remaining tasks as "to_review"
- **Replanning Limit Reached:** System logs warning, continues with current plan

---

## F3: Multi-Tool Execution Engine

**Priority:** P0 (Must Have)  
**Complexity:** High  
**Estimated Time:** 60 minutes

### Functional Requirements

#### FR-3.1: Web Search Tool (Tavily API)

**Purpose:** Primary information retrieval tool

**Input:**
- Query: string (search query)
- Max results: int (default 5)
- Search depth: "basic" | "advanced" (default "basic")

**Output:**
```json
{
  "results": [
    {
      "title": "string",
      "url": "string",
      "content": "string (snippet)",
      "score": "float (relevance score)",
      "published_date": "string (ISO 8601)"
    }
  ],
  "query": "original query",
  "timestamp": "ISO 8601"
}
```

**Error Handling:**
- API failure: Retry 3x with exponential backoff (1s, 2s, 4s)
- Rate limit: Wait and retry
- No results: Return empty list, log warning
- Network error: Retry, then fail gracefully

#### FR-3.2: Document Reader Tool

**Purpose:** Extract text from web pages

**Input:**
- URL: string
- Max length: int (default 5000 chars)

**Output:**
```json
{
  "url": "string",
  "title": "string",
  "content": "string (full text)",
  "metadata": {
    "word_count": "int",
    "extracted_at": "ISO 8601"
  }
}
```

**Implementation:** BeautifulSoup + requests

**Error Handling:**
- 404/403: Return error message
- Timeout (10s): Retry once
- Parse error: Extract raw text

#### FR-3.3: Context File Reader Tool

**Purpose:** Read archived tool outputs from external memory

**Input:** File ID (string)

**Output:** Full content of archived result

**Usage:** Agent can request details on-demand

#### FR-3.4: Tool Selection Logic

**Worker Role Prompt:** Analyzes task and selects appropriate tool

**Selection Criteria:**
- Task description contains "search", "find", "recent" → **Web Search**
- Task description contains "read", "analyze", "review URL" → **Document Reader**
- Task description contains "details on previous" → **Context File Reader**
- Default: **Web Search** if ambiguous

#### FR-3.5: Result Structuring (Findings)

Every tool execution converted to structured `Finding` object:

```python
@dataclass
class Finding:
    task_id: str
    claim: str  # Main takeaway
    evidence: str  # Short quote or paraphrase (max 200 chars)
    source: str  # URL or doc identifier
    confidence: float  # 0.0-1.0 (based on source quality)
    timestamp: str  # ISO 8601
```

- Worker role extracts finding from raw tool output using LLM
- Multiple findings can be generated from one tool call
- **All extractions traced** in LangFuse

### Acceptance Criteria

- ✅ Web search tool successfully retrieves current information
- ✅ Document reader extracts text from web pages
- ✅ Tool failures handled gracefully (retries, fallbacks)
- ✅ Each tool execution produces structured Finding objects
- ✅ All findings include source attribution
- ✅ **Streamlit UI shows** tool execution status in real-time

### Edge Cases

- **Tool API Key Missing:** Fail immediately with clear error
- **All Tools Fail:** Return partial results, log error
- **Malformed Tool Output:** Log warning, attempt to parse, return empty if impossible

---

## F4: Production-Grade Context Management

**Priority:** P0 (Must Have)  
**Complexity:** High  
**Estimated Time:** 90 minutes

### Description

Sophisticated context management system combining Anthropic's context editing, Cursor's file-based context, and Windsurf's context pinning patterns.

### Functional Requirements

#### FR-4.1: Token Counting & Monitoring

**Library:** `tiktoken` for OpenAI models

**Tracking:**
- Current context size (tokens)
- Max context size (120K for GPT-5.2)
- Fill rate (percentage)

**Display:**
- **Streamlit progress bar** showing fill rate
- Threshold: Warning at 60%, compaction at 70%

#### FR-4.2: Pinned Context (Always Included)

**Mandatory Items:**
1. System prompt (~500 tokens)
2. Original goal (user input)
3. Current task structure (task list with statuses)
4. Active task details

**Size Estimate:** 2000-3000 tokens always reserved

#### FR-4.3: Context Editing (Anthropic Pattern)

**Trigger:** Context fill rate ≥70%

**Strategy:**
1. **Remove Stale Tool Calls:** Keep only last 5 tool outputs
2. **Archive Old Results:** Move to external memory
3. **Keep Recent Messages:** Last 10 assistant/user messages
4. **Preserve Architectural Decisions:** Flag and keep critical reasoning

**Process:**
```python
def compact_context(messages):
    1. Identify stale tool results (older than N turns)
    2. Move to external memory with summary
    3. Replace full content with "Archived: {summary}"
    4. Return compacted messages
```

#### FR-4.4: File-Based Context (Cursor Pattern)

**Trigger:** Tool output >1000 tokens

**Process:**
1. Store full output in `context_files` dictionary
2. Generate summary (~200 tokens)
3. Replace in context with: `"File {file_id}: {summary}"`
4. Provide `read_context_file` tool for on-demand retrieval

**Benefits:** Save ~80% tokens for large outputs

#### FR-4.5: External Memory Store

**Implementation:** In-memory dictionary (no persistence for MVP)

**Structure:**
```python
memory[key] = {
    "summary": str,  # LLM-generated summary
    "full_content": str,  # Original tool output
    "timestamp": str,  # ISO 8601
    "relevance_score": float,  # For retrieval ranking
    "task_id": str,  # Associated task
}
```

**Retrieval:** Simple keyword matching (no vector search for MVP)

#### FR-4.6: Dynamic Context Assembly

**For Each LLM Call:**
1. Start with pinned context
2. Add relevant memories (top 3 by keyword match)
3. Add recent messages (last 10)
4. Add file references (not full content)
5. Verify total <70% fill rate
6. If still too large, aggressive pruning

### Non-Functional Requirements

- **Performance:** Context compaction <2 seconds
- **Efficiency:** Achieve 40% token reduction vs. naive approach
- **Reliability:** Never exceed 80% context fill rate

### Acceptance Criteria

- ✅ Token counting accurate (±5%)
- ✅ Proactive compaction triggers at 70% fill rate
- ✅ Large tool outputs converted to file references
- ✅ Stale tool calls removed and archived
- ✅ Context fill rate stays <70% in 15+ tool call session
- ✅ Agent can retrieve archived content on-demand
- ✅ **Streamlit UI displays** context fill rate continuously

### Monitoring & Logging

**Log every context compaction event:**
- Before size, after size, tokens saved
- What was removed, what was archived
- **Display fill rate** in Streamlit sidebar continuously

---

## F5: Multi-Role Prompting (Single-Agent Multi-Agent Simulation)

**Priority:** P0 (Must Have)  
**Complexity:** Medium  
**Estimated Time:** 30 minutes

### Description

Simulate multi-agent orchestration using role-based prompting within a single LLM.

### Functional Requirements

#### FR-5.1: Planner Role

**Purpose:** Decompose goals into structured plans

**Prompt Template:**
- **Role:** "You are a research planning expert"
- **Task:** "Break down this goal into 3-8 actionable tasks"
- **Output format:** JSON schema
- **Few-shot examples:** 2 examples of good plans
- **Constraints:** Breadth-first, then depth-first

**When Called:**
- Initial goal received
- After breadth phase (replanning)
- Optional: after major discovery

#### FR-5.2: Worker Role

**Purpose:** Execute individual tasks

**Prompt Template:**
- **Role:** "You are a research execution specialist"
- **Context:** Goal, current task, relevant findings
- **Task:** "Execute this task using available tools"
- **Output format:** Tool call + reasoning

**When Called:** For each task execution

#### FR-5.3: Synthesizer Role

**Purpose:** Aggregate findings into final report

**Prompt Template:**
- **Role:** "You are a legal research analyst"
- **Context:** Goal, all findings (compressed)
- **Task:** "Synthesize findings into comprehensive report"
- **Output format:** Structured Markdown with citations
- **Requirements:** Executive summary, sections, sources

**When Called:** After all tasks completed

#### FR-5.4: Role Switching

**Display in Streamlit UI:**
- System explicitly switches roles between steps
- **Status indicator** shows current role:
  - 🗺️ PLANNER MODE: Decomposing goal...
  - 🔧 WORKER MODE: Executing task 1/5...
  - 📝 SYNTHESIZER MODE: Generating final report...

### Acceptance Criteria

- ✅ Three distinct prompt templates implemented
- ✅ Each role produces expected output format
- ✅ Role switching logged and displayed to user
- ✅ Output quality matches expected role expertise
- ✅ **All role switches traced** in LangFuse with metadata

---

## F6: Structured Logging & Audit Trail

**Priority:** P0 (Must Have)  
**Complexity:** Low  
**Estimated Time:** 20 minutes

### Description

Comprehensive logging of all agent decisions and actions for transparency and debugging.

### Functional Requirements

#### FR-6.1: Event Types

- `goal_received`: User inputs goal
- `plan_generated`: Planner outputs task list
- `plan_updated`: Replanning occurred
- `task_started`: Task execution begins
- `tool_called`: Tool invoked
- `tool_result`: Tool returned result
- `finding_created`: Finding extracted from tool result
- `task_completed`: Task finished
- `task_failed`: Task execution failed
- `context_compacted`: Context pruning occurred
- `synthesis_started`: Final report generation begins
- `synthesis_completed`: Report ready

#### FR-6.2: LangFuse Integration (NEW)

**All LLM calls automatically traced:**
- Input prompts and context
- Output completions
- Token usage (input/output)
- Latency metrics
- Session grouping
- Custom metadata (task ID, role, etc.)

**Streamlit UI Integration:**
- Display LangFuse session link
- Real-time trace preview
- Token usage dashboard

#### FR-6.3: Log Destinations

- **Console:** Human-readable, color-coded (using rich/colorama)
- **File:** JSON log file (`research_session_{timestamp}.json`)
- **LangFuse Dashboard:** Complete trace history

#### FR-6.4: Session Transcript

**Automatically generate Markdown transcript at end:**
- Goal
- Generated plan
- Each task execution with findings
- Replanning events
- Final report
- Metadata: duration, token usage, tool calls

### Acceptance Criteria

- ✅ All major events logged
- ✅ Logs include timestamps and context
- ✅ Console output human-readable
- ✅ JSON log file created
- ✅ Markdown transcript auto-generated
- ✅ **LangFuse traces** available in dashboard
- ✅ **Streamlit UI shows** live progress with events

---

## F7: Streamlit UI (NEW in v2.0)

**Priority:** P0 (Must Have)  
**Complexity:** Medium  
**Estimated Time:** 45 minutes

### Description

Interactive web interface for better user experience and real-time progress monitoring.

### Functional Requirements

#### FR-7.1: Main Interface

**Layout:**
- **Header:** App title, description
- **Sidebar:** Configuration options
  - LLM model selection (gpt-5.2, gpt-4o)
  - Max replanning rounds slider
  - About section
- **Main Area:**
  - Goal input (text area)
  - Start research button
  - Progress indicators
  - Task list viewer
  - Report display
  - Download button

#### FR-7.2: Real-Time Progress Display

**Components:**
- **Progress Bar:** Overall completion (Task N/M)
- **Task List:** Expandable cards showing:
  - Task description
  - Status (pending/in-progress/completed/failed)
  - Findings count
  - Dependencies
  - Trace link
- **Context Fill Meter:** Visual gauge showing token usage
- **Activity Log:** Scrollable list of recent events

#### FR-7.3: LangFuse Integration

**Features:**
- Display session link to LangFuse dashboard
- Show trace IDs for each task
- Token usage statistics
- Latency metrics

#### FR-7.4: Report Viewer

**Features:**
- Markdown rendering with syntax highlighting
- Collapsible sections
- Download options:
  - Markdown (.md)
  - Plain text (.txt)
  - Session JSON (.json)

### Acceptance Criteria

- ✅ User can input goal and start research
- ✅ Progress updates in real-time
- ✅ Task statuses displayed with icons
- ✅ Context fill rate visible
- ✅ Report displays with proper formatting
- ✅ Downloads work correctly
- ✅ LangFuse links functional
- ✅ Responsive design (works on desktop)

---

## F8: Final Report Synthesis

**Priority:** P0 (Must Have)  
**Complexity:** Medium  
**Estimated Time:** 30 minutes

### Description

Synthesize all findings into a comprehensive, well-structured research report with proper citations.

### Functional Requirements

#### FR-8.1: Report Structure

**Sections:**
1. **Executive Summary** (2-3 paragraphs)
   - High-level overview
   - Key insights
   - Main conclusions

2. **Detailed Findings**
   - Organized by theme/topic
   - Subsections for each major area
   - Supporting evidence

3. **Key Takeaways** (bullet points)
   - Actionable insights
   - Important caveats
   - Recommendations

4. **Sources** (numbered citations)
   - Full bibliography
   - Inline citations throughout

#### FR-8.2: Citation Requirements

**Format:**
- **Inline:** [1], [2], [3]
- **Sources section:** [1] Title. URL. Accessed DATE.

**Rules:**
- Every claim MUST have citation
- No unsupported assertions
- No hallucinated facts
- All sources from actual tool results

#### FR-8.3: Writing Style

- Professional legal writing style
- Clear and concise
- Logical organization
- Proper grammar and formatting

### Acceptance Criteria

- ✅ Report follows structured format
- ✅ All claims have inline citations
- ✅ Sources section complete and accurate
- ✅ Executive summary comprehensive
- ✅ Professional writing quality
- ✅ **Downloadable** from Streamlit UI

---

## F9: TESTING_GUIDE.md (NEW in v2.0)

**Priority:** P0 (Must Have)  
**Complexity:** Low  
**Estimated Time:** 20 minutes

### Description

Comprehensive guide for testing the system with automated scenarios.

### Requirements

#### FR-9.1: Test Scenarios

**Include at least 5 scenarios:**
1. Basic regulatory research
2. Complex comparative analysis
3. Context stress test (15+ tool calls)
4. Tool failure handling
5. Ambiguous goal handling

**For each scenario:**
- Goal statement
- Expected task count
- Expected findings count
- Success criteria
- Time estimate

#### FR-9.2: Testing Procedures

**Manual Testing:**
- Pre-flight checklist
- Step-by-step instructions
- Expected outputs
- Failure modes

**Automated Testing (Optional):**
- pytest setup
- Mock LLM responses
- Integration tests
- Performance benchmarks

### Acceptance Criteria

- ✅ TESTING_GUIDE.md created
- ✅ All 5 scenarios documented
- ✅ Clear success criteria defined
- ✅ Testing procedures explained

---

## F10: Example Session Transcript (NEW in v2.0)

**Priority:** P0 (Must Have)  
**Complexity:** Low  
**Estimated Time:** 15 minutes

### Description

Real example output demonstrating the system in action.

### Requirements

#### FR-10.1: Content

**Include:**
- Research goal
- Generated task plan
- Execution trace (abbreviated)
- Key findings
- Final report (first few sections)
- Session metadata

**Format:** Markdown

**Location:** `examples/session_transcript.md`

### Acceptance Criteria

- ✅ Transcript file created
- ✅ Shows complete research flow
- ✅ Demonstrates all major features
- ✅ Professional presentation
- ✅ Useful as reference

---

## Feature Dependencies

```
F1 (Goal Decomposition) → Required by all
F3 (Tools) → Required by F2, F8
F4 (Context Management) → Required by F2, F3
F5 (Multi-Role) → Required by F1, F8
F6 (Logging) → Required by F10
F7 (Streamlit UI) → Required by all (presentation layer)
F8 (Synthesis) → Depends on F1, F3
F9 (Testing Guide) → Documents all features
F10 (Transcript) → Depends on all P0
```

---

## Future Features (P2)

### F11: Graph-Based Memory (Graphiti)

- Temporal knowledge graphs
- Entity relationship tracking
- Multi-hop reasoning queries

### F12: Advanced Verification

- Multi-source cross-checking
- Confidence scoring
- Conflict detection and resolution

### F13: Cost & Performance Monitoring

- Token usage tracking per task
- API cost calculation
- Performance metrics dashboard

### F14: Persistent Sessions

- Save and resume research sessions
- Session history browser
- Session comparison tool

---

**Document Status:** Final v2.0 - Ready for Implementation  
**Next:** See TECH_SPEC_v2.md for detailed implementation guidance