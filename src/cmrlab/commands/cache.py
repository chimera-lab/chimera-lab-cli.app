"""Cache management commands.

Commands for managing repository caches:
- cmr utils cache stats - Display cache statistics
- cmr utils cache invalidate - Invalidate all caches
- cmr utils cache clear - Clear specific cache entries

Note: Cache commands are now part of the utils/ command group.
"""

from pathlib import Path
from typing import Optional

import typer
from rich.table import Table

from cmrlab.core.cache import CacheManager
from cmrlab.utils.console import console

app = typer.Typer(help="Cache management commands")


@app.command()
def stats(
    repo_path: Optional[Path] = typer.Argument(
        None,
        help="Repository path (default: current directory)",
        exists=True,
        file_okay=False,
        dir_okay=True,
        resolve_path=True,
    )
):
    """Display cache statistics.
    
    Shows total caches, valid caches, expired caches, and details about each cache entry
    including size, TTL, and expiration status.
    """
    path = repo_path or Path.cwd()
    cache_manager = CacheManager(path)
    
    stats_data = cache_manager.get_stats()
    
    # Summary table
    console.print(f"\n[bold]Cache Statistics for:[/bold] {path}")
    console.print(f"[cyan]Total caches:[/cyan] {stats_data['total_caches']}")
    console.print(f"[green]Valid caches:[/green] {stats_data['valid_caches']}")
    console.print(f"[yellow]Expired caches:[/yellow] {stats_data['expired_caches']}")
    
    if stats_data["caches"]:
        # Details table
        table = Table(title="Cache Details", show_header=True)
        table.add_column("Key", style="cyan", no_wrap=True)
        table.add_column("Source", style="magenta")
        table.add_column("Size", style="blue", justify="right")
        table.add_column("TTL (s)", style="yellow", justify="right")
        table.add_column("Status", style="green")
        table.add_column("Time Left", style="white")
        
        for cache_info in stats_data["caches"]:
            status = "[green]Valid[/green]" if not cache_info["is_expired"] else "[red]Expired[/red]"
            ttl = str(cache_info["ttl_seconds"]) if cache_info["ttl_seconds"] is not None else "∞"
            time_left = cache_info.get("time_until_expiry", "N/A")
            
            table.add_row(
                cache_info["key"],
                cache_info["source"],
                f"{cache_info['size_bytes']:,}",
                ttl,
                status,
                time_left
            )
        
        console.print("\n")
        console.print(table)
    else:
        console.print("\n[yellow]No caches found[/yellow]")


@app.command()
def invalidate(
    repo_path: Optional[Path] = typer.Argument(
        None,
        help="Repository path (default: current directory)",
        exists=True,
        file_okay=False,
        dir_okay=True,
        resolve_path=True,
    ),
    key: Optional[str] = typer.Option(
        None,
        "--key", "-k",
        help="Specific cache key to invalidate (e.g., 'issues', 'labels', 'milestones')"
    ),
    all_caches: bool = typer.Option(
        False,
        "--all", "-a",
        help="Invalidate all caches"
    )
):
    """Invalidate (delete) cache entries.
    
    Use --key to invalidate a specific cache, or --all to clear all caches.
    Without options, shows available cache keys.
    """
    if not key and not all_caches:
        console.print("[yellow]Specify --key <name> or --all to invalidate caches[/yellow]")
        console.print("\nAvailable cache keys:")
        console.print("  • [cyan]issues[/cyan] - Issue state cache")
        console.print("  • [cyan]labels[/cyan] - Label state cache")
        console.print("  • [cyan]milestones[/cyan] - Milestone state cache")
        console.print("  • [cyan]github_api_*[/cyan] - GitHub API response caches")
        raise typer.Exit(0)
    
    path = repo_path or Path.cwd()
    cache_manager = CacheManager(path)
    
    if all_caches:
        count = cache_manager.invalidate_all()
        console.print(f"[green]:check_mark:[/green] Invalidated [bold]{count}[/bold] cache(s)")
    elif key:
        if cache_manager.invalidate(key):
            console.print(f"[green]:check_mark:[/green] Invalidated cache: [bold]{key}[/bold]")
        else:
            console.print(f"[yellow]:warning:[/yellow] Cache not found: [bold]{key}[/bold]")
            raise typer.Exit(1)


@app.command()
def cleanup(
    repo_path: Optional[Path] = typer.Argument(
        None,
        help="Repository path (default: current directory)",
        exists=True,
        file_okay=False,
        dir_okay=True,
        resolve_path=True,
    )
):
    """Remove expired cache entries.
    
    Scans all caches and deletes those that have exceeded their TTL (time-to-live).
    Valid caches are preserved.
    """
    path = repo_path or Path.cwd()
    cache_manager = CacheManager(path)
    
    count = cache_manager.cleanup_expired()
    
    if count > 0:
        console.print(f"[green]:check_mark:[/green] Cleaned up [bold]{count}[/bold] expired cache(s)")
    else:
        console.print("[cyan]:information:[/cyan] No expired caches found")
