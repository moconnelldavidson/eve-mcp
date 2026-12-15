"""Offline tests for what a client sees when a tool fails. No network, no
sign-in.

Run from the project folder with the project's Python:

    .venv/bin/python tests/test_tool_errors.py          (Linux/macOS)
    .venv\\Scripts\\python tests\\test_tool_errors.py     (Windows)

The SDK only passes on the message of a ToolError. Any other exception reaches
the model as "Error executing tool <name>" and nothing else. These go through
the server's real tool list, the way a client's call would.
"""

import asyncio
import sys
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import server  # noqa: E402
from eve_common import Problem  # noqa: E402


def call(name, arguments):
    """What a client gets back: (is_error, text), as the server would send it."""
    async def go():
        try:
            result = await server.mcp.call_tool(name, arguments)
        except Exception as e:  # the SDK raises ToolError for a failed tool
            return True, str(e)
        return False, str(result)
    return asyncio.run(go())


def raising(exc):
    def fn(*_):
        raise exc
    return fn


def with_item_info_raising(exc):
    original, server.find_id = server.find_id, raising(exc)
    try:
        return call("item_info", {"item_name": "Tengu"})
    finally:
        server.find_id = original


def test_a_problem_reaches_the_model_word_for_word():
    is_error, text = with_item_info_raising(Problem("No type called 'X'."))
    assert is_error
    assert "No type called 'X'." in text


def test_a_real_failure_message_is_not_hidden_any_more():
    # The first message a user would hit with a typo in a name or hub.
    is_error, text = call("market_price", {"item_name": "Tritanium", "hub": "Nowhere"})
    assert is_error
    assert "Hub must be one of" in text


def test_a_failed_request_gives_status_and_path_and_nothing_else():
    request = httpx.Request("GET", "https://esi.evetech.net/latest/universe/types/1/"
                                   "?token=SECRET&datasource=tranquility",
                            headers={"Authorization": "Bearer SECRET"})
    response = httpx.Response(404, request=request, text="body with SECRET in it")
    error = httpx.HTTPStatusError("boom SECRET", request=request, response=response)
    is_error, text = with_item_info_raising(error)
    assert is_error
    assert "404" in text and "/universe/types/1/" in text
    assert "SECRET" not in text


def test_a_network_failure_is_a_plain_sentence():
    is_error, text = with_item_info_raising(httpx.ConnectError("dns blew up SECRET"))
    assert is_error
    assert "Try again" in text
    assert "SECRET" not in text


def test_a_genuine_bug_stays_hidden():
    # Anything we didn't plan for must not leak its text to the model.
    is_error, text = with_item_info_raising(KeyError("internal_detail"))
    assert is_error
    assert "internal_detail" not in text
    assert "item_info" in text


def test_problem_is_still_caught_as_either_builtin():
    assert issubclass(Problem, ValueError) and issubclass(Problem, RuntimeError)


def test_every_tool_is_still_read_only_and_listed():
    tools = asyncio.run(server.mcp.list_tools())
    assert len(tools) == 11
    assert all(t.annotations and t.annotations.read_only_hint for t in tools)


if __name__ == "__main__":
    tests = [f for name, f in sorted(globals().items()) if name.startswith("test_")]
    for test in tests:
        test()
        print("ok  ", test.__name__)
    print(f"{len(tests)} tests passed.")
