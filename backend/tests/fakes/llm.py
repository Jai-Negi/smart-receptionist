"""Scripted stand-in for the LLM.

Tests queue the replies they want. Every prompt is recorded so tests can
check what was sent.
"""

from typing import List, Optional, Union


class FakeLLMError(RuntimeError):
    """Raised when a test queues an error, or when no reply is queued."""


class FakeLLM:
    def __init__(self, replies: Optional[List[Union[str, Exception]]] = None) -> None:
        self._replies: List[Union[str, Exception]] = list(replies or [])
        self.prompts: List[str] = []

    def queue(self, reply: Union[str, Exception]) -> None:
        self._replies.append(reply)

    def complete(self, prompt: str) -> str:
        self.prompts.append(prompt)
        if not self._replies:
            raise FakeLLMError("FakeLLM has no queued reply")
        reply = self._replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply
