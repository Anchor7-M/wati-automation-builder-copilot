from __future__ import annotations

from .models import Flow


class FlowStore:
    def __init__(self) -> None:
        self._flows: dict[str, Flow] = {}

    def save(self, flow: Flow) -> Flow:
        self._flows[flow.id] = flow
        return flow

    def get(self, flow_id: str) -> Flow | None:
        return self._flows.get(flow_id)


store = FlowStore()
