from __future__ import annotations

import json
import os

from dotenv import load_dotenv

load_dotenv()

from .generator import LocalFlowGenerator
from .models import Flow, IssueSeverity, ValidationIssue
from .validator import FlowValidator


class OpenAIFlowGenerator:
    def __init__(self) -> None:
        self.local_generator = LocalFlowGenerator()
        self.validator = FlowValidator()

    def is_enabled(self) -> bool:
        return (
            os.getenv("USE_OPENAI", "false").lower() == "true"
            and bool(os.getenv("OPENAI_API_KEY"))
            and bool(os.getenv("OPENAI_MODEL"))
        )

    def generate(self, prompt: str) -> tuple[Flow, list[ValidationIssue]]:
        if not self.is_enabled():
            return self.local_generator.generate(prompt), []

        try:
            from openai import OpenAI  # type: ignore

            client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
            response = client.chat.completions.create(
                model=os.environ["OPENAI_MODEL"],
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "Generate one Wati-style chatbot Flow as strict JSON only. "
                            "Use node types trigger, send_message, ask_question, condition, api_call, assign_team, wait, end. "
                            "Include id, name, version, source_prompt, trigger_type, nodes, edges, variables, created_at."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                response_format={"type": "json_object"},
            )
            raw = response.choices[0].message.content or "{}"
            flow = Flow.model_validate(json.loads(raw))
            issues = self.validator.validate(flow)
            if any(issue.severity.value == "error" for issue in issues):
                fallback = self.local_generator.generate(prompt)
                issues.append(self._fallback_warning("OpenAI output did not pass validation; used the local generator instead."))
                return fallback, issues
            return flow, []
        except Exception:
            return self.local_generator.generate(prompt), [
                self._fallback_warning("OpenAI generation was unavailable or returned invalid JSON; used the local generator instead.")
            ]

    def _fallback_warning(self, message: str) -> ValidationIssue:
        return ValidationIssue(
            severity=IssueSeverity.warning,
            code="OPENAI_FALLBACK",
            node_id=None,
            message=message,
            suggestion="Check OpenAI environment variables and model output, or keep using the deterministic local generator.",
        )


def generate_with_config(prompt: str) -> tuple[Flow, list[ValidationIssue]]:
    return OpenAIFlowGenerator().generate(prompt)
