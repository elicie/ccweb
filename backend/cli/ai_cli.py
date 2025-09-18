import os
import sys
import json
from typing import Optional

import typer
import requests

app = typer.Typer(help="AI Project CLI for creating projects, selecting agents, and starting tasks")

API_BASE = os.getenv("API_BASE", "http://localhost:8000/api")


def _req(method: str, path: str, **kwargs):
    url = f"{API_BASE}{path}"
    headers = kwargs.pop("headers", {})
    # Simple user-id header for prototype backend dependency
    headers.setdefault("X-User-Id", os.getenv("USER_ID", "demo-user"))
    resp = requests.request(method, url, headers=headers, **kwargs)
    if resp.status_code >= 400:
        try:
            detail = resp.json()
        except Exception:
            detail = resp.text
        typer.secho(f"HTTP {resp.status_code}: {detail}", fg=typer.colors.RED)
        raise typer.Exit(1)
    return resp


@app.command("agents")
def list_agents():
    """List available agents (models)."""
    agents = ["claude", "codex"]
    typer.echo(json.dumps({"agents": agents}, ensure_ascii=False, indent=2))


@app.command("project-create")
def project_create(
    name: str = typer.Option(..., help="Project name"),
    project_type: str = typer.Option("new", help="new|existing"),
    repo_url: Optional[str] = typer.Option(None, help="Repository URL for existing project"),
    cli_type: str = typer.Option("claude", help="claude|codex"),
    description: Optional[str] = typer.Option(None, help="Optional description"),
):
    payload = {
        "name": name,
        "project_type": project_type,
        "repo_url": repo_url or "",
        "cli_type": cli_type,
        "description": description or "",
    }
    resp = _req("POST", "/projects", json=payload)
    typer.echo(json.dumps(resp.json(), ensure_ascii=False, indent=2))


@app.command("task-start")
def task_start(
    prompt: str = typer.Option(..., help="Task prompt"),
    repo_url: str = typer.Option(..., help="Git repo URL"),
    branch: str = typer.Option("main", help="Target branch"),
    agent: str = typer.Option("claude", help="claude|codex"),
    project_id: Optional[str] = typer.Option(None, help="Optional project id"),
):
    payload = {
        "prompt": prompt,
        "repo_url": repo_url,
        "branch": branch,
        "model": agent,
        "project_id": project_id,
    }
    resp = _req("POST", "/tasks", json=payload)
    typer.echo(json.dumps(resp.json(), ensure_ascii=False, indent=2))


@app.command("terminal-create")
def terminal_create(cli_type: str = typer.Option("claude", help="claude|codex")):
    payload = {"cli_type": cli_type}
    resp = _req("POST", "/terminal/create", json=payload)
    typer.echo(json.dumps(resp.json(), ensure_ascii=False, indent=2))


@app.command("terminal-sessions")
def terminal_sessions():
    resp = _req("GET", "/terminal/sessions")
    typer.echo(json.dumps(resp.json(), ensure_ascii=False, indent=2))


def main():
    app()


if __name__ == "__main__":
    main()

