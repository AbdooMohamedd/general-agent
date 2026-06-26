"""Pluggable code-execution sandbox backends.

All backends implement the :class:`~agent.sandbox.base.SandboxBackend` ABC.
``get_sandbox(settings)`` returns the backend named by ``SANDBOX_BACKEND``
(default ``local_docker``). Swapping backends never touches tool code.
"""
