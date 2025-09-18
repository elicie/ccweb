import sqlite3
import json
import uuid
from datetime import datetime
from typing import List, Dict, Optional
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

class Database:
    def __init__(self, db_path: str = "claude_code.db"):
        self.db_path = db_path
        self.init_db()

    def init_db(self):
        """Initialize database tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Create projects table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS projects (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                name TEXT NOT NULL,
                description TEXT,
                repo_url TEXT,
                cli_type TEXT,
                project_type TEXT,
                platform TEXT,
                repo_owner TEXT,
                repo_name TEXT,
                status TEXT DEFAULT 'active',
                created_at TEXT NOT NULL,
                last_modified TEXT NOT NULL,
                settings TEXT
            )
        ''')

        # Create agents table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS agents (
                id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                user_id TEXT NOT NULL,
                type TEXT NOT NULL,
                session_id TEXT,
                status TEXT DEFAULT 'idle',
                created_at TEXT NOT NULL,
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
            )
        ''')

        conn.commit()
        conn.close()
        logger.info(f"Database initialized at {self.db_path}")

    def create_project(self, user_id: str, project_data: dict) -> dict:
        """Create a new project"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        project_id = str(uuid.uuid4())
        now = datetime.now().isoformat()

        cursor.execute('''
            INSERT INTO projects (
                id, user_id, name, description, repo_url, cli_type,
                project_type, platform, repo_owner, repo_name,
                status, created_at, last_modified, settings
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            project_id,
            user_id,
            project_data.get('name'),
            project_data.get('description', ''),
            project_data.get('repo_url', ''),
            project_data.get('cli_type', 'claude'),
            project_data.get('project_type', 'new'),
            project_data.get('platform'),
            project_data.get('repo_owner'),
            project_data.get('repo_name'),
            'active',
            now,
            now,
            json.dumps(project_data.get('settings', {}))
        ))

        conn.commit()
        conn.close()

        return self.get_project(project_id, user_id)

    def get_project(self, project_id: str, user_id: str) -> Optional[dict]:
        """Get a single project"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute('''
            SELECT * FROM projects
            WHERE id = ? AND user_id = ?
        ''', (project_id, user_id))

        row = cursor.fetchone()
        conn.close()

        if row:
            project = dict(row)
            if project.get('settings'):
                project['settings'] = json.loads(project['settings'])
            return project
        return None

    def get_user_projects(self, user_id: str) -> List[dict]:
        """Get all projects for a user"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute('''
            SELECT * FROM projects
            WHERE user_id = ?
            ORDER BY last_modified DESC
        ''', (user_id,))

        rows = cursor.fetchall()
        conn.close()

        projects = []
        for row in rows:
            project = dict(row)
            if project.get('settings'):
                project['settings'] = json.loads(project['settings'])
            projects.append(project)

        return projects

    def update_project(self, project_id: str, user_id: str, updates: dict) -> Optional[dict]:
        """Update a project"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Build update query dynamically
        update_fields = []
        values = []

        allowed_fields = ['name', 'description', 'repo_url', 'cli_type',
                         'platform', 'repo_owner', 'repo_name', 'status']

        for field in allowed_fields:
            if field in updates:
                update_fields.append(f"{field} = ?")
                values.append(updates[field])

        if 'settings' in updates:
            update_fields.append("settings = ?")
            values.append(json.dumps(updates['settings']))

        # Always update last_modified
        update_fields.append("last_modified = ?")
        values.append(datetime.now().isoformat())

        # Add WHERE conditions
        values.extend([project_id, user_id])

        query = f'''
            UPDATE projects
            SET {', '.join(update_fields)}
            WHERE id = ? AND user_id = ?
        '''

        cursor.execute(query, values)
        conn.commit()

        if cursor.rowcount > 0:
            conn.close()
            return self.get_project(project_id, user_id)

        conn.close()
        return None

    def delete_project(self, project_id: str, user_id: str) -> bool:
        """Delete a project"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            DELETE FROM projects
            WHERE id = ? AND user_id = ?
        ''', (project_id, user_id))

        conn.commit()
        deleted = cursor.rowcount > 0
        conn.close()

        return deleted

    def create_agent(self, project_id: str, user_id: str, agent_type: str) -> dict:
        """Create a new agent for a project"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        agent_id = str(uuid.uuid4())
        now = datetime.now().isoformat()

        cursor.execute('''
            INSERT INTO agents (
                id, project_id, user_id, type, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            agent_id,
            project_id,
            user_id,
            agent_type,
            'idle',
            now
        ))

        conn.commit()
        conn.close()

        return {
            'id': agent_id,
            'project_id': project_id,
            'user_id': user_id,
            'type': agent_type,
            'status': 'idle',
            'created_at': now
        }

    def get_project_agents(self, project_id: str, user_id: str) -> List[dict]:
        """Get all agents for a project"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute('''
            SELECT * FROM agents
            WHERE project_id = ? AND user_id = ?
            ORDER BY created_at DESC
        ''', (project_id, user_id))

        rows = cursor.fetchall()
        conn.close()

        return [dict(row) for row in rows]

    def update_agent_session(self, agent_id: str, session_id: str, status: str = 'running') -> bool:
        """Update agent session ID and status"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            UPDATE agents
            SET session_id = ?, status = ?
            WHERE id = ?
        ''', (session_id, status, agent_id))

        conn.commit()
        updated = cursor.rowcount > 0
        conn.close()

        return updated

# Create global database instance
db = Database()