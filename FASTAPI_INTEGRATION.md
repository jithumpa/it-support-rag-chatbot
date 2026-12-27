# A1: IT Support RAG Chatbot - FastAPI Integration

## Overview

The IT Support RAG Chatbot now features full FastAPI REST server integration that the Streamlit chatbot actually calls. This satisfies the requirement for the chatbot to use a REST ticket server.

## Architecture

```
Streamlit Web App (Port 8503)
         ↓
    Agent (agent.py)
         ↓
  ToolExecutor (mcp_tools.py)
         ↓
   FastAPI REST Server (Port 8000)
         ↓
  TicketManager (mcp_server.py)
         ↓
   SQLite Database (tickets.db)
```

## Components

### 1. FastAPI REST Server (`mcp_server.py`)

**Features**:
- RESTful API endpoints for ticket management (CRUD)
- Pydantic models for validation
- SQLite database for persistence
- Fallback mode when unavailable

**Endpoints**:
- `POST /tickets/` - Create new ticket
- `GET /tickets/{ticket_id}` - Get ticket details
- `GET /tickets/` - List tickets (with filtering)
- `PUT /tickets/{ticket_id}` - Update ticket
- `DELETE /tickets/{ticket_id}` - Delete ticket
- `GET /health` - Health check

### 2. Tool Executor (`mcp_tools.py`)

**Features**:
- Calls FastAPI endpoints when server available
- Fallback to mock data when server down
- Error handling and logging
- RAG system integration

**Tools**:
1. **search_knowledge_base**: Searches IT knowledge base via RAG
2. **create_ticket**: POSTs to `/tickets/` endpoint
3. **get_ticket_status**: GETs from `/tickets/{ticket_id}` endpoint
4. **get_current_datetime**: Returns current date/time
5. **search_web**: Placeholder for web search

## Running the Full Stack

### Option 1: Automated Script

```bash
chmod +x start.sh
./start.sh
```

### Option 2: Manual (Two Terminals)

**Terminal 1 - FastAPI Server**:
```bash
python3 -m uvicorn mcp_server:app --host 0.0.0.0 --port 8000 --reload
```

**Terminal 2 - Streamlit App**:
```bash
python3 -m streamlit run app.py --server.port 8503
```

## Testing the Integration

### Health Check
```bash
curl http://localhost:8000/health
```

### Create Ticket
```bash
curl -X POST http://localhost:8000/tickets/ \
  -H "Content-Type: application/json" \
  -d '{
    "issue": "Network down",
    "description": "Cannot access intranet",
    "priority": "High"
  }'
```

### Get Ticket Status
```bash
curl http://localhost:8000/tickets/TKT-20231227123456
```

### Via Streamlit UI

1. Go to http://localhost:8503
2. Try: "Create a ticket for a printer issue"
3. Agent will call create_ticket tool
4. FastAPI stores in database
5. Ticket ID returned to user

## API Documentation

Once FastAPI is running:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Database

**SQLite**: `tickets.db` (auto-created)

**Table**: `tickets` with columns
- ticket_id (PRIMARY KEY)
- issue, description
- priority, status
- category, created_at, updated_at, notes

## Error Handling

- Server unavailable → Fallback mock response
- Invalid ticket ID → 404 error
- Database error → Graceful degradation

## Troubleshooting

**"Connection refused"**: FastAPI server not running
```bash
python3 -m uvicorn mcp_server:app --port 8000
```

**Port already in use**:
```bash
python3 -m uvicorn mcp_server:app --port 8001
# Then update mcp_tools.py: TICKET_SERVER_URL = "http://localhost:8001"
```

**Tickets not persisting**: Reset database
```bash
rm tickets.db
# Server auto-recreates on next run
```

## Summary

✅ FastAPI REST server with full CRUD operations
✅ ToolExecutor calls actual endpoints
✅ Fallback support for offline mode
✅ SQLite persistence
✅ Error handling and logging
✅ Fully testable via REST API and Streamlit UI
