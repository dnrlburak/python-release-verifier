"""Invoke the trusted OPA CLI with a fixed policy and a bounded request."""
import asyncio
import json
from contextlib import suppress
from pathlib import Path

POLICY = Path(__file__).resolve().parent / "policy" / "verifier.rego"


class PolicyUnavailable(RuntimeError):
    """The configured policy service could not produce a decision."""


class PolicyGate:
    def __init__(self, executable: str):
        self.executable = executable

    async def permits(self, data: dict) -> bool:
        try:
            process = await asyncio.create_subprocess_exec(
                self.executable, "eval", "--stdin-input", "--format", "raw",
                "--data", str(POLICY), "data.verifier.allow",
                stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
        except OSError as exc:
            raise PolicyUnavailable("Could not start the configured OPA CLI.") from exc
        try:
            output, _ = await asyncio.wait_for(process.communicate(json.dumps(data).encode()), timeout=3)
        except (TimeoutError, asyncio.CancelledError):
            with suppress(ProcessLookupError):
                process.kill()
            await process.communicate()
            raise
        if process.returncode or output.strip() not in {b"true", b"false"}:
            raise PolicyUnavailable("OPA did not return a Boolean decision.")
        return output.strip() == b"true"
