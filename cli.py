import click
import asyncio
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from datetime import datetime
from database import DatabaseManager
from service import ServiceManager
from config import RETENTION_HOURS

console = Console()

@click.group()
def cli():
    """SentinelBrief: A Cross-Platform Intelligence Service."""
    pass

@cli.command()
def start():
    """Start the background service."""
    console.print(Panel("[bold green]Starting SentinelBrief Service...[/bold green]", title="Service Manager"))
    service = ServiceManager()
    try:
        asyncio.run(service.start_service())
    except KeyboardInterrupt:
        console.print("[yellow]Service stopped by user.[/yellow]")
    except Exception as e:
         console.print(f"[bold red]Error:[/bold red] {e}")

@cli.command()
def serve():
    """Start the Web Dashboard."""
    import uvicorn
    console.print(Panel("[bold cyan]Starting Web Dashboard...[/bold cyan]", title="Dashboard"))
    console.print("Access at: [link=http://127.0.0.1:8000]http://127.0.0.1:8000[/link]")
    
    # We run the uvicorn server.
    # Note: This blocks, so it runs instead of the background service loop in this process.
    # To run both, user needs two terminals or we use a more complex async setup.
    # For simplicity/robustness, running them separately is often better in this architecture.
    # Fetch port from config
    db_manager = DatabaseManager()
    port = int(db_manager.get_config('dashboard_port', 8000))
    
    try:
        uvicorn.run("dashboard:app", host="0.0.0.0", port=port, reload=True)
    except Exception as e:
        console.print(f"[bold red]Error running dashboard:[/bold red] {e}")

@cli.command()
def purge():
    """
    Stop the service (if running) and clear all data.
    """
    if click.confirm("WARNING: This will delete ALL collected news and reset the sync timestamp. Are you sure?"):
        db_manager = DatabaseManager()
        # In a real daemon scenario, we'd signal the daemon to stop or pause.
        # Here we just clean the DB. The running daemon (if any) will just see empty tables next time.
        # But we must reset the last sync time to NOW so it doesn't re-fetch old stuff.
        # The database.purge_all() does this.
        
        db_manager.purge_all()
        console.print(Panel("[bold red]Database Purged![/bold red]", title="System Maintenance"))
        console.print("The service will now fetch only new items published after this moment.")

@cli.command()
def status():
    """Show service status and database stats."""
    db_manager = DatabaseManager()
    last_sync = db_manager.get_last_sync()
    
    # Simple check if there are items
    # We could add a count method to DB, but get_latest is fine for now
    # Let's add a count query quickly
    with db_manager._get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM feeds")
        count = cursor.fetchone()[0]

    table = Table(title="System Status")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="magenta")

    table.add_row("Database Entries", str(count))
    table.add_row("Last Sync Time", str(last_sync))
    table.add_row("Retention Period", f"{RETENTION_HOURS} hours")
    
    console.print(table)

@cli.command()
def latest():
    """Show the latest news items."""
    db_manager = DatabaseManager()
    items = db_manager.get_latest(limit=10)

    if not items:
        console.print("[yellow]No news items found.[/yellow]")
        return

    table = Table(title="Latest Briefings")
    table.add_column("Time", style="dim", width=20)
    table.add_column("Source", style="cyan", width=20)
    table.add_column("Title", style="bold white")

    for title, link, published, source in items:
        # Check if published is valid datetime string or needs parsing
        # It's stored as string from item.published which comes from feedparser
        # or it might be the fetched_at timestamp if we modified the query.
        # The prompt asked for pubDate > last_sync_time, so we store published date.
        
        table.add_row(published, source, f"[link={link}]{title}[/link]")

    console.print(table)

if __name__ == "__main__":
    cli()
