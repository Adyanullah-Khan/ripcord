"""An MCP server with three tools, so Claude Code (or any MCP app) can hand Ripcord a job. Plain JSON-RPC, one message a line, nothing to install."""
import json, sys, threading
from . import __version__, engine, tricks

TOOL = {"name": "use_pc", "title": "Use this PC", "description": "Carries out one job on the user's Windows PC: opens apps and sites, clicks, types and scrolls, with its own on-screen cursor. "
        "Give the whole job in plain words, with everything it needs, for example: \"open Steam, go to my library and open Terraria's page\". It returns a sentence saying what happened. "
        "It cannot send, buy, delete, install, sign in or approve anything: it stops there and the user does the last press. Use it only for what the user asked for.",
        "inputSchema": {"type": "object", "properties": {"job": {"type": "string", "description": "What to do, in plain words"}, "practice": {"type": "boolean", "description": "True to only show and report what it would do first, pressing nothing"}}, "required": ["job"]},
        "annotations": {"readOnlyHint": False, "destructiveHint": True, "openWorldHint": True}}
SWARM = {"name": "swarm", "title": "Several cursors at once", "description": "For a job with parts that do not depend on each other, such as comparing something on several sites. Up to four cursors work at the same time, each in a browser window of its own, and one combined answer comes back. Takes up to two minutes. The same limits as use_pc.",
         "inputSchema": {"type": "object", "properties": {"job": {"type": "string", "description": "The whole request, in plain words"}}, "required": ["job"]}, "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": True}}
TEST = {"name": "test_app", "title": "Test an app like a person", "description": "Uses an app you are building the way a person would, with a real cursor in a real window, and reports PASS or FAIL for each check, the steps taken and what the window showed. Start the app first. "
        "After a FAIL, fix the code, reload and test again. On a page served from localhost it may press any button, Submit and Delete included, so use test data. It reads names and text, not looks: it cannot judge colours or layout.",
        "inputSchema": {"type": "object", "properties": {"where": {"type": "string", "description": "A URL such as http://localhost:3000, or the title of an open window"}, "checks": {"type": "array", "maxItems": 12, "items": {"type": "string"}, "description": "Each a plain statement that should be true, for example: adding a task called Milk shows Milk in the list"}}, "required": ["where", "checks"]},
        "annotations": {"readOnlyHint": False, "destructiveHint": True, "openWorldHint": True}}
PROMPT = {"name": "test-my-app", "description": "Claude runs your app, clicks through it with Ripcord, fixes what breaks and tries again", "arguments": [{"name": "what", "description": "What to test (optional)", "required": False}]}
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


def job(i, name, a):
    try:
        if engine.busy.locked(): got = "One moment. I’m still on the last one."
        elif not engine.start(): got = "Ripcord's helper did not start."
        elif name == "swarm": engine.PRACTICE = False; got = tricks.swarm(str(a["job"])[:2000])
        else: engine.PRACTICE = False; got = tricks.test(str(a["where"]), [str(c)[:400] for c in a["checks"]])
        reply(i, result={"content": [{"type": "text", "text": got or "Done."}]})
    except Exception as e:
        reply(i, result={"content": [{"type": "text", "text": f"Ripcord failed: {e}"}], "isError": True})


def run():
    threading.Thread(target=engine.start, daemon=True).start()
    for line in sys.stdin:
        try: m = json.loads(line)
        except ValueError: continue
        i, what, p = m.get("id"), m.get("method"), m.get("params") or {}
        if i is None: continue
        if what == "initialize": reply(i, result={"protocolVersion": p.get("protocolVersion", "2025-06-18"), "capabilities": {"tools": {}, "prompts": {}}, "serverInfo": {"name": "ripcord", "version": __version__}})
        elif what == "ping": reply(i, result={})
        elif what == "tools/list": reply(i, result={"tools": [TOOL, SWARM, TEST]})
        elif what == "tools/call" and p.get("name") == "use_pc" and (p.get("arguments") or {}).get("job"): threading.Thread(target=call, args=(i, str(p["arguments"]["job"])[:2000], p["arguments"].get("practice") is True), daemon=True).start()
        elif what == "tools/call" and ((p.get("name") == "swarm" and (p.get("arguments") or {}).get("job")) or (p.get("name") == "test_app" and (p.get("arguments") or {}).get("where") and isinstance(p["arguments"].get("checks"), list))):
            threading.Thread(target=job, args=(i, p["name"], p["arguments"]), daemon=True).start()
        elif what == "prompts/list": reply(i, result={"prompts": [PROMPT]})
        elif what == "prompts/get" and p.get("name") == PROMPT["name"]:
            extra = str((p.get("arguments") or {}).get("what") or "the main things a person would do with it")
            reply(i, result={"messages": [{"role": "user", "content": {"type": "text", "text": f"Test the app in this project with Ripcord. Start it if it is not running, then call test_app with its address and up to 8 plain checks covering: {extra}. Fix what fails in the code, reload and test again, up to 3 rounds. Then tell me what was broken, what you changed and what still fails."}}]})
        else: reply(i, error={"code": -32601, "message": f"Unknown request: {what}"})
    return 0
