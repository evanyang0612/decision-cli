import typer
from rich.console import Console
from rich.table import Table
from rich.prompt import Prompt, IntPrompt
from datetime import datetime, timedelta

from .db import init_db, get_conn

app = typer.Typer(help="個人決策記錄系統", no_args_is_help=True)
console = Console()

TODAY = datetime.now().strftime("%Y-%m-%d")


@app.callback()
def bootstrap():
    init_db()


@app.command()
def add():
    """記錄一個新決策"""
    console.print("\n[bold cyan]新增決策[/bold cyan]\n")

    title      = Prompt.ask("決策是什麼")
    context    = Prompt.ask("當下背景", default="")
    options    = Prompt.ask("考慮過哪些選項（逗號分隔）", default="")
    choice     = Prompt.ask("最終選擇")
    confidence = IntPrompt.ask("當下信心程度 1–10", default=5)
    risk       = Prompt.ask("風險", choices=["low", "medium", "high"], default="medium")
    reasoning  = Prompt.ask("為什麼這樣決定")
    tags       = Prompt.ask("標籤（career/relationship/money/health）", default="")
    default_review = (datetime.now() + timedelta(days=90)).strftime("%Y-%m-%d")
    review_at  = Prompt.ask("預計回顧日期", default=default_review)

    with get_conn() as conn:
        cursor = conn.execute(
            """INSERT INTO decisions
               (title, context, options, choice, confidence, risk, reasoning, tags, created_at, review_at)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (title, context, options, choice, confidence, risk, reasoning, tags, TODAY, review_at),
        )
        new_id = cursor.lastrowid

    console.print(f"\n[green]✓ 已記錄（id={new_id}）[/green]")


@app.command(name="list")
def list_decisions():
    """列出所有決策，標記該回顧的項目"""
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT d.*, COUNT(r.id) AS review_count
            FROM decisions d
            LEFT JOIN reviews r ON r.decision_id = d.id
            GROUP BY d.id
            ORDER BY d.created_at DESC
        """).fetchall()

    if not rows:
        console.print("[dim]還沒有決策記錄。用 decision add 開始。[/dim]")
        return

    table = Table(show_header=True, header_style="bold cyan", box=None)
    table.add_column("ID",   style="dim",   width=4)
    table.add_column("決策",               width=32)
    table.add_column("選擇",               width=16)
    table.add_column("信心", justify="center", width=5)
    table.add_column("風險", justify="center", width=8)
    table.add_column("記錄日",             width=11)
    table.add_column("回顧日",             width=11)
    table.add_column("",                   width=12)

    for row in rows:
        overdue  = row["review_at"] and row["review_at"] <= TODAY and row["review_count"] == 0
        reviewed = row["review_count"] > 0
        if overdue:
            status = "[red]⚠ 該回顧了[/red]"
        elif reviewed:
            status = "[dim]✓ 已回顧[/dim]"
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
def review(decision_id: int = typer.Argument(..., help="要回顧的決策 ID")):
    """回顧一個決策的結果"""
    with get_conn() as conn:
        decision = conn.execute("SELECT * FROM decisions WHERE id=?", (decision_id,)).fetchone()

    if not decision:
        console.print(f"[red]找不到 id={decision_id}[/red]")
        raise typer.Exit(1)

    console.print(f"\n[bold cyan]回顧 #{decision_id}：{decision['title']}[/bold cyan]")
    console.print(f"當時選擇：{decision['choice']}")
    console.print(f"當時理由：{decision['reasoning']}\n")

    outcome      = Prompt.ask("結果如何")
    satisfaction = IntPrompt.ask("滿意程度 1–10", default=5)
    learned      = Prompt.ask("學到什麼")

    with get_conn() as conn:
        conn.execute(
            """INSERT INTO reviews (decision_id, outcome, satisfaction, learned, reviewed_at)
               VALUES (?,?,?,?,?)""",
            (decision_id, outcome, satisfaction, learned, TODAY),
        )

    console.print("\n[green]✓ 回顧已記錄[/green]")


@app.command()
def show(decision_id: int = typer.Argument(..., help="決策 ID")):
    """查看一個決策的完整內容與所有回顧"""
    with get_conn() as conn:
        decision = conn.execute("SELECT * FROM decisions WHERE id=?", (decision_id,)).fetchone()
        reviews  = conn.execute(
            "SELECT * FROM reviews WHERE decision_id=? ORDER BY reviewed_at", (decision_id,)
        ).fetchall()

    if not decision:
        console.print(f"[red]找不到 id={decision_id}[/red]")
        raise typer.Exit(1)

    console.print(f"\n[bold]#{decision['id']} {decision['title']}[/bold]  [dim]{decision['created_at']}[/dim]")
    if decision["context"]:
        console.print(f"背景：{decision['context']}")
    if decision["options"]:
        console.print(f"選項：{decision['options']}")
    console.print(f"選擇：[bold]{decision['choice']}[/bold]")
    console.print(f"理由：{decision['reasoning']}")
    console.print(f"信心：{decision['confidence']}/10   風險：{decision['risk']}")
    if decision["tags"]:
        console.print(f"標籤：{decision['tags']}")

    if not reviews:
        console.print("\n[dim]尚無回顧記錄[/dim]")
        return

    console.print("\n[bold cyan]回顧記錄[/bold cyan]")
    for r in reviews:
        console.print(f"\n[dim]{r['reviewed_at']}[/dim]")
        console.print(f"結果：{r['outcome']}")
        console.print(f"滿意度：{r['satisfaction']}/10")
        console.print(f"學到：{r['learned']}")
