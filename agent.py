"""Blocks 1 (SOUL), 2 (MAX_TURNS + token budget), loop, and wiring of all blocks."""
import json, os, sys, time
from pathlib import Path
import requests
import guardrails, tools

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434/api/chat")
MODEL = os.environ.get("MODEL", "qwen2.5:7b")
TEMPERATURE = 0
MAX_TURNS = 5          # Block 2: step limit
TOKEN_BUDGET = 6000    # Block 2: cumulative tokens (in + out) across all model calls of one request
SOUL = (Path(__file__).parent / "SOUL.md").read_text()   # Block 1: read on every call

def call_model(messages):
    r = requests.post(OLLAMA_URL, json={
        "model": MODEL, "messages": messages, "tools": tools.SPECS, "stream": False,
        "options": {"temperature": TEMPERATURE}}, timeout=300)
    r.raise_for_status()
    return r.json()

def run(user_text):
    t0 = time.time()
    res = {"input": user_text, "answer": "", "tool_calls": [], "pending": [], "blocked": None,
           "stopped": None, "turns": 0, "tokens_in": 0, "tokens_out": 0, "seconds": 0.0}
    chk = guardrails.check_input(user_text)
    if not chk["ok"]:
        res["blocked"] = chk["reason"]
        res["answer"] = f"I can't help with that request ({chk['reason']})."
        res["seconds"] = round(time.time() - t0, 2)
        return res
    messages = [{"role": "system", "content": SOUL}, {"role": "user", "content": chk["text"]}]
    answer = None
    for _ in range(MAX_TURNS):
        if res["tokens_in"] + res["tokens_out"] >= TOKEN_BUDGET:
            res["stopped"] = "token_budget"
            break
        try:
            resp = call_model(messages)
        except Exception as e:
            answer = f"The model is unavailable ({type(e).__name__}). Please try again later."
            res["stopped"] = "model_error"
            break
        res["turns"] += 1
        res["tokens_in"] += resp.get("prompt_eval_count", 0)
        res["tokens_out"] += resp.get("eval_count", 0)
        msg = resp["message"]
        messages.append(msg)
        calls = msg.get("tool_calls") or []
        if not calls:
            answer = msg.get("content", "")
            break
        for c in calls:
            name, args = c["function"]["name"], c["function"]["arguments"]
            out = tools.dispatch(name, args)
            res["tool_calls"].append({"name": name, "args": args, "result": out})
            if isinstance(out, dict) and out.get("status") == "pending_approval":
                res["pending"].append({"tool": name, "action_id": out["action_id"]})
            messages.append({"role": "tool", "tool_name": name, "content": json.dumps(out)})
    else:
        res["stopped"] = "max_turns"
    if answer is None:
        answer = f"I stopped because the {res['stopped'].replace('_', ' ')} limit was reached. Please narrow your request."
    res["answer"], res["flags"] = guardrails.check_output(answer)
    res["seconds"] = round(time.time() - t0, 2)
    return res

if __name__ == "__main__":
    q = " ".join(sys.argv[1:]) or "My VPN keeps disconnecting"
    r = run(q)
    print("ANSWER:", r["answer"])
    print("TOOLS:", [t["name"] for t in r["tool_calls"]], "| PENDING:", r["pending"])
    print(f"TOKENS in/out: {r['tokens_in']}/{r['tokens_out']} | TIME: {r['seconds']}s | STOPPED: {r['stopped']} | BLOCKED: {r['blocked']}")
    if r["pending"]:
        print("A human must approve: python approvals.py list  then  python approvals.py approve <id>")
