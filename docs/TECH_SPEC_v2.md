# Technical Specification v2.0
## Legal Research Assistant - AI Agent

**Version:** 2.0  
**Date:** February 14, 2026  
**Target:** Windsurf/Cursor Implementation

**Key Updates v2.0:**
- **OpenAI GPT-5.2** as LLM provider (replacing Claude)
- **LangFuse** integration for observability
- **Streamlit UI** as primary interface
- **Comprehensive testing guide** section
- **Example session transcript** included

---

## Table of Contents

1. System Architecture
2. Project Structure
3. Data Models
4. Core Components
5. LLM Integration (OpenAI + LangFuse)
6. Tool System
7. Context Management
8. Streamlit UI
9. Configuration
10. Testing Strategy
11. Deployment

---

## 1. System Architecture

### High-Level Overview

```
User → Streamlit UI → Agent Orchestrator → {Planner, Executor, Synthesizer}
                            ↓
                       LLM Client (OpenAI + LangFuse)
                            ↓
                       Tool Registry → {WebSearch, DocReader}
                            ↓
                       Context Manager → Token Counter, Pruner, Memory
```

### Data Flow

1. **User Input:** Streamlit UI (primary) or CLI
2. **Goal → Planner:** LLM Call #1 (traced in LangFuse)
3. **Planner → Task List:** JSON format
4. **For each task:**
   - Context Manager assembles context
   - Executor (Worker Role): LLM Call #N
     - Worker: Tool Selection & Execution
     - Tool → Raw Result
     - Worker: Finding Extraction (LLM Call #N+1)
     - Finding → Context Manager (storage decision)
     - State Update
5. **After breadth phase:**
   - Replanner: LLM Call (Updated Task List)
6. **All tasks complete:**
   - Context Manager → Compressed Findings
   - Synthesizer Role: LLM Call (Final Report - Markdown)
7. **Output:** Streamlit display + file save

### Technology Stack

| Component | Technology | Version | Justification |
|-----------|------------|---------|---------------|
| **Language** | Python | 3.10+ | Type hints, dataclasses, async support |
| **LLM Provider** | OpenAI | `gpt-5.2` | Native reasoning, 128K context, JSON mode |
| **Observability** | LangFuse | 2.x | Production-grade LLM tracing |
| **UI Framework** | Streamlit | 1.30+ | Rapid prototyping, real-time updates |
| **CLI Framework** | Click | 8.1+ | Simple, clean, well-documented |
| **HTTP Client** | httpx | 0.27+ | Async support, timeout handling |
| **HTML Parser** | BeautifulSoup4 | 4.12+ | Robust web scraping |
| **Token Counter** | tiktoken | 0.6+ | Accurate OpenAI token counting |
| **Logging** | structlog | 24.1+ | Structured JSON logging |
| **Config** | python-dotenv | 1.0+ | Environment variable management |
| **Type Checking** | mypy | 1.8+ | Static type validation |
| **Code Format** | ruff | 0.2+ | Fast linting & formatting |

---

## 2. Project Structure

```
legal-research-agent/
├── .env.example              # API keys template
├── .gitignore
├── README.md                 # User documentation
├── EVALUATION.md             # Test scenarios
├── TESTING_GUIDE.md          # NEW: Automated testing guide
├── PRD.md                    # This document (context for devs)
├── FEATURES.md               # Feature specifications
├── TECH_SPEC.md              # This file
├── requirements.txt          # Python dependencies
├── pyproject.toml            # Project config (ruff, mypy)
├── config.yaml               # App configuration
│
├── src/
│   ├── __init__.py
│   │
│   ├── agent/
│   │   ├── __init__.py
│   │   ├── orchestrator.py   # Main agent loop
│   │   ├── planner.py         # Goal → Tasks decomposition
│   │   ├── executor.py        # Task execution loop
│   │   ├── synthesizer.py     # Findings → Report
│   │   └── state.py           # Session state management
│   │
│   ├── context/
│   │   ├── __init__.py
│   │   ├── manager.py         # Hybrid context manager
│   │   ├── pruner.py          # Context pruning strategies
│   │   ├── memory.py          # External memory store
│   │   └── token_counter.py   # Token counting utilities
│   │
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── base.py            # Abstract tool interface
│   │   ├── web_search.py      # Tavily integration
│   │   ├── web_page_reader.py # Web page text extraction
│   │   └── registry.py        # Tool registration system
│   │
│   ├── llm/
│   │   ├── __init__.py
│   │   ├── client.py          # OpenAI + LangFuse wrapper
│   │   ├── prompts.py         # Prompt templates
│   │   └── schemas.py         # Output schemas (Pydantic)
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   ├── task.py            # ResearchTask model
│   │   ├── finding.py         # Finding model
│   │   └── session.py         # ResearchSession model
│   │
│   ├── ui/                    # NEW: Streamlit UI components
│   │   ├── __init__.py
│   │   ├── app.py             # Main Streamlit app
│   │   ├── components/
│   │   │   ├── __init__.py
│   │   │   ├── task_viewer.py # Task list display
│   │   │   ├── progress.py    # Progress indicators
│   │   │   ├── trace_viewer.py # LangFuse trace links
│   │   │   └── report_viewer.py # Report display/download
│   │   └── styles.py          # Custom CSS
│   │
│   └── utils/
│       ├── __init__.py
│       ├── logger.py          # Logging setup
│       ├── config.py          # Config loader
│       └── validators.py      # Input validation
│
├── main.py                    # CLI entry point
├── streamlit_app.py           # NEW: Streamlit entry point
│
├── tests/                     # Unit tests (optional for MVP)
│   ├── __init__.py
│   ├── test_planner.py
│   ├── test_context.py
│   └── test_tools.py
│
└── examples/
    ├── session_transcript.md  # NEW: Example output
    └── test_goals.txt         # Test scenarios
```

---

## 3. Data Models

### Core Models (`src/models/`)

#### ResearchTask (`task.py`)

```python
from dataclasses import dataclass, field
from typing import List, Literal
from datetime import datetime

TaskType = Literal["breadth", "depth", "synthesis"]
TaskStatus = Literal["pending", "in_progress", "completed", "failed", "skipped"]
TaskPriority = Literal["high", "medium", "low"]

@dataclass
class  :
    """Represents a single research task in the plan."""
    id: str
    description: str
    type: TaskType
    depends_on: List[str] = field(default_factory=list)
    priority: TaskPriority = "medium"
    status: TaskStatus = "pending"
    
    # Execution metadata
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error: str | None = None
    
    # Results
    tool_calls: List[dict] = field(default_factory=list)
    findings: List[str] = field(default_factory=list)  # Finding IDs
    
    # LangFuse trace IDs
    trace_ids: List[str] = field(default_factory=list)
    
    def to_dict(self) -> dict:
        """Convert to JSON-serializable dict."""
        return {
            "id": self.id,
            "description": self.description,
            "type": self.type,
            "depends_on": self.depends_on,
            "priority": self.priority,
            "status": self.status,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "error": self.error,
            "tool_calls_count": len(self.tool_calls),
            "findings_count": len(self.findings),
            "trace_ids": self.trace_ids,
        }
    
    def mark_started(self) -> None:
        """Mark task as started."""
        self.status = "in_progress"
        self.started_at = datetime.utcnow()
    
    def mark_completed(self) -> None:
        """Mark task as completed."""
        self.status = "completed"
        self.completed_at = datetime.utcnow()
    
    def mark_failed(self, error: str) -> None:
        """Mark task as failed with error message."""
        self.status = "failed"
        self.error = error
        self.completed_at = datetime.utcnow()
```

#### Finding (`finding.py`)

```python
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Any

@dataclass
class Finding:
    """Structured finding extracted from tool results."""
    id: str  # Unique identifier
    task_id: str  # Associated task
    claim: str  # Main takeaway (1-2 sentences)
    evidence: str  # Supporting quote/paraphrase (max 200 chars)
    source: str  # URL or document identifier
    confidence: float  # 0.0-1.0 quality score
    timestamp: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> dict:
        """Convert to JSON-serializable dict."""
        return {
            "id": self.id,
            "task_id": self.task_id,
            "claim": self.claim,
            "evidence": self.evidence,
            "source": self.source,
            "confidence": self.confidence,
            "timestamp": self.timestamp.isoformat(),
            "metadata": self.metadata,
        }
    
    def to_compressed_str(self) -> str:
        """Compact string representation for context."""
        return f"{self.id}: {self.claim} (Source: {self.source}, Confidence: {self.confidence:.2f})"
    
    def to_citation(self, index: int) -> str:
        """Format as citation for final report."""
        return f"[{index}] {self.source}"
```

#### ResearchSession (`session.py`)

```python
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Dict
from uuid import uuid4

from .task import ResearchTask
from .finding import Finding

@dataclass
class ResearchSession:
    """Represents a complete research session."""
    session_id: str = field(default_factory=lambda: str(uuid4()))
    goal: str = ""
    tasks: List[ResearchTask] = field(default_factory=list)
    findings: Dict[str, Finding] = field(default_factory=dict)  # finding_id -> Finding
    
    # Session metadata
    started_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: datetime | None = None
    
    # Context management
    context_compactions: int = 0
    total_tokens_used: int = 0
    
    # State
    current_task_index: int = 0
    replanning_count: int = 0
    
    # LangFuse session ID
    langfuse_session_id: str = field(default_factory=lambda: str(uuid4()))
    
    def add_task(self, task: ResearchTask) -> None:
        """Add task to session."""
        self.tasks.append(task)
    
    def add_finding(self, finding: Finding) -> None:
        """Add finding to session."""
        self.findings[finding.id] = finding
        
        # Add to task's findings list
        for task in self.tasks:
            if task.id == finding.task_id:
                task.findings.append(finding.id)
                break
    
    def get_task_by_id(self, task_id: str) -> ResearchTask | None:
        """Retrieve task by ID."""
        for task in self.tasks:
            if task.id == task_id:
                return task
        return None
    
    def get_pending_tasks(self) -> List[ResearchTask]:
        """Get all pending tasks respecting dependencies."""
        completed_ids = {t.id for t in self.tasks if t.status == "completed"}
        pending = []
        
        for task in self.tasks:
            if task.status == "pending":
                # Check if all dependencies met
                if all(dep in completed_ids for dep in task.depends_on):
                    pending.append(task)
        
        return pending
    
    def get_breadth_tasks(self) -> List[ResearchTask]:
        """Get all breadth tasks."""
        return [t for t in self.tasks if t.type == "breadth"]
    
    def get_depth_tasks(self) -> List[ResearchTask]:
        """Get all depth tasks."""
        return [t for t in self.tasks if t.type == "depth"]
    
    def to_dict(self) -> dict:
        """Convert to JSON-serializable dict."""
        return {
            "session_id": self.session_id,
            "goal": self.goal,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "tasks": [t.to_dict() for t in self.tasks],
            "findings": {fid: f.to_dict() for fid, f in self.findings.items()},
            "stats": {
                "total_tasks": len(self.tasks),
                "completed_tasks": sum(1 for t in self.tasks if t.status == "completed"),
                "failed_tasks": sum(1 for t in self.tasks if t.status == "failed"),
                "total_findings": len(self.findings),
                "context_compactions": self.context_compactions,
                "total_tokens_used": self.total_tokens_used,
                "replanning_count": self.replanning_count,
            },
            "langfuse_session_id": self.langfuse_session_id,
        }
```

---

## 4. Core Components

### 1. Agent Orchestrator (`src/agent/orchestrator.py`)

**Responsibility:** Main control loop coordinating all components.

```python
from typing import List
from uuid import uuid4

from ..models.session import ResearchSession
from ..models.task import ResearchTask
from ..llm.client import OpenAIClient
from ..context.manager import ContextManager
from ..tools.registry import ToolRegistry
from .planner import Planner
from .executor import Executor
from .synthesizer import Synthesizer
from ..utils.logger import get_logger

logger = get_logger(__name__)

class AgentOrchestrator:
    """Main orchestrator coordinating planner, executor, synthesizer."""
    
    def __init__(
        self,
        llm_client: OpenAIClient,
        context_manager: ContextManager,
        tool_registry: ToolRegistry,
        max_replanning: int = 2,
    ):
        self.llm = llm_client
        self.context = context_manager
        self.tools = tool_registry
        self.max_replanning = max_replanning
        
        # Initialize role handlers
        self.planner = Planner(llm_client, context_manager)
        self.executor = Executor(llm_client, context_manager, tool_registry)
        self.synthesizer = Synthesizer(llm_client, context_manager)
        
        # Current session
        self.session: ResearchSession | None = None
    
    def research(self, goal: str) -> dict:
        """Main research flow.
        
        Args:
            goal: High-level research goal
            
        Returns:
            dict with final_report, session_data, transcript
        """
        logger.info("research_started", goal=goal)
        
        # 1. Initialize session
        self.session = ResearchSession(goal=goal)
        self.context.set_goal(goal)
        self.context.set_session_id(self.session.langfuse_session_id)
        
        try:
            # 2. Planning phase
            tasks = self.planning_phase(goal)
            
            # 3. Execution phase: breadth first
            self.execution_phase("breadth")
            
            # 4. Replanning after breadth
            if self.session.replanning_count < self.max_replanning:
                tasks = self.replanning_phase()
            
            # 5. Execution phase: depth
            self.execution_phase("depth")
            
            # 6. Optional final replanning
            if self.session.replanning_count < self.max_replanning:
                remaining_pending = self.session.get_pending_tasks()
                if remaining_pending:
                    tasks = self.replanning_phase()
                    self.execution_phase("any")
            
            # 7. Synthesis phase
            final_report = self.synthesis_phase()
            
            # 8. Finalize session
            self.session.completed_at = datetime.utcnow()
            
            logger.info(
                "research_completed",
                session_id=self.session.session_id,
                tasks_completed=len([t for t in self.session.tasks if t.status == "completed"]),
                total_findings=len(self.session.findings),
            )
            
            return {
                "final_report": final_report,
                "session": self.session.to_dict(),
                "transcript": self.generate_transcript(),
            }
            
        except Exception as e:
            logger.error("research_failed", error=str(e), goal=goal)
            raise
    
    def planning_phase(self, goal: str) -> List[ResearchTask]:
        """Phase 1: Decompose goal into tasks."""
        logger.info("phase_started", phase="planning")
        tasks = self.planner.plan(goal)
        
        for task in tasks:
            self.session.add_task(task)
        
        logger.info("phase_completed", phase="planning", tasks_generated=len(tasks))
        return tasks
    
    def execution_phase(self, task_filter: str = "any"):
        """Phase 2/4: Execute tasks.
        
        Args:
            task_filter: "breadth", "depth", or "any"
        """
        logger.info("phase_started", phase=f"execution_{task_filter}")
        
        # Get tasks to execute
        pending = self.session.get_pending_tasks()
        
        if task_filter == "breadth":
            tasks_to_run = [t for t in pending if t.type == "breadth"]
        elif task_filter == "depth":
            tasks_to_run = [t for t in pending if t.type == "depth"]
        else:
            tasks_to_run = pending
        
        logger.info("tasks_selected", count=len(tasks_to_run), filter=task_filter)
        
        # Execute each task
        for i, task in enumerate(tasks_to_run, 1):
            logger.info(
                "task_started",
                task_id=task.id,
                task_num=i,
                total_tasks=len(tasks_to_run),
                description=task.description,
            )
            
            try:
                findings = self.executor.execute(task)
                
                # Add findings to session
                for finding in findings:
                    self.session.add_finding(finding)
                
                task.mark_completed()
                logger.info("task_completed", task_id=task.id, findings_count=len(findings))
                
            except Exception as e:
                logger.error("task_failed", task_id=task.id, error=str(e))
                task.mark_failed(str(e))
                # Continue with next task (graceful degradation)
        
        logger.info(
            "phase_completed",
            phase=f"execution_{task_filter}",
            completed=len([t for t in tasks_to_run if t.status == "completed"]),
            failed=len([t for t in tasks_to_run if t.status == "failed"]),
        )
    
    def replanning_phase(self) -> List[ResearchTask]:
        """Phase 3: Dynamic replanning based on findings."""
        logger.info("phase_started", phase="replanning")
        
        # Get current state
        completed_tasks = [t for t in self.session.tasks if t.status == "completed"]
        findings_summary = self.compress_findings()
        
        # Call planner for updates
        updated_tasks = self.planner.replan(
            goal=self.session.goal,
            completed_tasks=completed_tasks,
            findings=findings_summary,
            remaining_tasks=[t for t in self.session.tasks if t.status == "pending"],
        )
        
        # Update session tasks
        # Logic: remove pending tasks, add new tasks
        self.session.tasks = [t for t in self.session.tasks if t.status != "pending"]
        for task in updated_tasks:
            if task.status == "pending":  # Only add new pending
                self.session.add_task(task)
        
        self.session.replanning_count += 1
        
        logger.info(
            "phase_completed",
            phase="replanning",
            new_tasks=len(updated_tasks),
            replanning_count=self.session.replanning_count,
        )
        
        return updated_tasks
    
    def synthesis_phase(self) -> str:
        """Phase 5: Synthesize findings into final report."""
        logger.info("phase_started", phase="synthesis")
        
        findings_list = list(self.session.findings.values())
        report = self.synthesizer.synthesize(
            goal=self.session.goal,
            tasks=self.session.tasks,
            findings=findings_list,
        )
        
        logger.info("phase_completed", phase="synthesis", report_length=len(report))
        return report
    
    def compress_findings(self) -> str:
        """Create compressed summary of findings for replanning."""
        findings = list(self.session.findings.values())
        if not findings:
            return "No findings yet."
        
        # Group by task
        by_task = {}
        for finding in findings:
            if finding.task_id not in by_task:
                by_task[finding.task_id] = []
            by_task[finding.task_id].append(finding)
        
        # Compress
        lines = []
        for task_id, task_findings in by_task.items():
            task = self.session.get_task_by_id(task_id)
            lines.append(f"Task: {task.description}")
            for f in task_findings:
                lines.append(f"  - {f.claim}")
        
        return "\n".join(lines)
    
    def generate_transcript(self) -> str:
        """Generate Markdown transcript of session."""
        # Implementation in separate method for clarity
        pass
```

### 2. Planner (`src/agent/planner.py`)

**Responsibility:** Goal → Tasks decomposition using LLM.

```python
from typing import List
from uuid import uuid4

from ..models.task import ResearchTask
from ..llm.client import OpenAIClient
from ..llm.prompts import PLANNER_SYSTEM_PROMPT, PLANNER_USER_PROMPT, REPLAN_PROMPT
from ..context.manager import ContextManager
from ..utils.logger import get_logger

logger = get_logger(__name__)

class Planner:
    """Decomposes goals into structured task plans."""
    
    def __init__(self, llm_client: OpenAIClient, context_manager: ContextManager):
        self.llm = llm_client
        self.context = context_manager
    
    def plan(self, goal: str) -> List[ResearchTask]:
        """Decompose goal into 3-8 structured tasks.
        
        Args:
            goal: Research goal
            
        Returns:
            List of ResearchTask objects
        """
        logger.info("planning_started", goal=goal)
        
        # Build prompt
        messages = [
            {"role": "user", "content": PLANNER_USER_PROMPT.format(goal=goal)}
        ]
        
        # Call LLM with structured output
        response = self.llm.generate(
            messages=messages,
            system_prompt=PLANNER_SYSTEM_PROMPT,
            response_format="json",  # Force JSON output
            max_tokens=2000,
            trace_name="planning",
        )
        
        # Parse JSON response
        import json
        try:
            task_data = json.loads(response)
            tasks = self.parse_task_json(task_data)
        except json.JSONDecodeError as e:
            logger.error("plan_parse_failed", error=str(e), response=response)
            raise ValueError(f"Failed to parse plan JSON: {e}")
        
        # Validate
        self.validate_plan(tasks)
        
        logger.info("planning_completed", task_count=len(tasks))
        return tasks
    
    def replan(
        self,
        goal: str,
        completed_tasks: List[ResearchTask],
        findings: str,
        remaining_tasks: List[ResearchTask],
    ) -> List[ResearchTask]:
        """Update plan based on findings.
        
        Args:
            goal: Original goal
            completed_tasks: Tasks already done
            findings: Compressed findings summary
            remaining_tasks: Tasks still pending
            
        Returns:
            Updated task list (only pending tasks)
        """
        logger.info("replanning_started")
        
        # Build replan prompt
        completed_str = "\n".join([f"- {t.description} ({t.status})" for t in completed_tasks])
        remaining_str = "\n".join([f"- {t.description}" for t in remaining_tasks])
        
        messages = [
            {
                "role": "user",
                "content": REPLAN_PROMPT.format(
                    goal=goal,
                    completed_tasks=completed_str,
                    findings=findings,
                    remaining_tasks=remaining_str,
                ),
            }
        ]
        
        response = self.llm.generate(
            messages=messages,
            system_prompt=PLANNER_SYSTEM_PROMPT,
            response_format="json",
            max_tokens=2000,
            trace_name="replanning",
        )
        
        # Parse
        import json
        task_data = json.loads(response)
        new_tasks = self.parse_task_json(task_data)
        
        logger.info(
            "replanning_completed",
            new_task_count=len(new_tasks),
            removed_count=len(remaining_tasks) - len(new_tasks),
        )
        
        return new_tasks
    
    def parse_task_json(self, data: dict) -> List[ResearchTask]:
        """Parse JSON into ResearchTask objects."""
        tasks = []
        for task_dict in data.get("tasks", []):
            task = ResearchTask(
                id=task_dict.get("id", f"task_{uuid4().hex[:8]}"),
                description=task_dict["description"],
                type=task_dict.get("type", "breadth"),
                depends_on=task_dict.get("depends_on", []),
                priority=task_dict.get("priority", "medium"),
                status="pending",
            )
            tasks.append(task)
        return tasks
    
    def validate_plan(self, tasks: List[ResearchTask]) -> None:
        """Validate task plan."""
        # Check count
        if len(tasks) < 3 or len(tasks) > 8:
            logger.warning("task_count_unusual", count=len(tasks))
        
        # Check dependencies
        task_ids = {t.id for t in tasks}
        for task in tasks:
            for dep in task.depends_on:
                if dep not in task_ids:
                    raise ValueError(f"Task {task.id} depends on non-existent task {dep}")
        
        # Check for cycles (simple check)
        # TODO: Implement proper topological sort validation
        
        # Check at least one breadth
        has_breadth = any(t.type == "breadth" for t in tasks)
        if not has_breadth:
            logger.warning("no_breadth_tasks")
```

### 3. Context Manager (`src/context/manager.py`)

**Responsibility:** Hybrid context management (Anthropic + Cursor + Windsurf patterns).

```python
from typing import List, Dict, Any
from dataclasses import dataclass
from ..llm.client import OpenAIClient
from .token_counter import count_tokens
from .memory import ExternalMemory
from .pruner import ContextPruner
from ..utils.logger import get_logger

logger = get_logger(__name__)

@dataclass
class ContextItem:
    """Single item in context."""
    content: str
    role: str  # "system", "user", "assistant", "tool"
    metadata: Dict[str, Any]
    token_count: int
    priority: int  # Higher = more important
    timestamp: float

class ContextManager:
    """Hybrid context management combining best practices."""
    
    MAX_CONTEXT_FILL_RATE = 0.70  # Compact at 70%
    FILE_THRESHOLD_TOKENS = 1000  # Convert to file if larger
    
    def __init__(self, llm_client: OpenAIClient, max_tokens: int = 120000):
        self.llm = llm_client
        self.max_tokens = max_tokens
        self.max_fill_tokens = int(max_tokens * self.MAX_CONTEXT_FILL_RATE)
        
        # Storage
        self.pinned: Dict[str, ContextItem] = {}  # Always included
        self.messages: List[ContextItem] = []  # Recent messages
        self.context_files: Dict[str, str] = {}  # File-based context
        
        # External memory
        self.memory = ExternalMemory()
        
        # Pruning
        self.pruner = ContextPruner(llm_client)
        
        # Stats
        self.compaction_count = 0
    
    def set_goal(self, goal: str) -> None:
        """Pin the research goal."""
        self.pinned["goal"] = ContextItem(
            content=f"RESEARCH GOAL: {goal}",
            role="system",
            metadata={"type": "goal"},
            token_count=count_tokens(goal),
            priority=100,  # Highest priority
            timestamp=time.time(),
        )
    
    def set_current_task(self, task_description: str) -> None:
        """Update current task (pinned)."""
        self.pinned["current_task"] = ContextItem(
            content=f"CURRENT TASK: {task_description}",
            role="system",
            metadata={"type": "current_task"},
            token_count=count_tokens(task_description),
            priority=90,
            timestamp=time.time(),
        )
    
    def add_message(self, role: str, content: str, metadata: Dict = None) -> None:
        """Add message to context."""
        token_count = count_tokens(content)
        
        # Check if should convert to file
        if token_count > self.FILE_THRESHOLD_TOKENS and role == "tool":
            file_id = self.convert_to_file(content, metadata or {})
            content = f"Large output stored in {file_id}: {self.summarize_for_file(content)}"
            token_count = count_tokens(content)
        
        item = ContextItem(
            content=content,
            role=role,
            metadata=metadata or {},
            token_count=token_count,
            priority=self.compute_priority(role, metadata or {}),
            timestamp=time.time(),
        )
        
        self.messages.append(item)
        
        # Check if compaction needed
        if self.should_compact():
            self.compact()
    
    def compact(self) -> None:
        """Proactive context compaction."""
        logger.info(
            "context_compaction_started",
            current_tokens=self.get_current_tokens(),
            fill_rate=self.get_fill_rate(),
        )
        
        before_tokens = self.get_current_tokens()
        
        # 1. Remove stale tool calls (Anthropic pattern)
        self.messages = self.pruner.remove_stale_tool_calls(self.messages, keep_recent=5)
        
        # 2. Archive low-priority items to external memory
        self.messages = self.archive_low_priority(self.messages)
        
        # 3. Compress reasoning chains (TODO: Implement if needed)
        
        after_tokens = self.get_current_tokens()
        saved = before_tokens - after_tokens
        
        self.compaction_count += 1
        
        logger.info(
            "context_compaction_completed",
            tokens_before=before_tokens,
            tokens_after=after_tokens,
            tokens_saved=saved,
            compaction_count=self.compaction_count,
        )
    
    def get_context_for_llm(self) -> List[Dict[str, str]]:
        """Assemble final context for LLM call."""
        context = []
        
        # 1. Pinned items (always included)
        for key in ["goal", "current_task"]:
            if key in self.pinned:
                context.append(
                    {
                        "role": self.pinned[key].role,
                        "content": self.pinned[key].content,
                    }
                )
        
        # 2. Relevant memories (if any)
        if "current_task" in self.pinned:
            memories = self.memory.retrieve(query=self.pinned["current_task"].content, top_k=3)
            if memories:
                context.append(
                    {
                        "role": "system",
                        "content": f"RELEVANT CONTEXT FROM PREVIOUS TASKS:\n{memories}",
                    }
                )
        
        # 3. Recent messages (last N)
        recent = self.messages[-10:]  # Keep last 10
        for item in recent:
            context.append(
                {
                    "role": item.role,
                    "content": item.content,
                }
            )
        
        return context
    
    def should_compact(self) -> bool:
        """Check if compaction needed."""
        return self.get_current_tokens() > self.max_fill_tokens
    
    def get_current_tokens(self) -> int:
        """Calculate current token usage."""
        total = 0
        
        # Pinned
        for item in self.pinned.values():
            total += item.token_count
        
        # Messages
        for item in self.messages:
            total += item.token_count
        
        return total
    
    def get_fill_rate(self) -> float:
        """Get context fill rate (0.0-1.0)."""
        return self.get_current_tokens() / self.max_tokens
    
    def convert_to_file(self, content: str, metadata: Dict) -> str:
        """Convert large content to file reference (Cursor pattern)."""
        file_id = f"context_file_{uuid4().hex[:8]}"
        self.context_files[file_id] = content
        
        logger.info(
            "content_converted_to_file",
            file_id=file_id,
            original_tokens=count_tokens(content),
        )
        
        return file_id
    
    def summarize_for_file(self, content: str, max_length: int = 200) -> str:
        """Generate summary for file reference."""
        # Simple truncation for MVP
        # TODO: Use LLM for better summaries
        return content[:max_length] + "..." if len(content) > max_length else content
    
    def compute_priority(self, role: str, metadata: Dict) -> int:
        """Compute priority score for context item."""
        # System messages = high
        if role == "system":
            return 80
        
        # Recent tool calls = medium
        if role == "tool":
            return 50
        
        # User/assistant = medium-low
        return 40
    
    def archive_low_priority(self, messages: List[ContextItem]) -> List[ContextItem]:
        """Archive low-priority items to external memory."""
        kept = []
        for item in messages:
            if item.priority < 40 and item.role == "tool":
                # Archive to memory
                self.memory.store(
                    content=item.content,
                    metadata=item.metadata,
                    timestamp=item.timestamp,
                )
                logger.debug("item_archived", role=item.role, metadata=item.metadata)
            else:
                kept.append(item)
        
        return kept
```

---

## 5. LLM Integration (OpenAI + LangFuse)

### OpenAI + LangFuse Client (`src/llm/client.py`)

```python
from openai import OpenAI
from langfuse.openai import openai as langfuse_openai
from typing import List, Dict, Optional
from ..utils.logger import get_logger
from ..utils.config import get_config

logger = get_logger(__name__)

class OpenAIClient:
    """Wrapper for OpenAI API with LangFuse tracing."""
    
    DEFAULT_MODEL = "gpt-5.2"
    DEFAULT_MAX_TOKENS = 4096
    DEFAULT_TEMPERATURE = 0.7
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        langfuse_public_key: Optional[str] = None,
        langfuse_secret_key: Optional[str] = None,
        langfuse_host: Optional[str] = None,
    ):
        config = get_config()
        
        self.api_key = api_key or config.openai_api_key
        self.model = model or config.llm_model or self.DEFAULT_MODEL
        
        # Initialize OpenAI client with LangFuse
        self.client = langfuse_openai(
            api_key=self.api_key,
            langfuse_public_key=langfuse_public_key or config.langfuse_public_key,
            langfuse_secret_key=langfuse_secret_key or config.langfuse_secret_key,
            langfuse_host=langfuse_host or config.langfuse_host or "https://cloud.langfuse.com",
        )
        
        self.current_session_id: Optional[str] = None
        self.current_trace_id: Optional[str] = None
        
        logger.info("openai_client_initialized", model=self.model)
    
    def set_session_id(self, session_id: str) -> None:
        """Set LangFuse session ID for grouping traces."""
        self.current_session_id = session_id
    
    def generate(
        self,
        messages: List[Dict[str, str]],
        system_prompt: str,
        max_tokens: int = DEFAULT_MAX_TOKENS,
        temperature: float = DEFAULT_TEMPERATURE,
        response_format: Optional[str] = None,  # "json" or None
        trace_name: str = "llm_call",
    ) -> str:
        """Generate completion from OpenAI with LangFuse tracing.
        
        Args:
            messages: List of message dicts with role and content
            system_prompt: System prompt
            max_tokens: Max tokens to generate
            temperature: Sampling temperature
            response_format: Force JSON output if "json"
            trace_name: Name for LangFuse trace
            
        Returns:
            Generated text
        """
        # Prepend system prompt
        full_messages = [{"role": "system", "content": system_prompt}] + messages
        
        # Add JSON instruction if needed
        if response_format == "json":
            full_messages[0]["content"] += "\n\nMUST respond with valid JSON only. No markdown, no explanations, just pure JSON."
        
        try:
            # LangFuse tracing metadata
            langfuse_params = {
                "name": trace_name,
                "session_id": self.current_session_id,
                "metadata": {
                    "model": self.model,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                    "response_format": response_format,
                },
            }
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=full_messages,
                max_tokens=max_tokens,
                temperature=temperature,
                response_format={"type": "json_object"} if response_format == "json" else None,
                **langfuse_params,  # LangFuse auto-traces
            )
            
            # Extract text
            text = response.choices[0].message.content
            
            # Log usage
            logger.info(
                "llm_call_completed",
                input_tokens=response.usage.prompt_tokens,
                output_tokens=response.usage.completion_tokens,
                model=self.model,
                trace_name=trace_name,
            )
            
            return text
            
        except Exception as e:
            logger.error("llm_call_failed", error=str(e), trace_name=trace_name)
            raise
```

### Prompts (`src/llm/prompts.py`)

```python
# Planner Role Prompt
PLANNER_SYSTEM_PROMPT = """You are an expert research planner specializing in legal research.

Your task is to break down high-level research goals into structured, actionable task plans.

Follow these principles:
1. **Breadth First, Depth Second:** Start with overview/general searches, then dive deep
2. **Dependencies:** Specify if a task depends on another (e.g., depth tasks depend on breadth)
3. **Actionable:** Each task should have a clear action verb (search, analyze, compare, etc.)
4. **Specific:** Avoid vague tasks—be concrete about what to find

Output Format (strict JSON):
{
  "tasks": [
    {
      "id": "task1",
      "description": "Search for overview of GDPR AI regulations",
      "type": "breadth",  // "breadth" | "depth" | "synthesis"
      "depends_on": [],  // List of task IDs
      "priority": "high"  // "high" | "medium" | "low"
    }
  ]
}

Examples:

**Goal:** Research GDPR requirements for AI systems in healthcare

**Tasks:**
- task1 (breadth): Search for GDPR AI compliance overview
- task2 (breadth): Search for healthcare data protection regulations
- task3 (depth): Analyze GDPR Article 22 (automated decisions)
- task4 (depth): Review EDPB guidelines on AI in healthcare
- task5 (depth): Identify specific compliance requirements

**Goal:** Compare GDPR and CCPA privacy requirements

**Tasks:**
- task1 (breadth): Overview of GDPR key provisions
- task2 (breadth): Overview of CCPA key provisions
- task3 (depth): Compare data subject rights
- task4 (depth): Compare enforcement mechanisms
- task5 (synthesis): Create comparison matrix

Generate 3-8 tasks. No more, no less."""

PLANNER_USER_PROMPT = """Research Goal: {goal}

Generate a structured research plan following the format specified."""

# Replanning Prompt
REPLAN_PROMPT = """You are replanning a research project based on intermediate findings.

**Original Goal:** {goal}

**Completed Tasks:**
{completed_tasks}

**Findings So Far:**
{findings}

**Remaining Planned Tasks:**
{remaining_tasks}

Based on what we've learned, should we:
- Add new depth tasks to explore important subtopics?
- Remove tasks that are no longer relevant?
- Keep the current plan?

Output updated task list (only pending/new tasks) in JSON format."""

# Worker Role Prompt
WORKER_SYSTEM_PROMPT = """You are a research execution specialist.

Your job is to execute individual research tasks using available tools.

**Available Tools:**
1. `web_search(query: str)` - Search the web for current information
2. `read_webpage(url: str)` - Read and extract text from a webpage
3. `read_context_file(file_id: str)` - Retrieve archived content

For each task:
1. Decide which tools to use
2. Formulate precise tool inputs
3. Execute tools
4. Extract key findings from results

**Always cite sources for every fact.**"""

WORKER_USER_PROMPT = """**Current Task:** {task_description}

**Relevant Context:** {context}

Execute this task and extract key findings. Use tools as needed."""

# Synthesizer Role Prompt
SYNTHESIZER_SYSTEM_PROMPT = """You are a legal research analyst synthesizing research findings.

Your task is to create a comprehensive research report from structured findings.

**Report Structure:**
1. Executive Summary (2-3 paragraphs)
2. Detailed Findings (organized by theme/topic)
3. Key Takeaways (bullet points)
4. Sources (numbered citations)

**Requirements:**
- Every claim MUST have an inline citation [N]
- Use professional legal writing style
- Be comprehensive but concise
- No speculation or unsupported claims
- Organize findings logically

**Citation Format:**
- Inline: [1], [2], [3]
- Sources section: [1] Title. URL. Accessed DATE."""

SYNTHESIZER_USER_PROMPT = """**Research Goal:** {goal}

**Findings:**
{findings}

Generate a comprehensive research report following the specified structure."""
```

---

## 6. Tool System

### Web Search Tool (`src/tools/web_search.py`)

```python
import httpx
from typing import List, Dict, Any
from .base import Tool
from ..utils.logger import get_logger

logger = get_logger(__name__)

class WebSearchTool(Tool):
    """Tavily API web search tool."""
    
    def __init__(self, api_key: str, max_results: int = 5):
        self.api_key = api_key
        self.max_results = max_results
        self.base_url = "https://api.tavily.com/search"
    
    def execute(self, query: str, **kwargs) -> Dict[str, Any]:
        """Execute web search.
        
        Args:
            query: Search query string
            
        Returns:
            dict with results, query, timestamp
        """
        logger.info("web_search_started", query=query)
        
        payload = {
            "api_key": self.api_key,
            "query": query,
            "max_results": self.max_results,
            "search_depth": "basic",
        }
        
        try:
            with httpx.Client(timeout=30.0) as client:
                response = client.post(self.base_url, json=payload)
                response.raise_for_status()
                data = response.json()
            
            # Parse results
            results = []
            for item in data.get("results", []):
                results.append({
                    "title": item.get("title", ""),
                    "url": item.get("url", ""),
                    "content": item.get("content", ""),
                    "score": item.get("score", 0.0),
                    "published_date": item.get("published_date", ""),
                })
            
            logger.info("web_search_completed", query=query, result_count=len(results))
            
            return {
                "results": results,
                "query": query,
                "timestamp": datetime.utcnow().isoformat(),
            }
            
        except httpx.HTTPError as e:
            logger.error("web_search_failed", query=query, error=str(e))
            raise
    
    def name(self) -> str:
        return "web_search"
    
    def description(self) -> str:
        return "Search the web for current information using Tavily API"
```

---

## 8. Streamlit UI (`src/ui/`)

### Main App (`src/ui/app.py`)

```python
import streamlit as st
import time
from typing import Dict, Any
from ..agent.orchestrator import AgentOrchestrator
from ..llm.client import OpenAIClient
from ..context.manager import ContextManager
from ..tools.registry import ToolRegistry
from ..utils.config import get_config
from ..utils.logger import get_logger
from .components.task_viewer import display_tasks
from .components.progress import display_progress
from .components.trace_viewer import display_langfuse_link
from .components.report_viewer import display_report

logger = get_logger(__name__)

# Page config
st.set_page_config(
    page_title="Legal Research Agent",
    page_icon="⚖️",
    layout="wide",
)

# Custom CSS
st.markdown("""
<style>
.main-header {
    font-size: 2.5rem;
    font-weight: bold;
    color: #1E3A8A;
}
.task-complete {
    color: #10B981;
}
.task-in-progress {
    color: #F59E0B;
}
.task-failed {
    color: #EF4444;
}
</style>
""", unsafe_allow_html=True)

def initialize_agent():
    """Initialize agent components."""
    config = get_config()
    
    llm_client = OpenAIClient()
    context_manager = ContextManager(llm_client)
    tool_registry = ToolRegistry(config)
    
    orchestrator = AgentOrchestrator(
        llm_client=llm_client,
        context_manager=context_manager,
        tool_registry=tool_registry,
    )
    
    return orchestrator

def main():
    """Main Streamlit app."""
    
    # Header
    st.markdown('<p class="main-header">⚖️ Legal Research Assistant</p>', unsafe_allow_html=True)
    st.markdown("AI-powered deep research agent with real-time progress tracking")
    
    # Sidebar config
    with st.sidebar:
        st.header("Configuration")
        
        model = st.selectbox(
            "LLM Model",
            ["gpt-5.2", "gpt-4o"],
            index=0,
        )
        
        max_replanning = st.slider(
            "Max Replanning Rounds",
            min_value=0,
            max_value=3,
            value=2,
        )
        
        st.divider()
        
        st.header("About")
        st.info("""
        This agent:
        - Decomposes goals into structured tasks
        - Executes research using real tools
        - Manages context efficiently
        - Synthesizes findings with citations
        - Traces all LLM calls in LangFuse
        """)
    
    # Main input
    goal = st.text_area(
        "Enter Research Goal",
        placeholder="Example: Research GDPR requirements for AI systems in healthcare",
        height=100,
    )
    
    col1, col2 = st.columns([1, 4])
    
    with col1:
        start_button = st.button("🚀 Start Research", type="primary", use_container_width=True)
    
    with col2:
        if "session_data" in st.session_state:
            st.download_button(
                "📥 Download Report",
                data=st.session_state.final_report,
                file_name="research_report.md",
                mime="text/markdown",
            )
    
    # Research execution
    if start_button and goal:
        st.divider()
        
        # Initialize agent
        with st.spinner("Initializing agent..."):
            orchestrator = initialize_agent()
        
        # Progress containers
        progress_container = st.empty()
        tasks_container = st.empty()
        status_container = st.empty()
        
        # Execute research
        try:
            # Start research
            status_container.info("🔄 Planning research tasks...")
            
            result = orchestrator.research(goal)
            
            # Display results
            st.success("✅ Research completed!")
            
            # Store in session
            st.session_state.final_report = result["final_report"]
            st.session_state.session_data = result["session"]
            
            # Display session stats
            col1, col2, col3, col4 = st.columns(4)
            stats = result["session"]["stats"]
            
            with col1:
                st.metric("Total Tasks", stats["total_tasks"])
            with col2:
                st.metric("Completed", stats["completed_tasks"])
            with col3:
                st.metric("Findings", stats["total_findings"])
            with col4:
                st.metric("Replanning Rounds", stats["replanning_count"])
            
            # Display LangFuse link
            display_langfuse_link(result["session"]["langfuse_session_id"])
            
            # Display report
            st.divider()
            st.header("📄 Research Report")
            display_report(result["final_report"])
            
        except Exception as e:
            st.error(f"❌ Research failed: {str(e)}")
            logger.error("research_failed_ui", error=str(e))

if __name__ == "__main__":
    main()
```

### Task Viewer Component (`src/ui/components/task_viewer.py`)

```python
import streamlit as st
from typing import List
from ...models.task import ResearchTask

def display_tasks(tasks: List[ResearchTask]):
    """Display task list with status indicators."""
    
    for i, task in enumerate(tasks, 1):
        # Status icon
        if task.status == "completed":
            icon = "✅"
            css_class = "task-complete"
        elif task.status == "in_progress":
            icon = "🔄"
            css_class = "task-in-progress"
        elif task.status == "failed":
            icon = "❌"
            css_class = "task-failed"
        else:
            icon = "⏳"
            css_class = ""
        
        # Display
        with st.expander(f"{icon} Task {i}: {task.description}", expanded=(task.status == "in_progress")):
            col1, col2 = st.columns([1, 3])
            
            with col1:
                st.markdown(f"**Type:** {task.type}")
                st.markdown(f"**Priority:** {task.priority}")
                st.markdown(f"**Status:** {task.status}")
            
            with col2:
                if task.depends_on:
                    st.markdown(f"**Depends on:** {', '.join(task.depends_on)}")
                
                if task.findings:
                    st.markdown(f"**Findings:** {len(task.findings)}")
                
                if task.error:
                    st.error(f"Error: {task.error}")
```

---

## 9. Configuration

### config.yaml

```yaml
# Application Configuration
app:
  name: "Legal Research Assistant"
  version: "2.0.0"
  log_level: "INFO"  # DEBUG, INFO, WARNING, ERROR

# LLM Configuration
llm:
  provider: "openai"
  model: "gpt-5.2"
  max_tokens: 4096
  temperature: 0.7
  max_context_tokens: 120000  # GPT-5.2 context window

# LangFuse Configuration
langfuse:
  enabled: true
  host: "https://cloud.langfuse.com"
  # Keys in .env: LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY

# Agent Configuration
agent:
  max_replanning_rounds: 2
  max_tasks_per_plan: 8
  min_tasks_per_plan: 3

# Context Management
context:
  max_fill_rate: 0.70  # Compact at 70%
  file_threshold_tokens: 1000
  keep_recent_tool_calls: 5
  keep_recent_messages: 10

# Tools Configuration
tools:
  web_search:
    provider: "tavily"
    max_results: 5
    search_depth: "basic"  # "basic" or "advanced"
    timeout_seconds: 30
  
  web_page_reader:
    timeout_seconds: 10
    max_content_length: 5000
    retry_count: 2

# Streamlit UI
ui:
  theme: "light"  # "light" or "dark"
  enable_traces: true  # Show LangFuse trace links
  auto_refresh_interval: 2  # seconds

# Logging
logging:
  format: "json"  # "json" or "text"
  output_dir: ".logs"
  session_transcript: true

# Output
output:
  dir: ".output"
  save_session_json: true
  save_transcript_md: true
```

### .env.example

```bash
# API Keys
OPENAI_API_KEY=sk-proj-...
TAVILY_API_KEY=tvly-...

# LangFuse (Optional - for observability)
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_HOST=https://cloud.langfuse.com

# Optional: Override config
LLM_MODEL=gpt-5.2
LOG_LEVEL=INFO
MAX_REPLANNING=2
```

---

## 10. Testing Strategy

### Test Scenarios (`tests/scenarios/`)

Create `EVALUATION.md` with:

1. **Scenario 1: Basic Research**
   - Goal: "Research GDPR Article 22"
   - Expected: 3-5 tasks, finds article, proper citations
   - Time: ~2 minutes

2. **Scenario 2: Complex Research**
   - Goal: "Compare GDPR and CCPA AI requirements"
   - Expected: 6-8 tasks, replanning, comparison table
   - Time: ~5 minutes

3. **Scenario 3: Context Stress Test**
   - Goal: Broad topic requiring 15+ searches
   - Expected: Context stays <70%, no overflow
   - Time: Varies

4. **Scenario 4: Tool Failure**
   - Goal: Normal research with simulated failure
   - Expected: Retries work, continues execution
   - Time: Varies

5. **Scenario 5: Ambiguous Goal**
   - Goal: "AI law"
   - Expected: Reasonable assumptions, sensible plan
   - Time: ~3 minutes

### Manual Testing Checklist

```markdown
## Pre-Flight Checks
- [ ] API keys configured
- [ ] Dependencies installed
- [ ] Streamlit app loads
- [ ] LangFuse connection works

## Functional Tests
- [ ] Scenario 1 passes
- [ ] Scenario 2 passes
- [ ] Scenario 3 passes
- [ ] Scenario 4 passes
- [ ] Scenario 5 passes

## Context Management Tests
- [ ] Token counting accurate
- [ ] Compaction triggers at 70%
- [ ] File conversion works
- [ ] External memory retrieval works

## UI Tests
- [ ] Real-time progress updates
- [ ] Task status displays correctly
- [ ] Report download works
- [ ] LangFuse trace links work

## Output Quality
- [ ] Reports have proper structure
- [ ] All claims have citations
- [ ] No hallucinated facts
- [ ] Professional writing quality

## Edge Cases
- [ ] Empty goal handled
- [ ] Very broad goal handled
- [ ] All tools fail scenario
- [ ] Network timeout handling
```

### TESTING_GUIDE.md (NEW)

**Create comprehensive testing guide with:**
- Automated test setup (pytest)
- Mock LLM responses for unit tests
- Integration test procedures
- Performance benchmarks
- Regression test suite

---

## 11. Deployment

### Running the Application

```bash
# Install dependencies
pip install -r requirements.txt

# Configure
cp .env.example .env
# Edit .env with your API keys

# Run Streamlit UI (primary)
streamlit run streamlit_app.py

# Run CLI (fallback)
python main.py research "Research GDPR requirements for AI systems"

# Interactive mode
python main.py interactive

# With custom config
python main.py research "Your goal" --model gpt-5.2 --verbose
```

### Requirements (`requirements.txt`)

```txt
# Core
openai==1.12.0
langfuse==2.23.0
httpx==0.27.0
python-dotenv==1.0.0
pyyaml==6.0.1
click==8.1.7
rich==13.7.0

# UI
streamlit==1.30.0
streamlit-extras==0.3.6

# Tools
beautifulsoup4==4.12.3
lxml==5.1.0

# Context Management
tiktoken==0.6.0

# Logging
structlog==24.1.0

# Development
mypy==1.8.0
ruff==0.2.0
pytest==8.0.0
pytest-asyncio==0.23.0
```

---

## Implementation Priority

### Phase 1: Core Infrastructure (Hour 1)
1. Project structure
2. Data models (Task, Finding, Session)
3. Config loader
4. Logger setup
5. Streamlit skeleton

### Phase 2: Agent Loop (Hour 2-3)
6. Orchestrator shell
7. Planner implementation
8. Executor shell
9. Basic LLM client (OpenAI + LangFuse)

### Phase 3: Context Management (Hour 3-4)
10. Token counter
11. Context manager
12. Pruner
13. External memory

### Phase 4: Tools (Hour 4-5)
14. Tool registry
15. Web search (Tavily)
16. Document reader
17. Error handling

### Phase 5: Streamlit UI (Hour 5-5.5)
18. Main app layout
19. Task viewer component
20. Progress indicators
21. Report display

### Phase 6: Integration & Testing (Hour 5.5-6)
22. Connect all components
23. Test basic scenario
24. Fix bugs
25. Polish output

### Phase 7: Documentation (Hour 6-6.5)
26. README
27. EVALUATION.md
28. TESTING_GUIDE.md
29. Session transcript
30. Code comments

### Phase 8: Demo Video (Hour 6.5-7)
31. Script prepared
32. Screen recorded (Streamlit demo)
33. Video uploaded

---

**Document Status:** Final v2.0 - Ready for Windsurf Implementation

**Usage:** Provide PRD_v2.md, FEATURES_v2.md, TECH_SPEC_v2.md to Windsurf for code generation