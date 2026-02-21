# 🧠 SchemaSense AI — AI-Powered Multi-Database Schema Analyzer

SchemaSense AI is a state-of-the-art database analysis tool that allows users to connect to various databases, explore their schemas, and query them using natural language. It leverages **LangGraph**, **Groq (Mistral-8x7b)**, and **FastAPI** to provide a seamless, high-performance experience with **End-to-End Encryption** for maximum security.
<img width="1908" height="899" alt="image" src="https://github.com/user-attachments/assets/f002c6dc-1eb9-4867-9e25-82ce15dfea34" />
<img width="1915" height="912" alt="image" src="https://github.com/user-attachments/assets/cb2a588d-c1a1-44a5-90ec-bf806ef2d918" />
<img width="1919" height="938" alt="image" src="https://github.com/user-attachments/assets/e66ebdcb-b3fe-43a5-b2c9-efbb9717a7e9" />
<img width="1920" height="919" alt="image" src="https://github.com/user-attachments/assets/0d4eb342-38ed-463c-9aa5-aada594cbec3" />
<img width="1920" height="911" alt="image" src="https://github.com/user-attachments/assets/0d86bafa-9630-49fb-98f8-6bdb543e3b92" />


---

## 🚀 Core Features

- **Multi-Database Support**: Connect to MongoDB, MySQL, PostgreSQL, SQL Server, and SQLite from a single interface.
- **AI Agent (LangGraph)**: A persistent AI agent that understands your database schema and helps you write complex queries.
- **Natural Language Querying**: Talk to your data. Ask "Who are the top 10 users?" and get instant SQL/NoSQL.
- **Live Schema Explorer**: Visualize tables, collections, columns, types, and primary keys in real-time.
- **Ephemeral Session Memory**: The agent remembers your conversation history during the session for context-aware Follow-ups.
- **Performance**: Built with FastAPI for high-throughput and low-latency responses.

---

## � Project Structure

```text
SchemaSense-AI/
├── api/                        # Backend Application Core
│   ├── agent/                  # AI Agent Logic (LangGraph)
│   ├── connectors/             # Database Connection Layer
│   ├── core/                   # Shared Utilities & Security
│   ├── routes/                 # FastAPI Endpoints
│   ├── schemas/                # Pydantic Models (Validation)
│   └── services/               # Business Logic Layer
├── static/                     # Frontend Assets (JS, CSS)
├── templates/                  # Jinja2 HTML Templates
├── logs/                       # Application Logs
├── main.py                     # Entry point & Encryption Middleware
├── run.sh                      # Execution Script
└── setup.sh                    # Installation Script
```

---

## 🏗️ Architecture & Data Flow

### 🔄 How It Works: The Data Flow

1. **The Handshake & E2E Setup**:
   - When the user opens the app, the browser calls `/api/handshake`.
   - The server returns the `ENCRYPTION_KEY` (shared secret).
   - The browser initializes `AppCrypto` and stores the key in `sessionStorage`.

2. **Secure Connection Flow**:
   - User fills the DB connection form.
   - `connection.js` encrypts the credentials into a `cipher` + `iv` blob.
   - The request is sent to `/api/connect`.
   - **Middleware Interception**: The `main.py` middleware catches the request, decrypts the body, and passes the plain JSON to the FastAPI route.
   - **Session Manager**: `manager.py` takes the credentials, encrypts them using **Fernet**, and keeps them in RAM.

3. **AI Agent Chat Flow (LangGraph)**:
   - User asks a question (e.g., "Show me the top 5 tables").
   - `agent.js` encrypts the message and sends it to `/api/agent/chat`.
   - **Agent Pipeline**: Fetch schema -> LLM Query Gen -> Safety Check -> Execute -> Format Result.
   - **Memory**: Conversation history is stored in memory for context-aware Follow-ups.

---

## 🛡️ Security Architecture

| Boundary        | Technology       | Protection                                                                |
| :-------------- | :--------------- | :------------------------------------------------------------------------ |
| **Network**     | AES-256-CBC      | Prevents packet sniffing and DevTools "Network" tab inspection.           |
| **Server RAM**  | Fernet (AES-128) | Protects credentials from memory dumps even if the server is compromised. |
| **Persistence** | None             | Zero-disk storage of DB credentials ensures no long-term exposure.        |
| **Database**    | Read-Only Layer  | Prevents accidental or malicious data modification.                       |

---

## 🧠 Design Decisions

- **FastAPI Middleware**: Used for encryption to keep the business logic "clean" and unaware of the security layer.
- **LangGraph**: Stateful agent orchestration for reliable multi-step query generation.
- **Glassmorphism**: Premium, modern UI design for enhanced user engagement.

---

## 🛡️ Security Deep Dive (How Secure We Are)

Security is the cornerstone of SchemaSense AI. We implement a multi-layered security architecture:

### 1. End-to-End Encryption (E2E)

All communication between your browser and the server is encrypted using **AES-256-CBC**.

- **The Problem**: Standard HTTPS protects data _in transit_, but sensitive credentials can still be seen in the browser's "Network" tab or by debugging tools.
- **Our Solution**: Request bodies (including DB passwords) are encrypted by the client _before_ they even hit the network. The server decrypts them only inside a secure middleware.

### 2. Zero-Persistence Credentials

- **No Database for Credentials**: SchemaSense AI **never** saves your database passwords to a file or a permanent database.
- **In-Memory Sessions**: Credentials are stored only in the server's RAM, mapped to an ephemeral session ID.
- **Fernet Encryption**: Even while in RAM, credentials are encrypted using **Symmetric Fernet (AES-128)** to protect against memory-dump attacks.

### 3. Read-Only Enforcement

- The AI agent is restricted to **read-only** operations. Destructive commands (DROP, DELETE, UPDATE) are blocked by a dedicated pre-execution validation layer.

---

## 🧠 The LangGraph Agent Design System

SchemaSense AI uses a **State-Machine Architecture** inspired by LangGraph. This ensures that the AI doesn't just "guess" and answer, but follows a logical transition of states to ensure accuracy and safety.

### 🔄 The Agent Workflow (State Graph)

The agent operates as a directed graph where each state (Node) has a specific responsibility:

```mermaid
graph LR
    Start([Start]) --> Route[Node: Intent Router]
    Route -->|SQL DB| SQLGen[Node: SQL Generator]
    Route -->|NoSQL DB| MongoGen[Node: Mongo Generator]
    Route -->|General| QA[Node: Contextual Q&A]

    SQLGen --> Exec[Node: Safe Executor]
    MongoGen --> Exec

    Exec --> Format[Node: Result Formatter]
    QA --> Format
    Format --> End([Final Response])
```

### 🛠️ How Tool Selection Works

The agent doesn't just send your text to the LLM. It performs **Dynamic Tool Selection** based on the current session state:

1.  **State Detection**: When a request arrives, the agent first inspects the `session_id` to retrieve the active **Schema Metadata**.
2.  **Intent-Based Routing**:
    - If the `db_type` is (MySQL, Postgres, etc.), it activates the **SQL Generation Tool**.
    - If the `db_type` is (MongoDB), it activates the **MQL (Mongo Query Language) Tool**.
    - If the user is asking a general question (e.g., "What are my relationships?"), it selects the **General Q&A Tool**.
3.  **Schema Injection**: The specific tool then injects the _minimized schema_ relevant to that database into the prompt (System Message).
4.  **Circular Validation**: If a generated query fails execution (e.g., a typo in a table name), the agent can theoretically loop back (in future updates) to the Generator node with the error message to self-correct.

### 💾 Memory & Context

Unlike stateless LLM calls, our agent implements a **Windowed Buffer Memory**. It stores the last 10 interactions globally per session, allowing you to ask follow-up questions like _"Now filter that by date"_ without re-explaining the query.

---

## ⚙️ Tech Stack & Design System

### Backend (The Brain)

- **FastAPI**: Modern, high-performance web framework.
- **LangGraph**: Orchestrates the AI agent's logic, ensuring reliable multi-step query generation.
- **Pydantic**: Robust data validation and settings management.
- **Groq AI**: Utilizing Mistral-8x7b via Groq's LPU™ for near-instant AI responses.

### Frontend (User Experience)

- **Glassmorphism UI**: A sleek, modern design with translucent layers and neon accents.
- **Tailwind CSS**: Utility-first styling for a responsive and premium feel.
- **CryptoJS**: Industry-standard library for client-side encryption.
- **Highlight.js**: Syntax highlighting for generated SQL and MongoDB queries.

### DB Connectors

- Custom-built drivers for **PyMongo, PyMySQL, Psycopg2, PyODBC, and SQLite3**.
- Optimized schema discovery that sampless data (for MongoDB) or queries metadata tables (for SQL).

---

## 🛠️ Installation & Setup

### 1. Prerequisites

- Python 3.9+
- [Groq API Key](https://console.groq.com/)
- ODBC Driver 17 for SQL Server (optional, for SQL Server support)

### 2. Quick Start

```bash
# Clone the repository
git clone <repo-url>
cd SchemaSense-AI

# Run the setup script (installs dependencies and creates .env)
./setup.sh

# Start the server
./run.sh
```

### 3. Environment Variables

Configure your `.env` file with the following:

```env
GROQ_API_KEY=your_groq_key
ENCRYPTION_KEY=32_byte_base64_key
SECRET_KEY=fastapi_secret
```

---

## 🗺️ Architecture Overview

```mermaid
graph TD
    User((User)) -->|Encrypted UI| Frontend[Jinja2 + Tailwind]
    Frontend -->|AES-256-CBC| Middleware[Encryption Middleware]
    Middleware -->|Decrypted Payload| API[FastAPI Routes]
    API -->|Session ID| SessionMgr[In-Memory Session Manager]
    API -->|Query/Message| Agent[LangGraph AI Agent]
    Agent -->|Context| LLM[Groq LPU Mistral-8x7b]
    Agent -->|Execute| Connectors[Multi-DB Connectors]
    Connectors -->|Query| DB[(External Databases)]
    DB -->|Results| Connectors
    Connectors -->|Data| Agent
    Agent -->|Response| API
    API -->|JSON| Middleware
    Middleware -->|Encrypted JSON| User
```

---

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.
