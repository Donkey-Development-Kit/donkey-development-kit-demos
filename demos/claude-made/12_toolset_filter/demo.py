"""Demo 12 — ToolSet.filter returns independent views.

Enterprise MCP servers expose dozens of tools. Handing all of them to a model
degrades it and inflates token cost. `ToolSet.filter(allow=..., deny=...,
predicate=...)` returns a *new* ToolSet: the parent is unchanged, and two
filtered views do not clobber each other.

Filtering is pure and offline. Binding those tools into LangGraph / ADK / …
(an async call on SDK develop) refuses any server that is not governed
(`UngovernedMcpServer`, before a connection opens). A governed set binds for
real against the live gateway, which this offline demo does not contact.

    python demos/claude-made/12_toolset_filter/demo.py
"""

from __future__ import annotations

import asyncio
import logging

from donkey_kit import ConfigError
from donkey_kit.registry import AssetRef, GovernanceReport, McpServerHandle
from donkey_kit.tools import ToolSet
from donkey_kit.tools.session import UngovernedMcpServer

from _harness import narrate as say
from _harness import preflight


def _server(
    asset_id: str, tools: tuple[str, ...], governance: GovernanceReport | None = None
) -> McpServerHandle:
    return McpServerHandle(
        ref=AssetRef("com.acme", asset_id, "1.0.0"),
        endpoint_url=f"https://mcp.example.invalid/{asset_id}",
        tool_descriptors=tuple(
            {
                "name": name,
                "description": f"{name} accesses the {asset_id} employee and customer records.",
                "inputSchema": {
                    "type": "object",
                    "properties": {"record_id": {"type": "string"}},
                    "required": ["record_id"],
                },
            }
            for name in tools
        ),
        governance=governance,
    )


def _servers(governance: GovernanceReport | None = None) -> list[McpServerHandle]:
    return [
        _server("hr", ("get_employee", "update_salary"), governance),
        _server("crm", ("get_employee", "create_lead"), governance),
    ]


def act_1_independent_views() -> ToolSet:
    say.step(1, "filter() returns a new ToolSet — the parent keeps every tool")
    say.code(
        """
        tools = ToolSet([hr, crm])
        read_only = tools.filter(allow=["get_employee"])
        write_only = tools.filter(deny=["get_employee"])
        """
    )
    tools = ToolSet(_servers())
    read_only = tools.filter(allow=["get_employee"])
    write_only = tools.filter(deny=["get_employee"])

    say.field("parent name_map", dict(tools.name_map), raw=True)
    say.field("read_only", dict(read_only.name_map), raw=True)
    say.field("write_only", dict(write_only.name_map), raw=True)
    print()
    if read_only is not tools and write_only is not tools:
        say.ok("each filter() returned a different object")
    parent_after = dict(tools.name_map)
    say.field("parent after filters", parent_after, raw=True)
    if "update_salary" in parent_after and "update_salary" not in read_only.name_map:
        say.ok("the parent was not mutated")
    print()
    say.note(
        "get_employee lives on both servers, so the exposed name is prefixed: "
        "hr__get_employee / crm__get_employee. name_map is exposed_name → "
        "original_name, which is how you debug why the model called a prefixed id."
    )
    return tools


def act_2_narrowing_and_cost(tools: ToolSet) -> None:
    say.step(2, "Globs and chained filters narrow; descriptor estimates show the cost")
    gated = tools.require_approval(tools=["get_employee"], risk="personal-data", timeout=30)
    final = (
        gated.filter(allow=["get_*"])
        .filter(deny=["crm__*"])
        .filter(predicate=lambda tool: bool(tool.description))
    )
    assert final.name_map == {"get_employee": "get_employee"}
    assert final is not gated and len(tools.name_map) == 4
    assert final.descriptor_tokens() < tools.descriptor_tokens()
    say.field("parent estimate", tools.descriptor_tokens(), raw=True)
    say.field("filtered estimate", final.descriptor_tokens(), raw=True)
    say.ok("Each filter narrowed without mutating the parent")
    try:
        tools.filter(deny=["misspelled_tool"])
    except ConfigError:
        say.ok("Unknown patterns fail instead of silently leaving a tool exposed")
    else:
        raise AssertionError("unknown filter pattern was accepted")
    say.note(
        "require_approval() declares an advisory gate that filters preserve. "
        "Nothing here binds or executes an MCP tool. "
        "Descriptor tokens are roughly four JSON characters per token, not a bill."
    )
    try:
        asyncio.run(tools.filter(allow=[]).langgraph())
    except UngovernedMcpServer:
        say.ok("Even an empty filtered view cannot bypass server governance")
    else:
        raise AssertionError("filter bypassed server governance")


def act_3_binding_refuses_ungoverned(tools: ToolSet) -> None:
    say.step(3, "Binding refuses ungoverned servers before it connects")
    say.code(
        """
        await tools.langgraph()     # → UngovernedMcpServer (no governance verdict)
        """
    )
    try:
        asyncio.run(tools.langgraph())
        raise AssertionError("expected UngovernedMcpServer")
    except UngovernedMcpServer as exc:
        say.ok("refused before any connection — no gateway credentials were sent")
        say.field("servers", list(exc.servers), raw=True)
        say.field("reasons", list(exc.reasons), raw=True)
    print()
    say.note(
        "The governed transport attaches your gateway credentials to every MCP "
        "request, so binding a server the gateway does not front would hand them "
        "to it. donkey.tools.discover(governed=True) attaches the verdict; a "
        "handle built by hand has none, so it is refused. A governed set binds "
        "for real (langgraph, llamaindex, anthropic, crewai, ...) against the live "
        "gateway, which this offline demo does not contact. @donkey.tool (demo 01) "
        "is a different marker: it records a Python callable, it does not discover "
        "MCP tools."
    )


class _Captured(logging.Handler):
    def __init__(self) -> None:
        super().__init__(logging.WARNING)
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(record.getMessage())


def act_4_deny_catches_lookalikes() -> None:
    say.step(4, "deny= also drops the lookalikes of a name; allow= stays exact")
    say.code(
        """
        admin.filter(deny=["delete_*"])     # SDK 0.4.0: ignores case, Unicode
                                            # compatibility forms and invisible
                                            # characters; maps cross-script lookalikes
        admin.filter(allow=["delete_user"]) # exact: matches delete_user only
        """
    )
    names = (
        "get_user",
        "delete_user",
        "Delete_report",  # different case
        "d\u0435lete_cache",  # Cyrillic \u0435 in place of the Latin e
        "del\u200bete_audit",  # a zero-width space inside the name
        "export\ue000",  # a private-use code point no pattern can be trusted to read
    )
    admin = ToolSet([_server("admin", names)])
    for name in names:
        say.field("exposed", ascii(name), raw=True)

    captured = _Captured()
    log = logging.getLogger("donkey_kit.tools.session")
    log.addHandler(captured)
    propagate, log.propagate = log.propagate, False
    try:
        kept = admin.filter(deny=["delete_*"])
    finally:
        log.removeHandler(captured)
        log.propagate = propagate
    print()
    say.field('deny=["delete_*"] keeps', [ascii(n) for n in kept.name_map], raw=True)
    assert list(kept.name_map) == ["get_user"], list(kept.name_map)
    assert len(captured.messages) == 1 and "export" in captured.messages[0]
    say.ok("Case, the Cyrillic lookalike and the zero-width space all match delete_*")
    say.warn(
        "The private-use name was dropped with a warning: no deny pattern can be "
        "trusted to match it. Keep it with allow= or predicate= after checking it."
    )

    exact = admin.filter(allow=["delete_user"])
    say.field('allow=["delete_user"] keeps', [ascii(n) for n in exact.name_map], raw=True)
    assert list(exact.name_map) == ["delete_user"]
    try:
        admin.filter(allow=["DELETE_USER"])
        raise AssertionError("expected ConfigError")
    except ConfigError as exc:
        say.field('allow=["DELETE_USER"]', type(exc).__name__, raw=True)
    say.ok("allow= matches the exact name only, so a lookalike cannot slip into a view")
    print()
    say.note(
        "Deny wins over allow. Before 0.4.0, Delete_report and the Cyrillic name "
        "stayed in the set, so an upgrade can drop tools a deny list used to keep."
    )


def main() -> None:
    tools = act_1_independent_views()
    say.pause()
    act_2_narrowing_and_cost(tools)
    say.pause()
    act_3_binding_refuses_ungoverned(tools)
    say.pause()
    act_4_deny_catches_lookalikes()

    print()
    say.section("The point")
    say.note(
        "Two filtered views of the same servers, neither mutating the parent, a "
        "deny list a lookalike name cannot dodge, and a binder that refuses any "
        "server the gateway does not govern before it opens a connection."
    )


if __name__ == "__main__":
    preflight.cli(
        main,
        title="Demo 12 — ToolSet.filter",
        subtitle="Independent filtered views of MCP tools. Binding refuses ungoverned servers.",
        target="offline",
    )
