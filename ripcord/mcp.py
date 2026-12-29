"""An MCP server with one tool, so Claude Code (or any MCP app) can hand Ripcord a job. Plain JSON-RPC, one message a line, nothing to install."""
import json, sys, threading
from . import __version__, engine

TOOL = {"name": "use_pc", "title": "Use this PC", "description": "Carries out one job on the user's Windows PC: opens apps and sites, clicks, types and scrolls, with its own on-screen cursor. "
        "Give the whole job in plain words, with everything it needs, for example: \"open Steam, go to my library and open Terraria's page\". It returns a sentence saying what happened. "
        "It cannot send, buy, delete, install, sign in or approve anything: it stops there and the user does the last press. Use it only for what the user asked for.",
        "inputSchema": {"type": "object", "properties": {"job": {"type": "string", "description": "What to do, in plain words"}, "practice": {"type": "boolean", "description": "True to only show and report what it would do first, pressing nothing"}}, "required": ["job"]},
        "annotations": {"readOnlyHint": False, "destructiveHint": True, "openWorldHint": True}}
out, writing = sys.stdout, threading.Lock()


def reply(i, **m):
    with writing: out.write(json.dumps({"jsonrpc": "2.0", "id": i, **m}) + "\n"); out.flush()


def call(i, job, practice):
    try:
        if engine.busy.locked(): said = "One moment. I’m still on the last one."
        else: engine.PRACTICE = practice; said = engine.say(job, quick=False) if engine.start() else "Ripcord's helper did not start."
        reply(i, result={"content": [{"type": "text", "text": "That is not something to do on the PC." if said is None else said or "Done."}]})
    except Exception as e:
        reply(i, result={"content": [{"type": "text", "text": f"Ripcord failed: {e}"}], "isError": True})


def run():
    threading.Thread(target=engine.start, daemon=True).start()
    for line in sys.stdin:
        try: m = json.loads(line)
        except ValueError: continue
        i, what, p = m.get("id"), m.get("method"), m.get("params") or {}
        if i is None: continue
        if what == "initialize": reply(i, result={"protocolVersion": p.get("protocolVersion", "2025-06-18"), "capabilities": {"tools": {}}, "serverInfo": {"name": "ripcord", "version": __version__}})
        elif what == "ping": reply(i, result={})
        elif what == "tools/list": reply(i, result={"tools": [TOOL]})
        elif what == "tools/call" and p.get("name") == "use_pc" and (p.get("arguments") or {}).get("job"): threading.Thread(target=call, args=(i, str(p["arguments"]["job"])[:2000], p["arguments"].get("practice") is True), daemon=True).start()
        else: reply(i, error={"code": -32601, "message": f"Unknown request: {what}"})
    return 0
