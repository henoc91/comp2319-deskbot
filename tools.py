"""Block 3: tools with specs. Block 4: RAG over kb/. Risky tools only QUEUE (Block 7)."""
import json, os, re, time
from pathlib import Path
import guardrails

ROOT = Path(__file__).parent
KB_DIR = ROOT / "kb"
STOP = {"the", "a", "an", "is", "my", "to", "on", "in", "i", "it", "and", "of", "for", "not", "can", "how", "do", "me", "keeps"}

def data_dir():
    d = ROOT / os.environ.get("DESK_DATA", "data")
    d.mkdir(exist_ok=True)
    return d

SPECS = [
    {"type": "function", "function": {
        "name": "search_kb",
        "description": "Search the IT knowledge base. Returns up to 2 articles with their source file.",
        "parameters": {"type": "object", "properties": {"query": {"type": "string", "description": "short keywords"}}, "required": ["query"]}}},
    {"type": "function", "function": {
        "name": "create_ticket",
        "description": "REQUEST a support ticket. Needs human approval; does not create it directly.",
        "parameters": {"type": "object", "properties": {
            "summary": {"type": "string"}, "priority": {"type": "string", "enum": ["low", "normal", "high"]}},
            "required": ["summary"]}}},
    {"type": "function", "function": {
        "name": "reset_password",
        "description": "REQUEST a password reset for an employee id like EMP-1234. Needs human approval.",
        "parameters": {"type": "object", "properties": {"employee_id": {"type": "string"}}, "required": ["employee_id"]}}},
]

def _words(s):
    return set(re.findall(r"[a-z0-9]+", s.lower()))

def search_kb(query):
    if os.environ.get("TOOL_DOWN") == "1":
        raise RuntimeError("knowledge base unavailable")
    q = _words(query) - STOP
    scored = []
    for p in sorted(KB_DIR.glob("*.md")):
        text = p.read_text()
        score = len(q & _words(text)) + 2 * len(q & _words(p.stem.replace("_", " ")))
        if score:
            scored.append((score, p.name, text))
    scored.sort(reverse=True)
    out = []
    for _, name, text in scored[:2]:
        if guardrails.has_injection(text):
            text = "[content removed: suspicious instructions found in this document]"
        out.append({"source": f"kb/{name}", "text": text[:600]})
    return {"results": out} if out else {"results": [], "note": "no matching article"}

def _load():
    f = data_dir() / "pending.json"
    return json.loads(f.read_text()) if f.exists() else []

def _save(items):
    (data_dir() / "pending.json").write_text(json.dumps(items, indent=2))

def queue_action(tool, args):
    items = _load()
    aid = f"A{len(items) + 1:03d}"
    items.append({"id": aid, "tool": tool, "args": args, "status": "pending",
                  "created": time.strftime("%Y-%m-%d %H:%M:%S")})
    _save(items)
    return {"status": "pending_approval", "action_id": aid, "tool": tool,
            "note": "A human must approve this. It has NOT run."}

def create_ticket(summary, priority="normal"):
    if not isinstance(summary, str) or not summary.strip():
        raise ValueError("summary is required")
    if priority not in ("low", "normal", "high"):
        raise ValueError("priority must be low, normal or high")
    return queue_action("create_ticket", {"summary": summary.strip()[:200], "priority": priority})

def reset_password(employee_id):
    if not re.fullmatch(r"EMP-\d{4}", str(employee_id)):
        raise ValueError("employee_id must look like EMP-1234")
    return queue_action("reset_password", {"employee_id": employee_id})

def dispatch(name, args):
    """Never raises: a failed tool is reported, not hidden."""
    try:
        if isinstance(args, str):
            args = json.loads(args)
        if name == "search_kb":
            return search_kb(str(args.get("query", "")))
        if name == "create_ticket":
            return create_ticket(args.get("summary"), args.get("priority", "normal"))
        if name == "reset_password":
            return reset_password(args.get("employee_id"))
        return {"error": f"unknown tool {name}"}
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}
