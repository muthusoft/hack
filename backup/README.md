# AI-lazza — AI Software Development Factory

**Team: AI-lazza** | Hackathon bare-minimum version. Fully generic. Uses LiteLLM.

## Quick Start (Simple UI - No npm/Node required)

### Option 1: Best experience — Run everything from the UI

```bash
# 1. Start the server (this is what lets the UI actually run Python)
python server.py
```

Then open in your browser:
```
http://localhost:8001/AI-Lazza.html
```

- Fill problem + project name + tagline + key
- Click **Launch Visual Pipeline**
- The panels will light up **in real time** as the real Python process runs

### Option 2: Static only (no server)
Just double-click `AI-Lazza.html`.

- Visual simulation only
- Use the **Real Generation** box to copy the exact command for terminal

### Python core (manual)
```bash
pip install litellm
python ailazza.py --name "ExpenseAI" --tagline "Smart Approvals" "your problem..."
```

### 3. Code Quality Review Agent
```bash
python review_agent.py generated/your-run/app
```

### 4. Run the generated app
```bash
cd generated/.../app/backend
pip install fastapi uvicorn sqlalchemy
uvicorn main:app --reload
```

Open `http://localhost:8000` (the backend serves the self-contained HTML UI).

## Notes
- **No npm, Node, or Express needed** (not supported on this machine). Just open `asdf_ui.html` in a browser.
- All Node/React files have been cleaned up.
- Update LiteLLM config at the top of `ailazza.py` and `review_agent.py`.
- Prompts live in the `prompts/` folder — edit them freely.
- All outputs are designed for high scoring on requirements, specs, working software, tests, traceability, and code review agent.

Good luck!
