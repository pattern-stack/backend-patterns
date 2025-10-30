#!/usr/bin/env python3
"""Interactive demo using API calls instead of direct database access.

This version hits the FastAPI endpoints, so NO model imports are needed!
The server handles all the SQLAlchemy stuff.

Prerequisites:
    - Server must be running: make dev
    - Then run: make demo-api

This demonstrates the architectural difference between:
- Direct DB access (make demo) - requires model imports
- API client approach (make demo-api) - no model imports needed!
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

import httpx
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table

console = Console()
API_BASE = "http://localhost:8000/api"


async def show_pending_transactions():
    """Fetch pending transactions via API."""
    async with httpx.AsyncClient() as client:
        # Use the /pending/ endpoint instead of query parameter
        response = await client.get(f"{API_BASE}/transactions/pending/")

        if response.status_code != 200:
            console.print(f"[red]API Error: {response.status_code}[/red]")
            return []

        transactions = response.json()

        if not transactions:
            console.print("\n[yellow]No pending transactions found[/yellow]")
            return []

        table = Table(title="Pending Transactions via API", show_header=True)
        table.add_column("#", style="cyan", width=3)
        table.add_column("Reference", style="cyan")
        table.add_column("Description", style="white", max_width=30)
        table.add_column("Amount", style="white", justify="right")
        table.add_column("State", style="yellow")

        for idx, txn in enumerate(transactions, 1):
            # Convert amount from string (Decimal serialization) to float for comparison
            amount = float(txn["amount"])
            amount_color = "green" if amount >= 0 else "red"
            table.add_row(
                str(idx),
                txn["reference_number"],
                txn["description"][:30],
                f"[{amount_color}]${amount:,.2f}[/{amount_color}]",
                txn["state"],
            )

        console.print("\n", table)
        return transactions


async def show_categories():
    """Fetch categories via API."""
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{API_BASE}/categories/")

        if response.status_code != 200:
            console.print(f"[red]API Error: {response.status_code}[/red]")
            return []

        categories = response.json()

        # Filter to child categories only
        child_categories = [c for c in categories if c.get("parent_id")]

        if not child_categories:
            console.print("\n[yellow]No categories found[/yellow]")
            return []

        table = Table(title="Available Categories via API", show_header=True)
        table.add_column("#", style="cyan", width=3)
        table.add_column("Name", style="white")
        table.add_column("Type", style="yellow")

        for idx, cat in enumerate(child_categories, 1):
            type_color = {"EXPENSE": "red", "INCOME": "green"}.get(
                cat["category_type"], "white"
            )
            table.add_row(
                str(idx),
                cat["name"],
                f"[{type_color}]{cat['category_type']}[/{type_color}]",
            )

        console.print("\n", table)
        return child_categories


async def assign_category_via_api(transaction_id: str, category_id: str):
    """Assign category via API POST request (categorize endpoint)."""
    async with httpx.AsyncClient() as client:
        # Use the categorize business endpoint
        response = await client.post(
            f"{API_BASE}/transactions/{transaction_id}/categorize",
            json={"subcategory_id": category_id},
        )

        if response.status_code == 200:
            console.print("[green]✅ Category assigned via API![/green]")
            return True
        console.print(f"[red]API Error: {response.status_code}[/red]")
        console.print(response.text)
        return False


async def activate_transaction_via_api(transaction_id: str):
    """Activate transaction via API."""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{API_BASE}/transactions/{transaction_id}/activate"
        )

        if response.status_code == 200:
            console.print("[green]✅ Transaction activated via API![/green]")
            return True
        console.print(f"[red]API Error: {response.status_code}[/red]")
        console.print(response.text)
        return False


async def check_server():
    """Check if API server is running."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get("http://localhost:8000/health", timeout=2.0)
            return response.status_code == 200
    except Exception:
        return False


async def main():
    """Main entry point."""
    console.print("\n" + "=" * 70)
    console.print("[bold cyan]🌐 Finance Tracker API Demo[/bold cyan]")
    console.print("=" * 70)
    console.print(
        "[dim]This demo uses HTTP API calls instead of direct database access.\n"
        "No model imports needed! The server handles everything.[/dim]"
    )
    console.print("=" * 70)

    # Check if server is running
    console.print("\n[cyan]Checking if API server is running...[/cyan]")
    if not await check_server():
        console.print(
            "\n[red]❌ API server is not running![/red]\n"
            "[yellow]Start the server first:[/yellow]\n"
            "  make dev\n"
        )
        return

    console.print("[green]✅ API server is running![/green]")

    while True:
        console.print("\n" + "=" * 70)
        panel = Panel(
            "[bold cyan]API Demo Menu[/bold cyan]\n\n"
            "[white]Choose an option:[/white]\n"
            "1. View pending transactions (GET request)\n"
            "2. Assign category (POST request)\n"
            "3. Activate transaction (POST request)\n"
            "4. Exit",
            title="🌐 API Client",
            border_style="cyan",
        )
        console.print(panel)

        choice = Prompt.ask("Enter your choice", choices=["1", "2", "3", "4"])

        if choice == "1":
            await show_pending_transactions()

        elif choice == "2":
            transactions = await show_pending_transactions()
            if not transactions:
                continue

            txn_idx = int(Prompt.ask("Select transaction number", default="1")) - 1
            if 0 <= txn_idx < len(transactions):
                categories = await show_categories()
                if not categories:
                    continue

                cat_idx = int(Prompt.ask("Select category number", default="1")) - 1
                if 0 <= cat_idx < len(categories):
                    await assign_category_via_api(
                        transactions[txn_idx]["id"], categories[cat_idx]["id"]
                    )

        elif choice == "3":
            transactions = await show_pending_transactions()
            if not transactions:
                continue

            txn_idx = int(Prompt.ask("Select transaction number", default="1")) - 1
            if 0 <= txn_idx < len(transactions):
                await activate_transaction_via_api(transactions[txn_idx]["id"])

        elif choice == "4":
            console.print("\n[cyan]👋 Goodbye![/cyan]\n")
            break


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        console.print("\n\n[yellow]Interrupted by user[/yellow]")
        sys.exit(0)
