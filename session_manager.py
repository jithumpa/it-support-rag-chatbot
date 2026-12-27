"""Session Manager - Conversation persistence"""
import os, json, logging, sqlite3
from datetime import datetime
from typing import Optional, Dict, Any, List
from contextlib import contextmanager

logger = logging.getLogger(__name__)

class SessionManager:
    def __init__(self, db_path="./sessions.db"):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""CREATE TABLE IF NOT EXISTS sessions 
                (session_id TEXT PRIMARY KEY, user_id TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, 
                 updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, status TEXT DEFAULT 'active')""")
            cursor.execute("""CREATE TABLE IF NOT EXISTS messages 
                (message_id INTEGER PRIMARY KEY, session_id TEXT, role TEXT, content TEXT, 
                 timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY (session_id) REFERENCES sessions(session_id))""")
            cursor.execute("""CREATE TABLE IF NOT EXISTS tickets 
                (ticket_id TEXT PRIMARY KEY, session_id TEXT, description TEXT, priority TEXT DEFAULT 'Medium',
                 status TEXT DEFAULT 'OPEN', created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, 
                 updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY (session_id) REFERENCES sessions(session_id))""")
            conn.commit()
            logger.info(f"✅ Database initialized at {self.db_path}")
    
    @contextmanager
    def _get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()
    
    def create_session(self, session_id, user_id="default"):
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("INSERT INTO sessions (session_id, user_id) VALUES (?, ?)", (session_id, user_id))
                conn.commit()
                return {"session_id": session_id, "user_id": user_id, "status": "active"}
        except sqlite3.IntegrityError:
            return self.get_session(session_id)
    
    def get_session(self, session_id):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM sessions WHERE session_id = ?", (session_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def add_message(self, session_id, role, content):
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("INSERT INTO messages (session_id, role, content) VALUES (?, ?, ?)", 
                             (session_id, role, content))
                conn.commit()
                return {"message_id": cursor.lastrowid, "session_id": session_id, "role": role, 
                       "timestamp": datetime.now().isoformat()}
        except Exception as e:
            logger.error(f"Error adding message: {str(e)}")
            raise
    
    def get_messages(self, session_id, limit=50):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM messages WHERE session_id = ? ORDER BY timestamp ASC LIMIT ?", 
                         (session_id, limit))
            return [dict(row) for row in cursor.fetchall()]
    
    def save_ticket(self, ticket_id, session_id, description, priority="Medium"):
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("INSERT INTO tickets (ticket_id, session_id, description, priority) VALUES (?, ?, ?, ?)",
                             (ticket_id, session_id, description, priority))
                conn.commit()
                return {"ticket_id": ticket_id, "description": description, "priority": priority, "status": "OPEN"}
        except Exception as e:
            logger.error(f"Error saving ticket: {str(e)}")
            raise
    
    def get_ticket(self, ticket_id):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM tickets WHERE ticket_id = ?", (ticket_id,))
            row = cursor.fetchone()
            return dict(row) if row else None

def get_session_manager():
    return SessionManager()
