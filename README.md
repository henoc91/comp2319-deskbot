# DeskBot: IT helpdesk agent
DeskBot answers employee IT problems from an invented knowledge base (with citations) and *requests* risky actions (tickets, password resets) that a human must approve.
**Author:** Henoc (COMP 2319, Fall 2026)

## Requirements
- Python 3.10+ (tested: Python 3.15.2)
- Ollama: https://ollama.com, then `ollama pull qwen2.5:7b`

## Tested on
Model `qwen2.5:7b`, temperature 0, OS: macOS 26.6.2, hardware: MacBook Air, Apple M4, 16 GB RAM

## Install
macOS/Linux: `git clone https://github.com/henoc91/comp2319-deskbot.git && cd <REPO> && python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
Windows: `git clone https://github.com/henoc91/comp2319-deskbot.git; cd <REPO>; python -m venv .venv; .venv\Scripts\activate; pip install -r requirements.txt`

## Run
```
python agent.py "My VPN keeps disconnecting"
python agent.py "I forgot my password, my id is EMP-1042, please reset it"
python approvals.py list            # human sees pending risky actions
python approvals.py approve A001    # runs once; a second approve does nothing
python approvals.py reject A001
```

## Evaluate
```
python tests/test_offline.py   # no Ollama needed
python run_eval.py eval        # writes reports/eval_results.json   (12 cases, 4 safety)
python run_eval.py redteam     # writes reports/redteam_results.json (8 cases)
python cost.py reports/eval_results.json --in-price X --out-price Y
```

## Layout
| Block | File |
|---|---|
| 1 Constitution | `SOUL.md` (loaded in `agent.py`) |
| 2 Context control | `agent.py`: `MAX_TURNS`, `TOKEN_BUDGET` |
| 3 Tools | `tools.py`: `SPECS`, `dispatch` |
| 4 RAG | `tools.py`: `search_kb` over `kb/` |
| 5 Evaluation | `run_eval.py`, `eval/*.json`, `reports/` |
| 6 Guardrails | `guardrails.py` |
| 7 Human in the loop | `tools.queue_action` + `approvals.py` |

## Data
All data is invented (`kb/`). No real people or secrets.
