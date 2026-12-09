# 12 — ToolSet.filter

**Claim:** filtering MCP tools is shipped and pure. Binding them into a
framework refuses any server that is not governed, before a connection opens.

```bash
make demo N=12
```

**Needs:** nothing at all. No gateway, no simulator, no MCP session — the
handles are constructed in-process with obviously-fake endpoints.

**Four acts.** `ToolSet.filter(allow=…)` / `deny=…` each return a new ToolSet;
the parent `name_map` is unchanged, and colliding `get_employee` names are
prefixed `hr__get_employee`. Then `await tools.langgraph()` raises
`UngovernedMcpServer`: the hand-built handles carry no governance verdict, so
binding is refused before a connection opens. A governed set (as
`donkey.tools.discover(governed=True)` returns) binds for real against the live
gateway; this offline demo stops before that.

Between those acts, chained allow/deny/predicate filters narrow through bare and
qualified globs, typo patterns raise `ConfigError`, and `descriptor_tokens()`
compares descriptor cost before and after filtering. The estimate is not billing.
`require_approval()` declares a gate that filters preserve and that the
LangGraph, LlamaIndex and Anthropic bindings enforce per tool; filtering even
every tool out does not remove a server governance check.

The fourth act is a **breaking change in SDK 0.4.0** to `deny=` (#2013, #2061): it ignores case, Unicode
compatibility forms and invisible characters, and reads a cross-script lookalike
as the letter it imitates. `deny=["delete_*"]` drops `Delete_report`, a
`dеlete_cache` with a Cyrillic `е`, and a name with a zero-width space. A name
with a private-use code point is dropped with a warning, because no pattern can
be trusted to match it. `allow=` stays exact, and deny wins.

**Point at:** this is not `@donkey.tool` (demo 01). That marker records a
Python callable. This filters descriptors from MCP server handles.

## How to run

**Offline.** No gateway, no simulator, no credentials. `--target` is ignored.

**1. Set up once** (from the repo root):

```bash
python3 -m venv .venv && source .venv/bin/activate
python -m pip install -e .
python -m pip install -e "../donkey-development-kit/python"
make doctor                    # what is installed; prints no secrets
```

**2. Run it:**

```bash
make demo N=12
python run.py 12                           # same thing without make
```

**3. What you should see:**

1. `ToolSet.filter(allow=…)` and `deny=…` returning new sets; the parent `name_map` unchanged; `hr__get_employee` prefixing.
2. `tools.langgraph()` raising `UngovernedMcpServer` (servers and reasons listed), before any connection.
3. `deny=["delete_*"] keeps ["'get_user'"]`, a WARN line for the private-use name, `allow=["delete_user"] keeps ["'delete_user'"]` and `allow=["DELETE_USER"] ConfigError`.

**4. If something goes wrong:**

- `Missing prerequisites` — the demo names the module and the `pip install` line; it exits 0 without running anything.
- `The demo raised` — re-run with `DEMO_TRACEBACK=1` for the full, still-masked traceback.
- Presenting? `DEMO_PAUSE=1` waits for Enter between acts. Leave `DEMO_REDACT` unset (masking on) when recording.

Build guide: `BG §2.7`. See [PRESENTING.md](../../../PRESENTING.md#12--toolsetfilter).
