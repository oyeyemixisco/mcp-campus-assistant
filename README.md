# University MCP Assistant 

A browser-based assistant for querying university courses, reading local notes and drafting study summaries for students. MCP with separate servers, a shared client and a Groq-powered tool-calling agent.

<img width="1792" height="1120" alt="Screenshot 2026-12-16 at 23 34 28" src="https://github.com/user-attachments/assets/05a294da-ed0a-4f68-91b3-8e62163119f4" />


## What it does

- Finds courses and retrieves their schedules and assignment deadlines.
- Lists and reads notes from a restricted local workspace.
- Combines course information and notes in a single conversation.
- Drafts summaries for review; saves `summary.md` only after approval.
- Displays discovered MCP tools, their input schemas, resources, prompts and tool-call results.
- Runs two fixed MCP demo workflows without an LLM or API key.

<img width="1792" height="1120" alt="Screenshot 2026-12-16 at 23 36 18" src="https://github.com/user-attachments/assets/a5f5d872-f4b3-4908-878f-01951c259905" />


## Architecture

```mermaid
flowchart LR
    U[User] --> UI[Streamlit interface]
    UI --> H[Agent host]
    H <--> G[Groq LLM]
    H <-->|MCP over stdio| A[University server]
    H <-->|MCP over stdio| B[Filesystem server]
    A --> C[Course data]
    B --> F[Local notes]
    H --> R[Summary review]
    R -->|Explicit approval| B
```

The language model chooses tools. The host checks and executes them through MCP, returns the results to the model, and repeats until an answer is produced or a limit is reached. The model never receives a tool that directly writes to disk.

## Getting started

Use Python 3.11 or 3.12. The project follows the **MCP Python SDK v2** interface used in the workshop. No Node.js or GPU is needed: the filesystem example has been reimplemented as a small Python MCP server.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1` and copy the settings with `Copy-Item .env.example .env`.

For AI agent mode, get a key from [Groq Console](https://console.groq.com/keys) and add it to `.env`:

```dotenv
GROQ_API_KEY=your_key_here
GROQ_MODEL=openai/gpt-oss-20b
```

Start the interface locally:

```bash
python -m streamlit run app.py --server.address 127.0.0.1
```

Open <http://localhost:8501>. Select **MCP demo (no API key)** if you only want to explore MCP. Demo mode makes real MCP calls but uses fixed workflows rather than an LLM.

## Try it

| Question / action | Expected workflow |
| --- | --- |
| Which course covers MCP, and when is its deadline? | Search courses, retrieve course details |
| Compare RAG, MCP and AI agents using the notes. | List/read notes, answer from returned text |
| Find the computer vision course and read the course notes. | Use both servers |
| Read the three notes and draft a study summary. | Read notes, propose a draft, wait for approval |
| Open MCP inspector and discover capabilities. | List tools, resources and prompts |
| Render the study plan prompt for AI202. | Retrieve the reusable MCP prompt |

The example course `AI202` has a Friday schedule and a deadline of 2026-12-18. These are fictional data, not a live university timetable.

<img width="1792" height="1120" alt="Screenshot 2026-12-16 at 23 38 30" src="https://github.com/user-attachments/assets/e881b516-212e-4e91-8ab5-e9f19896d238" />


## Interface

<img width="1792" height="1120" alt="Screenshot 2026-12-16 at 23 38 46" src="https://github.com/user-attachments/assets/c912fe5a-1984-428e-91eb-baf60f44152e" />


| Tab | Function |
| --- | --- |
| Assistant | Conversation, AI mode, fixed demo workflows, call counts and expandable tool traces |
| MCP inspector | Tool schemas, resources, reusable prompts |
| Review & save | Edit and download the draft, approve creation of `summary.md`, or discard |

Tool traces can be exported as JSON. Summary creation is confirmed by the filesystem server; it does not overwrite existing summaries. Move or remove an old summary manually if you want to create a new one.

## MCP capabilities

| Server | Capabilities |
| --- | --- |
| University | `search_courses`, `get_deadline`, `get_schedule`, `get_course_details` |
| University resources | `university://regulations`, `university://policies` |
| University prompt | `study_plan` |
| Filesystem | `list_directory`, `read_text_file`, `read_multiple_files` |
| Approved-write server | `write_summary` (only enabled in a separate process after user approval) |

`propose_summary` is a host-side function, not an MCP server tool. It holds a draft for human review and cannot modify files. The inspector accesses resources and prompts directly through MCP; these are not presented as LLM tools.

## Tests and verification

```bash
python -m pytest -q
python cli.py --mode inspect
python cli.py --mode course
python cli.py --mode notes
```

The first command tests workspace restrictions, write-once behaviour, the agent loop, tool allowlisting and execution budgets. The other commands exercise the MCP transport without a paid API or model. The real two-server integration test requires the MCP SDK; it is skipped if the package is missing. GitHub Actions installs dependencies and runs the test suite.

## Safety and limitations

- Only flat `.txt` and `.md` files inside `workspace/` are exposed. Traversal, symlinks, hidden files and oversized files are rejected.
- The agent has a tool allowlist, a maximum of six model rounds and twelve tool requests, and per-call timeouts.
- Writes require a separate user action and use exclusive creation to avoid accidental overwrites.
- The API key remains outside the workspace; `.env`, private notes and generated summaries are ignored by Git.
- AI agent mode sends questions, recent conversation and returned tool data to Groq. Do not use confidential files or personal records. Tool output is untrusted; prompting alone cannot eliminate prompt injection.

## Project layout

```text
mcp-campus-assistant/
├── app.py                 # Browser interface
├── agent.py               # Bounded model/tool loop
├── mcp_host.py            # MCP client and capability routing
├── university_server.py   # Original university capabilities
├── filesystem_server.py   # Restricted filesystem MCP server
├── workspace_ops.py       # File safety checks
├── cli.py                 # Command-line demo and discovery
├── workspace/             # Fictional example notes
├── tests/                 # Unit and integration tests
├── .github/workflows/     # Automated tests
├── .env.example
└── requirements.txt
```

## References

- [Model Context Protocol Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [Official filesystem server](https://github.com/modelcontextprotocol/servers/tree/main/src/filesystem) — inspiration for the restricted Python implementation
- AI Worshop course delivered by Masoud Navidi
- [Groq local tool calling](https://console.groq.com/docs/tool-use/local-tool-calling)
- [Streamlit](https://streamlit.io/)
