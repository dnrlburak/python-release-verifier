"""OPA CLI contract, using a process double. No installed OPA required."""
import asyncio
import json
from unittest.mock import AsyncMock, Mock, patch
import pytest
from policy_gate import POLICY, PolicyGate, PolicyUnavailable

def invoke(proc):
    data = {"claim": "tomllib"}
    with patch("asyncio.create_subprocess_exec", new_callable=AsyncMock, return_value=proc) as start:
        run = asyncio.wait_for
        with patch("asyncio.wait_for", wraps=run) as wait:
            try:
                return asyncio.run(PolicyGate("opa-test").permits(data))
            finally:
                start.assert_awaited_once_with("opa-test", "eval", "--stdin-input", "--format",
                    "raw", "--data", str(POLICY), "data.verifier.allow",
                    stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
                assert POLICY.name == "verifier.rego" and POLICY.parent.name == "policy"
                assert wait.call_args.kwargs["timeout"] == 3
                assert json.loads(proc.communicate.await_args_list[0].args[0]) == data

@pytest.mark.parametrize("output,code,expected", [
    (b" true\n",0,True),(b"false\n",0,False),(b"true",1,None),
    (b"",0,None),(b"TRUE",0,None),(b"null",0,None)])
def test_boolean_contract(output,code,expected):
    proc = Mock(returncode=code, communicate=AsyncMock(return_value=(output,b"")))
    if expected is None:
        with pytest.raises(PolicyUnavailable, match=r"^OPA did not return a Boolean decision\.$"):
            invoke(proc)
    else:
        assert invoke(proc) is expected

@pytest.mark.parametrize("error", [TimeoutError, asyncio.CancelledError])
def test_cleanup(error):
    proc = Mock(communicate=AsyncMock(side_effect=[error(), (b"",b"")]))
    with pytest.raises(error):
        invoke(proc)
    proc.kill.assert_called_once_with()
    assert proc.communicate.await_count == 2

def test_start_failure():
    with patch("asyncio.create_subprocess_exec", side_effect=OSError("missing")):
        with pytest.raises(PolicyUnavailable, match=r"^Could not start the configured OPA CLI\.$") as exc:
            asyncio.run(PolicyGate("opa-test").permits({}))
        assert isinstance(exc.value.__cause__, OSError)

def test_exit_race_preserves_timeout():
    proc = Mock(communicate=AsyncMock(side_effect=[TimeoutError(), (b"",b"")]))
    proc.kill.side_effect = ProcessLookupError()
    with pytest.raises(TimeoutError):
        invoke(proc)
    assert proc.communicate.await_count == 2
