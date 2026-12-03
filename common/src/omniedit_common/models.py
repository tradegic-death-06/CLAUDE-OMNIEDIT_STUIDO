"""Typed, JSON-compatible shared domain models."""
from dataclasses import dataclass, field, asdict
from typing import Any

@dataclass(frozen=True)
class Shot:
    id: str
    start: float
    end: float
    frame_rate: float | None = None
    tags: list[str] = field(default_factory=list)
    features: dict[str, Any] = field(default_factory=dict)
    audio: dict[str, Any] | None = None
    @classmethod
    def from_dict(cls, value):
        if not isinstance(value, dict): raise ValueError("Shot must be an object")
        return cls(value.get("id", ""), value.get("start", value.get("start_seconds")), value.get("end", value.get("end_seconds")), value.get("frame_rate"), value.get("tags", []), value.get("features", {}), value.get("audio"))
    def to_dict(self): return asdict(self)

@dataclass(frozen=True)
class Transition:
    id: str
    from_shot: str
    to_shot: str
    at: float
    kind: str = "cut"
    features: dict[str, Any] = field(default_factory=dict)
    @classmethod
    def from_dict(cls, value):
        if not isinstance(value, dict): raise ValueError("Transition must be an object")
        return cls(value.get("id", f"{value.get('from_shot', '')}->{value.get('to_shot', '')}"), value.get("from_shot", value.get("from", "")), value.get("to_shot", value.get("to", "")), value.get("at", value.get("time_seconds")), value.get("kind", value.get("type", "cut")), value.get("features", {}))
    def to_dict(self): return asdict(self)

@dataclass(frozen=True)
class Timeline:
    shots: list[Shot]
    transitions: list[Transition] = field(default_factory=list)
    duration: float | None = None
    frame_rate: float | None = None
    title: str = "Untitled sequence"
    metadata: dict[str, Any] = field(default_factory=dict)
    @classmethod
    def from_dict(cls, value):
        if not isinstance(value, dict): raise ValueError("Timeline must be an object")
        shots, transitions = value.get("shots"), value.get("transitions", [])
        if not isinstance(shots, list) or not isinstance(transitions, list): raise ValueError("Timeline shots and transitions must be arrays")
        return cls([Shot.from_dict(x) for x in shots], [Transition.from_dict(x) for x in transitions], value.get("duration", value.get("duration_seconds")), value.get("frame_rate"), str(value.get("title") or "Untitled sequence"), value.get("metadata", {}))
    def to_dict(self): return {"title":self.title,"shots":[x.to_dict() for x in self.shots],"transitions":[x.to_dict() for x in self.transitions],"duration":self.duration,"frame_rate":self.frame_rate,"metadata":self.metadata}

@dataclass(frozen=True)
class Finding:
    severity: str
    code: str
    message: str
    evidence: dict[str, Any] = field(default_factory=dict)

@dataclass(frozen=True)
class Report:
    title: str
    findings: list[Finding] = field(default_factory=list)
    scores: dict[str, float | None] = field(default_factory=dict)
    limitations: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    def to_dict(self): return {"title":self.title,"findings":[asdict(x) for x in self.findings],"scores":self.scores,"limitations":self.limitations,"warnings":self.warnings,"metadata":self.metadata}
