import typer
from rich.console import Console
from rich.table import Table
from rich.prompt import Prompt, IntPrompt
from datetime import datetime, timedelta

from .db import init_db, get_conn

app = typer.Typer(help="Personal decision tracking CLI", no_args_is_help=True)
console = Console()

TODAY = datetime.now().strftime("%Y-%m-%d")


@app.callback()
def bootstrap():
    init_db()


@app.command()
def add():
    """Log a new decision"""
    console.print("\n[bold cyan]New Decision[/bold cyan]\n")

    title      = Prompt.ask("What is the decision")
    context    = Prompt.ask("Background / context", default="")
    options    = Prompt.ask("Options you considered (comma-separated)", default="")
    choice     = Prompt.ask("What did you choose")
    confidence = IntPrompt.ask("Confidence level 1–10", default=5)
    risk       = Prompt.ask("Risk level", choices=["low", "medium", "high"], default="medium")
    reasoning  = Prompt.ask("Why did you choose this")
    tags       = Prompt.ask("Tags (career/relationship/money/health)", default="")
    default_review = (datetime.now() + timedelta(days=90)).strftime("%Y-%m-%d")
    review_at  = Prompt.ask("Scheduled review date", default=default_review)

    with get_conn() as conn:
        cursor = conn.execute(
            """INSERT INTO decisions
               (title, context, options, choice, confidence, risk, reasoning, tags, created_at, review_at)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (title, context, options, choice, confidence, risk, reasoning, tags, TODAY, review_at),
        )
        new_id = cursor.lastrowid

    console.print(f"\n[green]✓ Saved (id={new_id})[/green]")


@app.command(name="list")
def list_decisions():
    """List all decisions, flagging ones due for review"""
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT d.*, COUNT(r.id) AS review_count
            FROM decisions d
            LEFT JOIN reviews r ON r.decision_id = d.id
            GROUP BY d.id
            ORDER BY d.created_at DESC
        """).fetchall()

    if not rows:
        console.print("[dim]No decisions yet. Use 'decision add' to get started.[/dim]")
        return

    table = Table(show_header=True, header_style="bold cyan", box=None)
    table.add_column("ID",         style="dim",      width=4)
    table.add_column("Decision",                     width=32)
    table.add_column("Choice",                       width=16)
    table.add_column("Conf",       justify="center", width=5)
    table.add_column("Risk",       justify="center", width=8)
    table.add_column("Created",                      width=11)
    table.add_column("Review by",                    width=11)
    table.add_column("",                             width=14)

    for row in rows:
        overdue  = row["review_at"] and row["review_at"] <= TODAY and row["review_count"] == 0
        reviewed = row["review_count"] > 0
        if overdue:
            status = "[red]⚠ review due[/red]"
        elif reviewed:
            status = "[dim]✓ reviewed[/dim]"
        else:
            status = ""

        table.add_row(
            str(row["id"]),
            row["title"],
            row["choice"],
            str(row["confidence"]),
            row["risk"] or "",
            row["created_at"],
            row["review_at"] or "",
            status,
        )

    console.print(table)


@app.command()
def review(decision_id: int = typer.Argument(..., help="ID of the decision to review")):
    """Record the outcome of a decision"""
    with get_conn() as conn:
        decision = conn.execute("SELECT * FROM decisions WHERE id=?", (decision_id,)).fetchone()

    if not decision:
        console.print(f"[red]No decision with id={decision_id}[/red]")
        raise typer.Exit(1)

    console.print(f"\n[bold cyan]Review #{decision_id}: {decision['title']}[/bold cyan]")
    console.print(f"Choice:    {decision['choice']}")
    console.print(f"Reasoning: {decision['reasoning']}\n")

    outcome      = Prompt.ask("How did it turn out")
    satisfaction = IntPrompt.ask("Satisfaction 1–10", default=5)
    learned      = Prompt.ask("What did you learn")

    with get_conn() as conn:
        conn.execute(
            """INSERT INTO reviews (decision_id, outcome, satisfaction, learned, reviewed_at)
               VALUES (?,?,?,?,?)""",
            (decision_id, outcome, satisfaction, learned, TODAY),
        )

    console.print("\n[green]✓ Review saved[/green]")


@app.command()
def show(decision_id: int = typer.Argument(..., help="Decision ID")):
    """Show full detail for a decision and all its reviews"""
    with get_conn() as conn:
        decision = conn.execute("SELECT * FROM decisions WHERE id=?", (decision_id,)).fetchone()
        reviews  = conn.execute(
            "SELECT * FROM reviews WHERE decision_id=? ORDER BY reviewed_at", (decision_id,)
        ).fetchall()

    if not decision:
        console.print(f"[red]No decision with id={decision_id}[/red]")
        raise typer.Exit(1)

    console.print(f"\n[bold]#{decision['id']} {decision['title']}[/bold]  [dim]{decision['created_at']}[/dim]")
    if decision["context"]:
        console.print(f"Context:   {decision['context']}")
    if decision["options"]:
        console.print(f"Options:   {decision['options']}")
    console.print(f"Choice:    [bold]{decision['choice']}[/bold]")
    console.print(f"Reasoning: {decision['reasoning']}")
    console.print(f"Confidence: {decision['confidence']}/10   Risk: {decision['risk']}")
    if decision["tags"]:
        console.print(f"Tags: {decision['tags']}")

    if not reviews:
        console.print("\n[dim]No reviews yet[/dim]")
        return

    console.print("\n[bold cyan]Reviews[/bold cyan]")
    for r in reviews:
        console.print(f"\n[dim]{r['reviewed_at']}[/dim]")
        console.print(f"Outcome:      {r['outcome']}")
        console.print(f"Satisfaction: {r['satisfaction']}/10")
        console.print(f"Learned:      {r['learned']}")
