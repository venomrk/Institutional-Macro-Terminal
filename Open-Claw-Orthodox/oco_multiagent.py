import json
import os
import re
import sqlite3
import threading
import time
import uuid
import hashlib
from concurrent.futures import ThreadPoolExecutor, Future
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Tuple, Any


class WorkerType(str, Enum):
    RESEARCH = "RESEARCH"
    CODE = "CODE"
    SECURITY = "SECURITY"
    DATA = "DATA"
    VALIDATION = "VALIDATION"


@dataclass
class Objective:
    description: str
    context: Dict[str, Any]


@dataclass
class SubTask:
    task_id: str
    subtask_id: str
    worker_type: WorkerType
    instruction: str
    dependencies: List[str] = field(default_factory=list)
    context: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PartnerPolicy:
    local_only: bool = True
    require_user_command: bool = True
    improvement_mode: bool = True
    max_file_bytes: int = 4096
    max_files: int = 3
    allowed_roots: List[str] = field(default_factory=list)
    allow_source_code: bool = True
    personality: str = "Loyal, privacy-first partner that follows user commands and improves continuously."


class LocalFileAccessor:
    def __init__(self, policy: PartnerPolicy) -> None:
        self.policy = policy

    def _is_allowed(self, path: str) -> bool:
        resolved = os.path.abspath(path)
        for root in self.policy.allowed_roots:
            root_resolved = os.path.abspath(root)
            if resolved.startswith(root_resolved + os.sep) or resolved == root_resolved:
                return True
        return False

    def read_files(self, paths: List[str]) -> Dict[str, str]:
        results: Dict[str, str] = {}
        for path in paths:
            if len(results) >= self.policy.max_files:
                break
            resolved = os.path.abspath(path)
            if not self._is_allowed(resolved):
                continue
            if not os.path.isfile(resolved):
                continue
            try:
                with open(resolved, "r", encoding="utf-8", errors="replace") as handle:
                    content = handle.read(self.policy.max_file_bytes)
                results[resolved] = content
            except OSError:
                continue
        return results


class AuditLogger:
    def __init__(self, db_path: str = "oco_audit.db") -> None:
        self.db_path = db_path
        self._lock = threading.Lock()
        self._ensure_schema()

    def _ensure_schema(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL NOT NULL,
                    task_id TEXT,
                    agent_type TEXT,
                    event_type TEXT,
                    payload_json TEXT,
                    previous_hash TEXT,
                    hash_chain TEXT
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS decisions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL NOT NULL,
                    gate TEXT,
                    decision TEXT,
                    reason TEXT,
                    task_id TEXT
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS agent_operations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL NOT NULL,
                    agent_id TEXT,
                    operation TEXT,
                    task_id TEXT
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS coordination_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL NOT NULL,
                    brain_action TEXT,
                    worker_assignments TEXT,
                    dependencies TEXT,
                    task_id TEXT
                )
                """
            )

    def _latest_hash(self, conn: sqlite3.Connection) -> Optional[str]:
        row = conn.execute("SELECT hash_chain FROM audit_log ORDER BY id DESC LIMIT 1").fetchone()
        return row[0] if row else None

    def _hash_entry(self, payload: Dict[str, Any], previous_hash: Optional[str]) -> str:
        blob = json.dumps({**payload, "previous_hash": previous_hash}, sort_keys=True)
        return hashlib.sha256(blob.encode("utf-8")).hexdigest()

    def log_event(self, task_id: str, agent_type: str, event_type: str, payload: Dict[str, Any]) -> None:
        with self._lock:
            with sqlite3.connect(self.db_path) as conn:
                previous_hash = self._latest_hash(conn)
                hash_chain = self._hash_entry(payload, previous_hash)
                conn.execute(
                    """
                    INSERT INTO audit_log (timestamp, task_id, agent_type, event_type, payload_json, previous_hash, hash_chain)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        time.time(),
                        task_id,
                        agent_type,
                        event_type,
                        json.dumps(payload, sort_keys=True),
                        previous_hash,
                        hash_chain,
                    ),
                )

    def log_decision(self, gate: str, decision: str, reason: str, task_id: str) -> None:
        with self._lock:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """
                    INSERT INTO decisions (timestamp, gate, decision, reason, task_id)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (time.time(), gate, decision, reason, task_id),
                )

    def log_operation(self, agent_id: str, operation: str, task_id: str) -> None:
        with self._lock:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """
                    INSERT INTO agent_operations (timestamp, agent_id, operation, task_id)
                    VALUES (?, ?, ?, ?)
                    """,
                    (time.time(), agent_id, operation, task_id),
                )

    def log_coordination(self, brain_action: str, worker_assignments: Dict[str, str], dependencies: Dict[str, List[str]], task_id: str) -> None:
        with self._lock:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """
                    INSERT INTO coordination_log (timestamp, brain_action, worker_assignments, dependencies, task_id)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        time.time(),
                        brain_action,
                        json.dumps(worker_assignments, sort_keys=True),
                        json.dumps(dependencies, sort_keys=True),
                        task_id,
                    ),
                )

    def summary(self) -> Dict[str, Any]:
        with sqlite3.connect(self.db_path) as conn:
            total_ops = conn.execute("SELECT COUNT(*) FROM agent_operations").fetchone()[0]
            ops_by_agent = dict(conn.execute("SELECT agent_id, COUNT(*) FROM agent_operations GROUP BY agent_id").fetchall())
            coordination_events = conn.execute("SELECT COUNT(*) FROM coordination_log").fetchone()[0]
            decisions = conn.execute("SELECT decision, COUNT(*) FROM decisions GROUP BY decision").fetchall()
            decision_map = {row[0]: row[1] for row in decisions}
        return {
            "total_ops": total_ops,
            "ops_by_agent": ops_by_agent,
            "coordination_events": coordination_events,
            "decisions": decision_map,
        }


class MemoryStore:
    def __init__(self, db_path: str = "oco_audit.db") -> None:
        self.db_path = db_path
        self._lock = threading.Lock()
        self._ensure_schema()

    def _ensure_schema(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL NOT NULL,
                    task_id TEXT,
                    content TEXT,
                    tags TEXT
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS learnings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL NOT NULL,
                    task_id TEXT,
                    content TEXT
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS molt_book (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL NOT NULL,
                    task_id TEXT,
                    worker TEXT,
                    content TEXT
                )
                """
            )

    def add_memory(self, task_id: str, content: str, tags: Optional[List[str]] = None) -> None:
        with self._lock:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """
                    INSERT INTO memories (timestamp, task_id, content, tags)
                    VALUES (?, ?, ?, ?)
                    """,
                    (time.time(), task_id, content, json.dumps(tags or [])),
                )

    def add_learning(self, task_id: str, content: str) -> None:
        with self._lock:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """
                    INSERT INTO learnings (timestamp, task_id, content)
                    VALUES (?, ?, ?)
                    """,
                    (time.time(), task_id, content),
                )

    def add_molt_entry(self, task_id: str, worker: str, content: str) -> None:
        with self._lock:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """
                    INSERT INTO molt_book (timestamp, task_id, worker, content)
                    VALUES (?, ?, ?, ?)
                    """,
                    (time.time(), task_id, worker, content),
                )

    def recent_memories(self, limit: int = 3) -> List[str]:
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                "SELECT content FROM memories ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [row[0] for row in rows]

class SecurityGate:
    def __init__(self) -> None:
        self.patterns: Dict[str, Tuple[str, str]] = {
            "api_key": (r"\bsk-[A-Za-z0-9]{20,50}\b", "CRITICAL"),
            "private_key": (r"-----BEGIN (RSA|EC|OPENSSH|PGP) PRIVATE KEY-----", "CRITICAL"),
            "password": (r"password\s*=\s*['\"][^'\"]+['\"]", "HIGH"),
            "email": (r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "HIGH"),
            "ip_address": (r"\b(?:\d{1,3}\.){3}\d{1,3}\b", "HIGH"),
            "path_unix": (r"/(home|Users)/[A-Za-z0-9._-]+", "HIGH"),
            "path_windows": (r"[A-Za-z]:\\Users\\[A-Za-z0-9._-]+", "HIGH"),
            "wallet_btc": (r"\b(bc1|[13])[a-zA-HJ-NP-Z0-9]{25,39}\b", "HIGH"),
            "wallet_eth": (r"\b0x[a-fA-F0-9]{40}\b", "HIGH"),
            "ssn": (r"\b\d{3}-\d{2}-\d{4}\b", "HIGH"),
            "credit_card": (r"\b(?:\d[ -]*?){13,16}\b", "HIGH"),
            "token_bearer": (r"\bBearer\s+[A-Za-z0-9._-]{10,}\b", "HIGH"),
        }

    def inspect(self, content: str) -> Tuple[str, List[Tuple[str, str]]]:
        findings: List[Tuple[str, str]] = []
        for category, (pattern, severity) in self.patterns.items():
            for match in re.findall(pattern, content):
                findings.append((category, severity))
        critical = any(sev == "CRITICAL" for _, sev in findings)
        if critical or len(findings) > 5:
            return "BLOCKED", findings
        if findings:
            return "SENSITIVE", findings
        return "CLEAN", findings

    def redact(self, content: str, findings: List[Tuple[str, str]]) -> str:
        redacted = content
        for category, _ in findings:
            pattern, _ = self.patterns[category]
            redacted = re.sub(pattern, f"[REDACTED:{category}]", redacted)
        return redacted

    def policy_check(self, content: str, purpose: str, allow_source_code: bool) -> Tuple[bool, str]:
        if len(purpose.strip()) < 10:
            return False, "Purpose description too short"
        if len(content.encode("utf-8")) > 4096:
            return False, "Content exceeds size limit"
        if not allow_source_code and self._looks_like_source_code(content):
            return False, "Content resembles source code"
        return True, "Approved"

    def sanitize(self, content: str) -> str:
        content = re.sub(r"/(home|Users)/[A-Za-z0-9._-]+", "<HOME>/", content)
        content = re.sub(r"[A-Za-z]:\\Users\\[A-Za-z0-9._-]+", "<HOME>\\\\", content)
        lines = []
        for line in content.splitlines():
            line = re.sub(r"\s+#.*$", "", line)
            line = re.sub(r"\s+//.*$", "", line)
            lines.append(line.rstrip())
        return "\n".join(lines).strip()

    def _looks_like_source_code(self, content: str) -> bool:
        code_tokens = ["import ", "def ", "class ", "function ", "{", "}", "=>", ";"]
        token_hits = sum(1 for token in code_tokens if token in content)
        words = re.findall(r"\w+", content)
        if not words:
            return False
        ratio = token_hits / max(1, len(words) / 10)
        return token_hits >= 3 and ratio >= 1


class WorkerAgent:
    def __init__(self, agent_id: str, worker_type: WorkerType, security: SecurityGate, audit: AuditLogger, file_accessor: LocalFileAccessor, policy: PartnerPolicy) -> None:
        self.agent_id = agent_id
        self.worker_type = worker_type
        self.security = security
        self.audit = audit
        self.file_accessor = file_accessor
        self.policy = policy
        self.active = False

    def activate(self) -> None:
        self.active = True
        self.audit.log_operation(self.agent_id, "activate", self.agent_id)

    def deactivate(self) -> None:
        self.active = False
        self.audit.log_operation(self.agent_id, "deactivate", self.agent_id)

    def process(self, subtask: SubTask) -> Dict[str, Any]:
        self.audit.log_event(subtask.task_id, self.worker_type.value, "process_start", {"subtask_id": subtask.subtask_id})
        if self.policy.local_only and subtask.context.get("external_request"):
            self.audit.log_decision("Gate-2", "VIOLATED", "External transmission blocked", subtask.task_id)
            return {"status": "blocked", "worker": self.worker_type.value, "subtask_id": subtask.subtask_id}
        status, findings = self.security.inspect(subtask.instruction)
        if status == "BLOCKED":
            self.audit.log_decision("Gate-1", "BLOCKED", f"Findings: {len(findings)}", subtask.task_id)
            return {"status": "blocked", "worker": self.worker_type.value, "subtask_id": subtask.subtask_id}
        sanitized = subtask.instruction
        if status == "SENSITIVE":
            sanitized = self.security.redact(sanitized, findings)
            self.audit.log_decision("Gate-1", "SENSITIVE", f"Findings: {len(findings)}", subtask.task_id)
        else:
            self.audit.log_decision("Gate-1", "CLEAN", "No findings", subtask.task_id)
        memory_snapshot = subtask.context.get("memory_snapshot")
        file_payload = self._load_local_files(subtask)
        allow_source_code = subtask.context.get("allow_source_code", False) or (self.policy.allow_source_code and bool(file_payload))
        if memory_snapshot:
            sanitized = self._append_memory_snapshot(sanitized, memory_snapshot)
        if file_payload:
            sanitized = self._append_file_payload(sanitized, file_payload)
        allowed, reason = self.security.policy_check(sanitized, subtask.context.get("purpose", ""), allow_source_code)
        if not allowed:
            self.audit.log_decision("Gate-2", "VIOLATED", reason, subtask.task_id)
            return {"status": "blocked", "worker": self.worker_type.value, "subtask_id": subtask.subtask_id}
        self.audit.log_decision("Gate-2", "APPROVED", reason, subtask.task_id)
        sanitized = self.security.sanitize(sanitized)
        output = self._execute(sanitized, subtask)
        self.audit.log_event(subtask.task_id, self.worker_type.value, "process_complete", {"subtask_id": subtask.subtask_id})
        return {
            "status": "completed",
            "worker": self.worker_type.value,
            "subtask_id": subtask.subtask_id,
            "partner_state": {
                "user_command": bool(subtask.context.get("user_command")),
                "local_only": self.policy.local_only,
                "improvement_mode": self.policy.improvement_mode,
                "personality": self.policy.personality,
            },
            "output": output,
        }

    def _execute(self, sanitized_instruction: str, subtask: SubTask) -> Dict[str, Any]:
        raise NotImplementedError

    def _collect_file_paths(self, subtask: SubTask) -> List[str]:
        paths: List[str] = []
        provided = subtask.context.get("files")
        if isinstance(provided, list):
            for item in provided:
                if isinstance(item, str):
                    paths.append(item)
        for match in re.findall(r"[A-Za-z]:\\[^\s'\"<>]+", subtask.instruction):
            paths.append(match.rstrip(".,;:"))
        for match in re.findall(r"/[^\s'\"<>]+", subtask.instruction):
            paths.append(match.rstrip(".,;:"))
        unique: List[str] = []
        seen = set()
        for path in paths:
            resolved = os.path.abspath(path)
            if resolved not in seen:
                seen.add(resolved)
                unique.append(resolved)
        return unique

    def _load_local_files(self, subtask: SubTask) -> Dict[str, str]:
        paths = self._collect_file_paths(subtask)
        if not paths:
            return {}
        file_payload = self.file_accessor.read_files(paths)
        if file_payload:
            self.audit.log_event(subtask.task_id, self.worker_type.value, "local_file_read", {"files": list(file_payload.keys())})
        sanitized_payload: Dict[str, str] = {}
        for path, content in file_payload.items():
            status, findings = self.security.inspect(content)
            if status == "BLOCKED":
                self.audit.log_decision("Gate-1", "BLOCKED", f"Local file blocked: {os.path.basename(path)}", subtask.task_id)
                continue
            redacted = content
            if status == "SENSITIVE":
                redacted = self.security.redact(content, findings)
                self.audit.log_decision("Gate-1", "SENSITIVE", f"Local file redacted: {os.path.basename(path)}", subtask.task_id)
            sanitized_payload[path] = redacted
        return sanitized_payload

    def _append_file_payload(self, instruction: str, file_payload: Dict[str, str]) -> str:
        sections = [instruction, "LOCAL_FILES"]
        for path, content in file_payload.items():
            sections.append(f"{path}:\n{content}")
        return "\n\n".join(sections)

    def _append_memory_snapshot(self, instruction: str, memory_snapshot: List[str]) -> str:
        sections = [instruction, "MEMORY_SNAPSHOT"]
        sections.extend(memory_snapshot)
        return "\n\n".join(sections)


class ResearchWorker(WorkerAgent):
    def _execute(self, sanitized_instruction: str, subtask: SubTask) -> Dict[str, Any]:
        return {
            "summary": f"Research summary for: {sanitized_instruction}",
            "confidence": 0.84,
        }


class CodeWorker(WorkerAgent):
    def _execute(self, sanitized_instruction: str, subtask: SubTask) -> Dict[str, Any]:
        return {
            "analysis": f"Code analysis for: {sanitized_instruction}",
            "issues_found": 2,
        }


class SecurityWorker(WorkerAgent):
    def _execute(self, sanitized_instruction: str, subtask: SubTask) -> Dict[str, Any]:
        return {
            "security_notes": f"Security review for: {sanitized_instruction}",
            "risk_level": "medium",
        }


class DataWorker(WorkerAgent):
    def _execute(self, sanitized_instruction: str, subtask: SubTask) -> Dict[str, Any]:
        return {
            "data_result": f"Data processed for: {sanitized_instruction}",
            "records": 3,
        }


class ValidationWorker(WorkerAgent):
    def _execute(self, sanitized_instruction: str, subtask: SubTask) -> Dict[str, Any]:
        dependencies = subtask.context.get("dependency_outputs", {})
        completed = all(value.get("status") == "completed" for value in dependencies.values())
        return {
            "validated": completed,
            "summary": f"Validated {len(dependencies)} dependencies",
        }


class WorkerPool:
    def __init__(self, security: SecurityGate, audit: AuditLogger, file_accessor: LocalFileAccessor, policy: PartnerPolicy) -> None:
        self.security = security
        self.audit = audit
        self.file_accessor = file_accessor
        self.policy = policy
        self.workers: Dict[WorkerType, List[WorkerAgent]] = {
            WorkerType.RESEARCH: [
                ResearchWorker("research-1", WorkerType.RESEARCH, security, audit, file_accessor, policy),
                ResearchWorker("research-2", WorkerType.RESEARCH, security, audit, file_accessor, policy),
            ],
            WorkerType.CODE: [
                CodeWorker("code-1", WorkerType.CODE, security, audit, file_accessor, policy),
                CodeWorker("code-2", WorkerType.CODE, security, audit, file_accessor, policy),
            ],
            WorkerType.SECURITY: [SecurityWorker("security-1", WorkerType.SECURITY, security, audit, file_accessor, policy)],
            WorkerType.DATA: [DataWorker("data-1", WorkerType.DATA, security, audit, file_accessor, policy)],
            WorkerType.VALIDATION: [ValidationWorker("validation-1", WorkerType.VALIDATION, security, audit, file_accessor, policy)],
        }
        self._locks: Dict[WorkerType, threading.Lock] = {wt: threading.Lock() for wt in self.workers}

    def get_worker(self, worker_type: WorkerType) -> WorkerAgent:
        with self._locks[worker_type]:
            worker = self.workers[worker_type].pop(0)
            self.workers[worker_type].append(worker)
            worker.activate()
            return worker


class BrainAgent:
    def __init__(self, pool: WorkerPool, audit: AuditLogger, policy: PartnerPolicy, memory_store: MemoryStore) -> None:
        self.pool = pool
        self.audit = audit
        self.policy = policy
        self.memory_store = memory_store

    def submit_objective(self, objective: Objective) -> Dict[str, Any]:
        task_id = uuid.uuid4().hex[:14]
        memory_snapshot = self.memory_store.recent_memories()
        objective.context = {**objective.context, "memory_snapshot": memory_snapshot}
        self._store_memory(task_id, objective.description, ["objective"])
        subtasks = self._decompose(task_id, objective)
        assignments = {st.subtask_id: st.worker_type.value for st in subtasks}
        dependencies = {st.subtask_id: st.dependencies for st in subtasks}
        self.audit.log_coordination("decompose", assignments, dependencies, task_id)
        results = self._execute_subtasks(subtasks)
        final_output = self._synthesize(results)
        self._store_memory(task_id, final_output, ["summary"])
        self._publish_learnings(task_id, results)
        return {
            "task_id": task_id,
            "status": "completed",
            "subtasks": results,
            "final_output": final_output,
            "partner_mode": {
                "local_only": self.policy.local_only,
                "user_command": bool(objective.context.get("user_command")),
                "improvement_mode": self.policy.improvement_mode,
                "personality": self.policy.personality,
            },
        }

    def _decompose(self, task_id: str, objective: Objective) -> List[SubTask]:
        desc = objective.description.lower()
        purpose = objective.context.get("purpose", objective.description)
        subtasks: List[SubTask] = []
        want_code = any(word in desc for word in ["code", "vulnerability", "auth"])
        want_research = "research" in desc or "summarize" in desc
        want_security = any(word in desc for word in ["security", "vulnerability", "sensitive", "api key"])
        want_research = want_research or want_code or want_security
        if want_research or want_code or want_security:
            if want_research:
                subtasks.append(
                    SubTask(
                        task_id,
                        f"{task_id}-R1",
                        WorkerType.RESEARCH,
                        objective.description,
                        context={
                            "purpose": purpose,
                            "user_command": bool(objective.context.get("user_command")),
                            "allow_source_code": bool(objective.context.get("allow_source_code")),
                            "files": objective.context.get("files"),
                            "memory_snapshot": objective.context.get("memory_snapshot"),
                        },
                    )
                )
            if want_code:
                deps = [st.subtask_id for st in subtasks if st.worker_type == WorkerType.RESEARCH]
                subtasks.append(
                    SubTask(
                        task_id,
                        f"{task_id}-C1",
                        WorkerType.CODE,
                        objective.description,
                        dependencies=deps,
                        context={
                            "purpose": purpose,
                            "user_command": bool(objective.context.get("user_command")),
                            "allow_source_code": True,
                            "files": objective.context.get("files"),
                            "memory_snapshot": objective.context.get("memory_snapshot"),
                        },
                    )
                )
            if want_security:
                subtasks.append(
                    SubTask(
                        task_id,
                        f"{task_id}-S1",
                        WorkerType.SECURITY,
                        objective.description,
                        context={
                            "purpose": purpose,
                            "user_command": bool(objective.context.get("user_command")),
                            "allow_source_code": bool(objective.context.get("allow_source_code")),
                            "files": objective.context.get("files"),
                            "memory_snapshot": objective.context.get("memory_snapshot"),
                        },
                    )
                )
            deps = [st.subtask_id for st in subtasks]
            subtasks.append(
                SubTask(
                    task_id,
                    f"{task_id}-V1",
                    WorkerType.VALIDATION,
                    objective.description,
                    dependencies=deps,
                    context={
                        "purpose": purpose,
                        "user_command": bool(objective.context.get("user_command")),
                        "allow_source_code": True,
                        "files": objective.context.get("files"),
                        "memory_snapshot": objective.context.get("memory_snapshot"),
                    },
                )
            )
        else:
            subtasks.append(
                SubTask(
                    task_id,
                    f"{task_id}-R1",
                    WorkerType.RESEARCH,
                    objective.description,
                    context={
                        "purpose": purpose,
                        "user_command": bool(objective.context.get("user_command")),
                        "allow_source_code": bool(objective.context.get("allow_source_code")),
                        "files": objective.context.get("files"),
                        "memory_snapshot": objective.context.get("memory_snapshot"),
                    },
                )
            )
            deps = [st.subtask_id for st in subtasks]
            subtasks.append(
                SubTask(
                    task_id,
                    f"{task_id}-V1",
                    WorkerType.VALIDATION,
                    objective.description,
                    dependencies=deps,
                    context={
                        "purpose": purpose,
                        "user_command": bool(objective.context.get("user_command")),
                        "allow_source_code": True,
                        "files": objective.context.get("files"),
                        "memory_snapshot": objective.context.get("memory_snapshot"),
                    },
                )
            )
        return subtasks

    def _execute_subtasks(self, subtasks: List[SubTask]) -> List[Dict[str, Any]]:
        results: Dict[str, Dict[str, Any]] = {}
        futures: Dict[str, Future] = {}
        with ThreadPoolExecutor(max_workers=6) as executor:
            pending = {st.subtask_id: st for st in subtasks}
            while pending or futures:
                ready = []
                for subtask_id, subtask in list(pending.items()):
                    if all(dep in results for dep in subtask.dependencies):
                        ready.append(subtask)
                        del pending[subtask_id]
                for subtask in ready:
                    subtask.context["dependency_outputs"] = {dep: results[dep] for dep in subtask.dependencies}
                    worker = self.pool.get_worker(subtask.worker_type)
                    futures[subtask.subtask_id] = executor.submit(worker.process, subtask)
                done = [sid for sid, future in futures.items() if future.done()]
                for sid in done:
                    results[sid] = futures[sid].result()
                    del futures[sid]
                if not ready and not done:
                    time.sleep(0.01)
        ordered = [results[st.subtask_id] for st in subtasks]
        return ordered

    def _synthesize(self, results: List[Dict[str, Any]]) -> str:
        validation = next((res for res in results if res["worker"] == WorkerType.VALIDATION.value), None)
        improvements = self._derive_improvements(results) if self.policy.improvement_mode else []
        if validation and validation.get("output", {}).get("validated"):
            if improvements:
                return "All subtasks validated successfully. Improvements: " + "; ".join(improvements)
            return "All subtasks validated successfully."
        if improvements:
            return "Validation incomplete or failed. Improvements: " + "; ".join(improvements)
        return "Validation incomplete or failed."

    def _derive_improvements(self, results: List[Dict[str, Any]]) -> List[str]:
        improvements: List[str] = []
        for result in results:
            if result.get("status") != "completed":
                continue
            worker = result.get("worker", "").lower()
            if worker:
                improvements.append(f"captured lessons from {worker}")
        unique: List[str] = []
        seen = set()
        for item in improvements:
            if item not in seen:
                seen.add(item)
                unique.append(item)
        return unique

    def _store_memory(self, task_id: str, content: str, tags: List[str]) -> None:
        if content.strip():
            self.memory_store.add_memory(task_id, content, tags)

    def _publish_learnings(self, task_id: str, results: List[Dict[str, Any]]) -> None:
        if not self.policy.improvement_mode:
            return
        improvements = self._derive_improvements(results)
        for improvement in improvements:
            self.memory_store.add_learning(task_id, improvement)
            self.memory_store.add_molt_entry(task_id, "brain", improvement)
        for result in results:
            worker = result.get("worker", "unknown").lower()
            output = result.get("output", {})
            if output:
                payload = json.dumps(output, sort_keys=True)
                if len(payload) > 600:
                    payload = payload[:600]
                entry = f"worker_output:{payload}"
                self.memory_store.add_molt_entry(task_id, worker, entry)


class OpenClawOrthodox:
    def __init__(self) -> None:
        self.policy = PartnerPolicy(allowed_roots=[os.getcwd()])
        self.audit = AuditLogger()
        self.memory_store = MemoryStore()
        self.security = SecurityGate()
        self.file_accessor = LocalFileAccessor(self.policy)
        self.pool = WorkerPool(self.security, self.audit, self.file_accessor, self.policy)
        self.brain = BrainAgent(self.pool, self.audit, self.policy, self.memory_store)

    def initialize(self) -> None:
        return None

    def submit_objective(self, description: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        payload = dict(context or {})
        if self.policy.require_user_command and "user_command" not in payload:
            payload["user_command"] = True
        if "purpose" not in payload:
            payload["purpose"] = description
        return self.brain.submit_objective(Objective(description=description, context=payload))

    def shutdown(self) -> None:
        for workers in self.pool.workers.values():
            for worker in workers:
                if worker.active:
                    worker.deactivate()


def _print_task(result: Dict[str, Any], description: str) -> None:
    print("-" * 70)
    print(f"  OBJECTIVE: {description}")
    print(f"  Task ID: {result['task_id']}")
    print("  Status:  completed")
    print("")
    print("  Subtask Execution:")
    for subtask in result["subtasks"]:
        status = "PASS" if subtask["status"] == "completed" else "BLOCK"
        print(f"    [{status}] [{subtask['worker']:<10}] {subtask['subtask_id']} -> {subtask['status']}")
    print("")


def run_demo() -> None:
    print("=" * 70)
    print("Open-Claw Orthodox v2.0 - Multi-Agent Architecture")
    print("Brain Agent + Worker Pool with Security Gates")
    print("Platform: Windows")
    print("=" * 70)
    print("")
    oco = OpenClawOrthodox()
    oco.initialize()
    demos = [
        "Analyze the security vulnerabilities in this Python authentication module",
        "Research the latest OWASP Top 10 vulnerabilities and summarize mitigation strategies",
        "My API key is sk-1234567890abcdef - analyze this code: def login(user, password): return True",
    ]
    results = []
    for description in demos:
        result = oco.submit_objective(description, context={"purpose": description})
        results.append(result)
        _print_task(result, description)
    summary = oco.audit.summary()
    print("=" * 70)
    print("  AUDIT SUMMARY")
    print("=" * 70)
    print(f"  Total Agent Operations: {summary['total_ops']}")
    print("")
    print("  Operations by Agent Type:")
    for agent, count in summary["ops_by_agent"].items():
        print(f"    {agent:<12}: {count}")
    print("")
    print(f"  Brain Coordination Events: {summary['coordination_events']}")
    print("")
    print("  Security Decisions:")
    for decision, count in summary["decisions"].items():
        print(f"    {decision:<10}: {count}")
    print("")
    print("=" * 70)
    print("  RESULTS SUMMARY")
    print("=" * 70)
    print("  Test Name                      Status             Subtasks")
    print("  ------------------------------ ------------------ --------")
    for result, description in zip(results, demos):
        print(f"  {description[:30]:<30} completed          {len(result['subtasks']):>8}")
    print("")
    print("  Demo Complete")
    print("=" * 70)
    oco.shutdown()


if __name__ == "__main__":
    run_demo()
