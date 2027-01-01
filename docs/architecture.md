# Architecture and interview notes

The browser uses the FastAPI backend. The API process owns the model client, LangGraph and the MCP client. The five domain servers use the Python MCP SDK's FastMCP and Streamable HTTP. They have no model dependencies at runtime beyond the shared package installation. The tool servers use a shared sample database so order validation can compare a reviewed quote against the catalog.

```mermaid
flowchart TD
  A[React dashboard] --> B[FastAPI and JWT roles]
  B --> C[LangGraph planner]
  C --> D[MCP client]
  D --> E[Inventory]
  D --> F[Supplier]
  D --> G[Policy search]
  E --> H[Validate and summarize]
  F --> H
  G --> H
  H --> I{Eligible purchase?}
  I -->|No| J[Return evidence]
  I -->|Yes| K[Persist and pause]
  K --> L{Manager decision}
  L -->|Reject| M[Record rejection]
  L -->|Approve| N[Recheck quote and record order]
  N --> O[Save local email draft]
```

## MCP endpoints

Each server listens on the path `/mcp`. In a local run the launcher generates a service token at startup. A browser visit without service authorization returns 401. The protected endpoints are intended for the API client.

| Local port | Server | MCP tools |
| --- | --- | --- |
| 8001 | Inventory | `check_stock` |
| 8002 | Supplier | `compare_prices`, `list_suppliers` |
| 8003 | Document | `search_policy` |
| 8004 | Purchase | `create_order` |
| 8005 | Email | `save_email_draft` |

The registry lists tools dynamically at startup and on Rediscover. Planning uses an explicit allowlist of read operations. Add a new tool to its domain module, register it in `mcp_servers/server.py` and restart the server. Add handling in the planner and workflow before letting an agent invoke it. The two write tools are deliberately unavailable to the model.

## Request lifecycle

1. Login issues an eight-hour JWT. One demo account represents each role.
2. Each chat turn gets a run ID and an independent LangGraph thread. A conversation ID links turns. The planner receives the previous plan for a follow-up. Each review has its own persisted checkpoint.
3. The local demo parses common patterns. A configured model instead receives the read tools through LangChain. A quote triggers concurrent inventory, supplier and policy calls. SSE carries tool progress and the result to the browser.
4. Integer rupee calculations and eligibility rules run in the supplier domain. The policy tool retrieves source passages. Editing Markdown alone does not change enforcement. Update and test the corresponding Python rules in `database/store.py` as well.
5. The review node uses LangGraph interrupt. Only the manager endpoint can move a pending run into the approved state. A conditional SQL update prevents a second decision. The purchase server rechecks the quote and the email server requires an existing approved order.
6. Order and draft writes use the run ID as a unique key. They are separate writes. If draft storage fails, a recorded order may already exist. Restore the service and retry from Approvals. A changed quote requires a fresh request. This design uses one API worker.
7. Approved order notes can appear as related orders for later requests in the same role. These notes are informational and never authorize a new order.

## Retrieval and trade-offs

Local retrieval blends text overlap, title weighting and cosine similarity on 256-dimensional hashed word features. A small synonym table normalizes common procurement terms. These features are deterministic and inexpensive, with limited ability to understand paraphrases. No embedding model download is required.

The Docker profile uses Weaviate hybrid search with the same self-provided vectors and BM25, plus pgvector for related-order recall. For a larger application, use a trained encoder consistently for ingestion and queries, reindex records after changing the representation, and benchmark recall on a labeled set.

The UI displays tool timings, total response time and reported model token usage. Review wait time is excluded from response latency. The overview lists recent requests from a 150-row history window. Optional Langfuse callbacks can capture more details.

## API reference

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Last discovered tools and configured provider |
| POST | `/api/login` | JSON fields role and password |
| GET | `/api/workspace` | Visible history, orders, inventory and catalog |
| POST | `/api/discover` | Refresh tool registry |
| POST | `/api/chat` | JSON fields question and conversation (UUID). Returns SSE |
| POST | `/api/review/{id}` | JSON field approve (boolean). Manager only |
| POST | `/api/retry/{id}` | Retry an interrupted approved request. Manager only |

Use an Authorization header with a Bearer token for all except login and health. The role passwords and localhost defaults are for local development. Real deployment would require named users, stronger authorization, audit retention, concurrency controls, and authenticated infrastructure.
