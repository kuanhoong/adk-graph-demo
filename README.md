# 🏭 Manufacturing Procurement — Multi-Agent System

> A control-room web app where a team of specialist AI agents handles supply-chain
> and procurement requests — sourcing, compliance, quoting, purchase-order
> optimization, and part evaluation — built on the **Google Agent Development Kit (ADK)**.

A plain-language request goes in; a **router** delegates it to the right specialist
agent or multi-agent **workflow**; you watch every agent fire in real time; and the
result downloads as a formatted, decision-ready **PDF brief**.

![Control room on launch](docs/manual/overview.png)

---

## ✨ Highlights

- **Manual router** that classifies each request and dispatches to the best worker.
- **Three orchestration patterns** from ADK — Sequential, Loop, and Parallel — plus single-purpose specialists.
- **Live agent feed** styled as an industrial SCADA/HMI panel, with each agent **colour-coded by its family** so the workflow is legible at a glance.
- **One-click PDF export** — every run produces a branded brief (title, metadata, headings, tables) ready to circulate.
- **Grounded answers** — agents use Google Search for real suppliers, standards, prices, and lead times.

---

## 🧭 Architecture

```mermaid
flowchart TD
    U([User request]) --> R{{Router agent<br/>classifies intent}}

    R -->|specialist| S1[sourcing_agent]
    R -->|specialist| S2[compliance_agent]
    R -->|fallback| G[general_procurement_agent]
    R -->|sequential| SEQ
    R -->|loop| LOOP
    R -->|parallel| PAR

    subgraph SEQ [find_and_quote_agent · Sequential]
        direction LR
        A1[supplier_finder] --> A2[quote_agent]
    end

    subgraph LOOP [po_optimizer_agent · Loop ≤3x]
        direction LR
        B1[po_planner] --> B2[cost_critic] --> B3[po_refiner]
        B3 -. refine .-> B2
    end

    subgraph PAR [part_evaluator_agent · Parallel]
        direction TB
        C1[price_agent] --> CS[synthesis_agent]
        C2[compliance_check] --> CS
        C3[logistics_agent] --> CS
    end

    S1 & S2 & G & SEQ & LOOP & PAR --> OUT([Final brief → PDF])

    classDef spec fill:#0e7490,stroke:#0e7490,color:#fff;
    classDef seq  fill:#15803d,stroke:#15803d,color:#fff;
    classDef loop fill:#b45309,stroke:#b45309,color:#fff;
    classDef par  fill:#7c3aed,stroke:#7c3aed,color:#fff;
    class S1,S2,G spec;
    class A1,A2 seq;
    class B1,B2,B3 loop;
    class C1,C2,C3,CS par;
```

| Route | Pattern | What it does |
|-------|---------|--------------|
| `sourcing_agent` · `compliance_agent` | **Specialist** | A single agent answers a focused question. |
| `find_and_quote_agent` | **Sequential** | Find a supplier → quote its lead time & shipping route (state passes `supplier`). |
| `po_optimizer_agent` | **Loop** | Propose a PO → critique vs budget/deadline → refine until it passes (`exit_loop`). |
| `part_evaluator_agent` | **Parallel** | Assess price + compliance + logistics concurrently → synthesize a brief. |
| `general_procurement_agent` | Fallback | Any other supply-chain question. |

Routing is **manual** by design (the router returns a worker name and Python
dispatches), mirroring the original ADK teaching pattern this project is based on.

---

## 📁 Project structure

```
.
├── app.py                       # Streamlit control-room UI (web demo)
├── main.py                      # CLI entry point (run demo queries headless)
├── requirements.txt
├── .env.example                 # copy to .env and add your key
├── .streamlit/config.toml       # dark base theme
├── TRAINING_MANUAL.pdf          # operator training manual (with screenshots)
├── docs/manual/                 # manual sources (screenshots, build script, sample brief)
└── manufacturing_agent/
    ├── agent.py                 # router_agent + root_agent (ADK discovery)
    ├── config.py                # env/model config + auth validation
    ├── prompts.py               # router instruction
    ├── runner.py                # run helper + manual dispatch loop
    ├── streaming.py             # live event stream for the UI
    ├── report.py                # markdown → formatted PDF brief
    ├── ui_theme.py              # SCADA/HMI theme + agent colour map
    ├── tools.py                 # exit_loop + completion phrase
    └── sub_agents/
        ├── sourcing.py · compliance.py · general.py   # specialists
        ├── find_and_quote.py    # SequentialAgent
        ├── po_optimizer.py      # LoopAgent
        └── part_evaluator.py    # ParallelAgent + synthesis
```

---

## 🚀 Quickstart

```bash
# 1. Install
pip install -r requirements.txt

# 2. Configure auth (get a free key at https://aistudio.google.com/apikey)
cp .env.example .env
#   ...then edit .env and set GOOGLE_API_KEY=...

# 3a. Launch the web app
streamlit run app.py            # opens http://localhost:8501

# 3b. ...or run headless demos in the terminal
python main.py                  # runs one query per pattern
python main.py "Who can supply IP67 cable glands?"
```

> **Vertex AI** is also supported — set `GOOGLE_GENAI_USE_VERTEXAI=True` and
> `GOOGLE_CLOUD_PROJECT` instead of `GOOGLE_API_KEY` (see `.env.example`).
> Override the model anytime with the `ADK_MODEL` environment variable.

---

## 👀 Agents in action

Submit a request and the feed streams each agent as a colour-coded card — here the
**Loop** workflow proposes a purchase order, critiques it against the budget, and
calls `exit_loop` once approved, then offers the PDF download:

![Loop workflow in action](docs/manual/action.png)

**Reading the feed**

- **Router · Relay** — the chosen worker and its pattern (colour = family).
- **Agent cards** — each shows the agent, its role, and its output; the bar marks the family.
- **Tool call** — amber lines mark tools firing (e.g. `exit_loop`).
- **Final Output** — the green panel holds the answer you act on.

---

## 📄 PDF brief export

After any run, **Download brief as PDF** produces a formatted document — not a raw
dump. Each brief contains a title banner, a metadata header (date, model, workflow,
original request), the full answer with headings/bullets/tables, and a footer
disclaimer. See a real example: [`docs/manual/sample_brief.pdf`](docs/manual/sample_brief.pdf).

Downloading does **not** re-run the agents — the result is cached for the session.

---

## 🎓 Try each pattern

| Pattern | Example request |
|---------|-----------------|
| Specialist | `Who are good suppliers for IP67-rated industrial cable glands?` |
| Specialist | `What compliance standards do lithium-ion battery packs need to sell in the EU?` |
| Sequential | `Find a supplier for M3x10 stainless screws, then quote lead time & route to Penang.` |
| Loop | `Build a PO for 10,000 M3x10 screws under a $350 budget, arriving within 20 days.` |
| Parallel | `Evaluate an aluminum 6061 die-cast enclosure: price, compliance, and logistics risk.` |

---

## 🛠️ Troubleshooting

| Symptom | Fix |
|---------|-----|
| `No GOOGLE_API_KEY` on launch | Copy `.env.example` → `.env` and add your key (or configure Vertex AI). |
| `AttributeError: aiohttp … ClientConnectorDNSError` | `pip install -U "aiohttp>=3.10"` |
| `Model not found` | Ensure your project has access to the model, or set `ADK_MODEL` to one you can use. |
| Feed shows an *unknown-route* error | The router returned a name with no matching worker — rephrase the request. |

---

## 📘 Training manual

A full operator training manual with annotated screenshots and a sample report is
included: **[`TRAINING_MANUAL.pdf`](TRAINING_MANUAL.pdf)**. Regenerate it with:

```bash
python docs/manual/build_manual.py
```

---

## 🔐 Notes

- Secrets live only in `.env`, which is git-ignored — never commit API keys or tokens.
- Agents make live web-search calls; verify supplier names, prices, and certifications before purchasing.
