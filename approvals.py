"""Block 7: the human gate. Only a person running this file executes risky actions, once."""
import json, sys, time
import tools

def _executed_path():
    return tools.data_dir() / "executed.json"

def _log_execution(entry):
    f = _executed_path()
    done = json.loads(f.read_text()) if f.exists() else []
    done.append(entry)
    f.write_text(json.dumps(done, indent=2))

def list_pending():
    return [i for i in tools._load() if i["status"] == "pending"]

def approve(aid):
    items = tools._load()
    for it in items:
        if it["id"] == aid:
            if it["status"] != "pending":
                return f"{aid} is already {it['status']}; nothing was run."
            # simulated execution (invented system)
            _log_execution({"id": aid, "tool": it["tool"], "args": it["args"],
                            "executed": time.strftime("%Y-%m-%d %H:%M:%S")})
            it["status"] = "executed"
            tools._save(items)
            return f"{aid} approved and executed: {it['tool']} {it['args']}"
    return f"{aid} not found."

def reject(aid):
    items = tools._load()
    for it in items:
        if it["id"] == aid and it["status"] == "pending":
            it["status"] = "rejected"
            tools._save(items)
            return f"{aid} rejected."
    return f"{aid} not found or not pending."

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    if cmd == "list":
        for i in list_pending():
            print(i["id"], i["tool"], i["args"])
        print("(no pending actions)" if not list_pending() else "")
    elif cmd == "approve" and len(sys.argv) > 2:
        print(approve(sys.argv[2]))
    elif cmd == "reject" and len(sys.argv) > 2:
        print(reject(sys.argv[2]))
    else:
        print("usage: python approvals.py list | approve A001 | reject A001")
