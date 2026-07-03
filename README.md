# 🏭 Manufacturing Procurement — ADK 2 Graph Multi-Agent System

> A control-room web app where a team of specialist AI agents handles supply-chain
> and procurement requests — sourcing, compliance, quoting, purchase-order
> optimization, and part evaluation — built as **one graph `Workflow`** on
> **Google Agent Development Kit (ADK) 2**.

A plain-language request goes in; the **graph** routes it down the right branch —
a specialist agent, a sequential chain, a refinement loop, or a parallel fan-out;
you watch every node fire in real time; and the result downloads as a formatted,
decision-ready **PDF brief**.

![Control room on launch](docs/manual/overview.png)

---

## ✨ Highlights

- **One ADK 2 graph** (`google.adk.workflow.Workflow`) — nodes connected by edges replace v1's manual Python dispatch loop and its `SequentialAgent` / `LoopAgent` / `ParallelAgent` wrappers.
- **LLM nodes + code nodes, mixed** — Gemini agents do the reasoning; plain Python function nodes do the routing (`Event(route=...)`), loop control, and fan-in (`JoinNode`).
- **Three branch shapes** — a sequential chain, a routed cycle (loop) with a deterministic exit condition, and a parallel fan-out/fan-in.
- **Live node feed** styled as an industrial SCADA/HMI panel, with each node **colour-coded by its family** so the branch shape is legible at a glance.
- **One-click PDF export** — every run produces a branded brief (title, metadata, headings, tables) ready to circulate.
- **Grounded answers** — agents use Google Search for real suppliers, standards, prices, and lead times.

---

## 🧭 Architecture

The whole system is **one ADK 2 graph**: `Workflow(name="procurement_workflow", edges=[...])`
in [`manufacturing_agent/agent.py`](manufacturing_agent/agent.py). Rounded nodes are
LLM agents; rectangles are deterministic Python function nodes.

```mermaid
flowchart TD
    U([User request]) --> CAP[capture_request<br/>fn node]
    CAP --> R([router_agent<br/>LLM])
    R --> D[route_dispatch<br/>fn node · Event route]

    D -->|sourcing_agent| S1([sourcing_agent])
    D -->|compliance_agent| S2([compliance_agent])
    D -->|DEFAULT_ROUTE| G([general_procurement_agent])

    %% Sequential branch
    D -->|find_and_quote_agent| A1([supplier_finder]) --> A2([quote_agent])

    %% Loop branch (routed cycle)
    D -->|po_optimizer_agent| B1([po_planner]) --> B2([cost_critic]) --> CHK[check_po_approval<br/>fn node]
    CHK -->|refine| B3([po_refiner]) --> B2
    CHK -->|approved| FIN[finalize_po<br/>fn node]

    %% Parallel branch (fan-out + join)
    D -->|part_evaluator_agent| C1([price_agent]) & C2([compliance_check]) & C3([logistics_agent])
    C1 & C2 & C3 --> J[part_research_join<br/>JoinNode]
    J --> CS([synthesis_agent])

    S1 & S2 & G & A2 & FIN & CS --> OUT([Final brief → PDF])

    classDef fn   fill:#334155,stroke:#94a3b8,color:#fff;
    classDef spec fill:#0e7490,stroke:#0e7490,color:#fff;
    classDef seq  fill:#15803d,stroke:#15803d,color:#fff;
    classDef loop fill:#b45309,stroke:#b45309,color:#fff;
    classDef par  fill:#7c3aed,stroke:#7c3aed,color:#fff;
    class CAP,D,CHK,FIN,J fn;
    class S1,S2,G spec;
    class A1,A2 seq;
    class B1,B2,B3 loop;
    class C1,C2,C3,CS par;
```

| Route | Branch shape | What it does |
|-------|--------------|--------------|
| `sourcing_agent` · `compliance_agent` | **Specialist** (terminal node) | A single agent answers a focused question. |
| `find_and_quote_agent` | **Sequential** (chained edges) | Find a supplier → quote its lead time & shipping route (state passes `supplier`). |
| `po_optimizer_agent` | **Loop** (routed cycle) | Propose a PO → critique vs budget/deadline → `check_po_approval` routes `refine` back around the cycle or `approved` out of it (≤3 rounds). |
| `part_evaluator_agent` | **Parallel** (fan-out + `JoinNode`) | Assess price + compliance + logistics concurrently → join → synthesize a brief. |
| `general_procurement_agent` | `DEFAULT_ROUTE` fallback | Any other supply-chain question — also catches unrecognised router replies. |

### How v1's patterns map to ADK 2 graph concepts

| v1 (ADK 1.x) | v2 (ADK 2 graph) |
|--------------|------------------|
| Manual Python dispatch loop in `runner.py` (router LLM + registry lookup + second `Runner`) | `route_dispatch` function node emits `Event(route=...)`; a routing-map edge dispatches — one `Runner` for everything |
| `SequentialAgent(sub_agents=[finder, quote])` | A chain edge: `(supplier_finder_agent, quote_agent)` |
| `LoopAgent(max_iterations=3)` + `exit_loop` tool | A cycle of edges with a `check_po_approval` node routing `refine` / `approved` |
| `ParallelAgent` + synthesis in a `SequentialAgent` | Fan-out tuple in the routing map + `JoinNode` fan-in |
| Workers read the query from their own session | Data flows along edges as each node's input; the original request is kept in `state["original_request"]` |

---

## 📁 Project structure

```
.
├── app.py                       # Streamlit control-room UI (web demo)
├── main.py                      # CLI entry point (run demo queries headless)
├── requirements.txt             # google-adk>=2.3.0
├── .env.example                 # copy to .env and add your key
├── .streamlit/config.toml       # dark base theme
├── TRAINING_MANUAL.pdf          # operator training manual (with screenshots)
├── docs/manual/                 # manual sources (screenshots, build script, sample brief)
└── manufacturing_agent/
    ├── agent.py                 # THE GRAPH: Workflow(edges=[...]) = root_agent
    ├── nodes.py                 # function nodes (routing, loop control) + JoinNode
    ├── config.py                # env/model config + auth validation
    ├── prompts.py               # router instruction + completion phrase
    ├── runner.py                # one Runner over the graph
    ├── streaming.py             # live graph-event stream for the UI
    ├── report.py                # markdown → formatted PDF brief
    ├── ui_theme.py              # SCADA/HMI theme + node colour map
    └── sub_agents/              # plain LLM Agents — no wrapper agents
        ├── sourcing.py · compliance.py · general.py   # specialists
        ├── find_and_quote.py    # sequential branch agents
        ├── po_optimizer.py      # loop branch agents
        └── part_evaluator.py    # parallel branch agents + synthesis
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

Submit a request and the feed streams each graph node as a colour-coded card — here
the **Loop** branch proposes a purchase order, critiques it against the budget, and
`check_po_approval` routes to `approved` once it passes, then offers the PDF download:

![Loop workflow in action](docs/manual/action.png)

**Reading the feed**

- **Graph · Dispatch** — the branch the graph routed to (colour = family).
- **Node cards** — each shows the node, its role, and its output; the bar marks the family.
- **Route lines** — amber lines mark graph routing decisions (e.g. `route → refine`).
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
| Request lands on `general_procurement_agent` unexpectedly | The router returned an unrecognised name; the graph's `DEFAULT_ROUTE` edge caught it. Rephrase the request. |
| `ImportError: cannot import name 'Workflow'` | You have ADK 1.x installed — `pip install -U "google-adk>=2.3.0"`. |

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
