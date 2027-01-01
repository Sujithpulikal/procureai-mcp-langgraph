# ProcureAI

A procurement assistant built with React, FastAPI, LangGraph and five Model Context Protocol (MCP) servers. Ask for equipment, review real tool calls, compare sample quotes, read policy sources and approve a simulated purchase.

![Illustration of the procurement journey: request, research, comparison, manager review, and a saved order and draft](docs/procurement-journey.png)

## ProcureAI in simple terms

ProcureAI helps a team decide what to buy. For example, ask it to buy 10 laptops within a budget. It checks how many laptops are already in stock, compares supplier prices and checks the relevant policies. If a suitable quote is available, a manager can review it. Approval records a **simulated** order and saves an email draft; it does not buy anything or send an email.

The app works in demo mode without an AI model or API key. You can optionally connect a supported model to help interpret requests and summarize results.

## Architecture

The browser talks to one FastAPI application, which serves the dashboard and coordinates the procurement workflow. The backend discovers and calls five separate MCP servers over HTTP. The default local setup uses SQLite and local policy search; Docker Compose switches to PostgreSQL with pgvector and Weaviate.

```mermaid
flowchart LR
    User[Buyer or manager] --> UI[React dashboard]
    UI <-->|REST and SSE| API[FastAPI: authentication and API]
    API --> Graph[LangGraph: plan, read, review, commit]
    Graph -.->|Optional planning and summary| LLM[Bedrock or OpenAI]
    Graph --> Client[MCP client and tool registry]
    Client --> Inventory[Inventory server]
    Client --> Supplier[Supplier server]
    Client --> Policy[Document server]
    Client --> Purchase[Purchase server]
    Client --> Email[Email server]
    Graph <--> Checkpoints[(Workflow checkpoints)]
    Inventory <--> DB[(Inventory, catalog and orders)]
    Supplier <--> DB
    Purchase <--> DB
    Email <--> DB
    Policy --> Docs[Markdown policy documents]
    Policy -.->|Compose only| Weaviate[(Weaviate hybrid search)]
```

In the local setup, checkpoints and application data use SQLite and the document server searches the Markdown policies locally. In Compose, PostgreSQL stores application data and checkpoints, pgvector supports related-order recall, and Weaviate provides hybrid policy search. The email server saves a draft locally; it does not send email. See [architecture notes](docs/architecture.md) for the tool inventory and design trade-offs.

## Procurement workflows

```mermaid
flowchart TD
    Request[User submits a request] --> Plan[Parse request or create a model-assisted plan]
    Plan --> Read[Read stock, supplier quotes and policy evidence]
    Read --> Evaluate[Apply quantity, budget and eligibility rules]
    Evaluate --> Decision{Eligible purchase request?}
    Decision -->|No, or comparison only| Result[Return results and evidence]
    Decision -->|Yes| Pause[Save state and pause for manager review]
    Pause --> Review{Manager decision}
    Review -->|Reject| Rejected[Record rejection]
    Review -->|Approve| Recheck[Recheck quote and record simulated order]
    Recheck --> Draft[Save supplier email draft]
```

1. A buyer or manager signs in and asks about stock, suppliers, policies, a comparison, or a purchase. Follow-up requests can reuse the previous plan's category, quantity and budget.
2. For comparisons and purchases, the backend reads inventory, supplier quotes and policy sources concurrently. It calculates the quantity still needed and selects an eligible supplier within the total budget. The dashboard shows the evidence and tool calls.
3. An eligible purchase with a budget pauses for a manager. A manager can approve or reject it; comparison requests and purchases without an eligible quote do not create an approval.
4. On approval, the purchase server rechecks the quote and records a simulated order, then the email server saves a draft. If the draft fails after the order is recorded, the manager can retry from Approvals. No payment or email is sent.

## Why these technologies?

These are the main building blocks and what each one does:

| Technology | What it does here |
| --- | --- |
| React and Vite | Build the dashboard people use to ask questions and review results. |
| FastAPI and server-sent events (SSE) | Connect the dashboard to the backend and send progress updates to the browser. |
| LangGraph | Runs the steps of a request and pauses for a manager's decision when approval is needed. |
| MCP and FastMCP | Let the backend discover and use separate tools for inventory, suppliers, policies, orders and email drafts. |
| Demo planner or optional Bedrock/OpenAI model | The default understands common requests without an API key. A connected model can help interpret requests and summarize evidence; Python checks the purchase rules. |
| SQLite | Saves data and workflow progress in the default local setup. |
| PostgreSQL and pgvector | Store shared data and help find related orders in the optional Docker setup. |
| Local search or Weaviate | Finds relevant policy documents. Local search works without downloading an AI model; Docker uses Weaviate for hybrid search. |
| Docker Compose | Starts the application and its supporting services together in an optional container-based setup. |
| Langfuse (optional) | Helps developers inspect what happened during a request when connected to an existing instance. |

### Tools the assistant can use

These six MCP tools are grouped into five servers. The model can suggest read operations; the workflow controls the two write operations after manager approval.

| Tool | Server | What it does |
| --- | --- | --- |
| `check_stock` | Inventory | Checks what the team already has. |
| `compare_prices` | Supplier | Compares supplier offers for the remaining items and budget. |
| `list_suppliers` | Supplier | Lists suppliers in the sample catalog. |
| `search_policy` | Document | Finds relevant policy documents. |
| `create_order` | Purchase | Rechecks an approved quote and records a simulated order. |
| `save_email_draft` | Email | Saves a draft for an approved order; it does not send it. |

## 1. Run on your laptop

**Use Python 3.12 with pip and venv.** The ZIP contains the built React dashboard. For the local demo you only need Python and an internet connection for the first dependency installation. No Docker, Node.js, cloud account or API key is required.

### Ubuntu or Linux

Open a terminal in the directory containing the ZIP.

```bash
unzip ProcureAI.zip
cd ProcureAI
python3 --version
python3 start.py
```

If your default Python is a different version, run `python3.12 start.py`. On Ubuntu, if Python 3.12 is installed but the venv module is missing, install the matching `python3.12-venv` package. The launcher also permits Python 3.13. The tested version is 3.12.

### Windows

Extract the ZIP first. Open the extracted **ProcureAI** folder and double-click **start.bat**, or open PowerShell in that folder and run the following command.

```powershell
py -3.12 start.py
```

### Open the app

1. Wait for **Application startup complete** in the terminal. Keep it open.
2. Visit [http://127.0.0.1:8000](http://127.0.0.1:8000).
3. Select **Manager** and click **Open workspace**. Both demo roles use the prefilled password `procure-demo`.
4. Click **Source laptops**. Expand **Policy sources** and **tool calls** to inspect the evidence.
5. Choose **Approve order & draft**. Open **Orders** to see the saved record. No email is sent and no payment is made.
6. Press **Ctrl+C** in the terminal to stop all six processes. Use the same start command next time. The launcher creates a project-local `.venv` and skips installation when the lockfile is unchanged.

The **Buyer** role can submit a request. Only the **Manager** role can approve or reject it. To show the handoff, submit a request as Buyer, sign out with the arrow at the bottom of the sidebar and sign back in as Manager. Open **Approvals**. Use the refresh icon to pick up changes from another tab.

## 2. Two-minute interview demo

| What to ask or click | What to show |
| --- | --- |
| MCP servers → Rediscover | Five independent HTTP servers and six tools discovered through MCP |
| Show all available inventory | Two laptops in stock |
| Compare 10 laptops under ₹7 lakh | Three parallel reads for stock, prices and policy |
| Make it 12 instead | The previous plan supplies the category and budget |
| What is the warranty policy? | Three years for laptops and monitors, with the source filename |
| Buy 10 laptops under ₹7 lakh | Eight new units, a manager checkpoint and a preview of the supplier draft |
| Approve order & draft | A simulated order ID and a local draft, with no external side effects |
| Buy 10 laptops under ₹1 lakh | No eligible quote and no approval action |
| Buy 12 monitors under ₹2 lakh | Choose Reject and confirm no new order appears |

**Why does Northstar win?** The team needs 10 units and has 2. Pixel Works quotes ₹58,900 each but offers only two years of warranty. Northstar qualifies at ₹62,000 each. Eight units cost ₹4,96,000, leaving ₹2,04,000 from the ₹7,00,000 budget. The budget is for the whole order. Prices include tax and shipping.

Supported categories are laptops, monitors, keyboards, headsets, mice and webcams. Use one category per request, whole-number quantities, and a budget like `₹700000`, `7 lakh` or `120k`. Use **Compare** to view quotes. Use **Buy** with a quantity and budget to request review. The local rules understand a limited set of English patterns. They do not evaluate arbitrary product specifications. Always inspect the quantity, price and product before approving.

## 3. Enable your Bedrock model

The default `LLM_PROVIDER=demo` uses a rule-based planner and formatter. It runs the actual MCP calls, LangGraph, database and approval flow without model usage. To try a model, stop the server and copy the example once in the project root.

```bash
cp .env.example .env
```

On Windows use `Copy-Item .env.example .env`. If the file already exists, edit it directly. Set the following values in the root `.env` and restart with the same command.

```dotenv
LLM_PROVIDER=bedrock
AWS_BEARER_TOKEN_BEDROCK=your_token_here
BEDROCK_BASE_URL=https://bedrock-mantle.us-east-1.api.aws/openai/v1
BEDROCK_MODEL=google.gemma-4-31b
```

These are the supplied endpoint and model defaults. Use a model available to your AWS account and region that supports OpenAI-compatible chat completions and tool calling. Set `REASONING_EFFORT=low` or `STREAM_USAGE=true` only if supported. The client uses a 60-second timeout and one retry. To use OpenAI directly, set `LLM_PROVIDER=openai`, `OPENAI_API_KEY` and `OPENAI_MODEL` to your own values. Restart after every configuration change. Model calls can incur charges and send request data and tool evidence to your configured provider.

All model setup is in [backend/config/llm.py](backend/config/llm.py). Other modules reuse one instance per API process.

```python
from backend.config.llm import llm_service

agent_llm = llm_service.get_agent_llm()
general_llm = llm_service.get_general_llm()
```

Both return `None` in demo mode. In live mode, the planner binds the discovered read tools. The workflow validates the plan and calls the related tools. A second model call summarizes the evidence. The app streams tool progress and the final result using SSE. It does not stream the model token by token. Approval and order validation run in Python.

## 4. Project layout

| Path | Responsibility |
| --- | --- |
| `start.py`, `run.py` | Local environment setup, port checks, process startup and shutdown |
| `backend/main.py`, `backend/api/` | FastAPI, SSE, JWT roles, approval and retry endpoints |
| `backend/config/` | Settings, shared LLM service and MCP connections |
| `backend/services/agent/` | Planning, parallel reads, evidence, interrupt and resume |
| `backend/services/mcp_client/` | Tool discovery, invocation and timings |
| `backend/services/memory/` | LangGraph checkpoints and related-order recall |
| `mcp_servers/` | One shared server entry point and five tool domains |
| `database/`, `data/` | Schema, sample products, internal stock and Markdown policies |
| `frontend/src/`, `frontend/dist/` | Editable React source and the prebuilt app |
| `tests/` | Unit tests and a running-stack smoke test |
| `docs/architecture.md` | Flow diagram, tool inventory and design trade-offs |

The API serves the UI on the same port. See [API docs](http://127.0.0.1:8000/docs) and [discovery status](http://127.0.0.1:8000/api/health) while running.

## 5. Optional Docker Compose stack

For a separate environment with PostgreSQL, pgvector, and Weaviate, install Docker with Compose v2 and stop the local Python stack. Run these commands in the project root.

```bash
docker compose config --quiet
docker compose up --build
```

Open the same [workspace](http://127.0.0.1:8000). Allow the database and Weaviate to initialize before sending the first request. Use `docker compose ps` and `docker compose logs backend document weaviate` to inspect startup. Stop with `docker compose down`. Named volumes retain data. This stack has separate data from SQLite.

The eight containers are the backend with built UI, five MCP servers, PostgreSQL and Weaviate. Only the backend port is published to loopback. The Compose file uses demo defaults. Change `POSTGRES_PASSWORD` to a URL-safe value before initializing a new database, and use separate random `MCP_TOKEN` and `JWT_SECRET` values for a private installation. Keep this demo off public networks. The Weaviate service uses anonymous access inside the Compose network.

## 6. Development and tests

Run these from the project root after the first launch. Use the second command in a separate terminal while the demo app is running. It adds sample requests, one approved order and a rejected request to the active demo database.

```bash
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python tests/smoke.py
```

On Windows substitute `.venv\Scripts\python.exe` for `.venv/bin/python`. For manual installation use `python3.12 -m venv .venv`, then `.venv/bin/python -m pip install -r requirements.lock` and `.venv/bin/python run.py`. The lockfile pins tested versions. The shorter `requirements.txt` lists the direct dependency ranges.

To edit the frontend, install Node.js 22 or 24 with npm. Keep the API running on its default port. From `frontend/` run `npm ci` and `npm run dev`. Open the address shown by Vite. Run `npm run build` to update the dashboard served by FastAPI. If you change the API port, adjust the dev proxy in `frontend/vite.config.js`.

To enable optional Langfuse tracing, set `LANGFUSE_ENABLED=true`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` and `LANGFUSE_BASE_URL` for an existing instance. Traces may contain prompts, quotes and tool outputs. Use sample data. In Compose, the URL must be reachable from the backend container. No Langfuse instance is bundled.

## 7. Troubleshooting

| Symptom | Action |
| --- | --- |
| Port already in use | Copy the example to `.env`. Set `APP_PORT=8100` and `MCP_FIRST_PORT=8101`. Restart and open port 8100. Local MCP uses five consecutive ports. |
| Missing venv or pip | Install the matching Python venv support. If setup was interrupted, rename the incomplete `.venv` folder and run the launcher again. |
| Package installation fails | Confirm Python 3.12, a working internet connection and access to PyPI. Keep the window open until installation finishes. |
| MCP discovery fails | Check all five processes in the terminal. Exclude localhost and 127.0.0.1 from any HTTP proxy. Restart the stack. |
| Model returns 401, 403, 400 or unsupported tool errors | Check the key, region, endpoint and model permissions. Clear optional reasoning settings. Switch to demo to isolate provider issues. |
| Need a clean local database | Stop the app and rename `runtime/` to a backup name. Restart to seed fresh data. Restore the original folder to recover previous records. |
| Changed a seed CSV but old prices remain | Seed rows are inserted only when missing. Start with a fresh local database to reload changed rows. |
| Need separate passwords | Set `BUYER_PASSWORD` and `MANAGER_PASSWORD` in the root `.env`. Replace the prefilled demo password at sign-in. |

## 8. Test coverage and boundaries

The local stack was tested on Linux with Python 3.12, a Chromium browser, real HTTP MCP calls and SQLite. The OpenAI-compatible provider path was exercised against a local mock. Live AWS, OpenAI, Langfuse, Docker Compose, PostgreSQL, Weaviate and Windows were not verified here.

The products, stock, supplier names, policies, prices and orders are fictional. The demo does not reserve stock, place external orders, take payments or send email. It has one shared identity per role, no tenant isolation and one API worker. Use sample data only. Keep `.env`, `runtime/` and `.venv/` out of Git. Replace the demo login and service credentials before adapting this to a real environment.
