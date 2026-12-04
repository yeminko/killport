from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class PortInfo:
    port: int
    processes: List[ProcessInfo] = field(default_factory=list)


@dataclass
class ProcessInfo:
    pid: Optional[int]
    name: str
    protocol: str
