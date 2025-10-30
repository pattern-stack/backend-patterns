#!/usr/bin/env python3
"""Interactive demo script for testing Finance Tracker with live event tracking.

This script demonstrates:
- Querying transactions via the service layer
- Performing state transitions
- Viewing events in real-time
- Change tracking and field updates

Usage:
    python scripts/interactive_demo.py
"""

import asyncio
import sys
from pathlib import Path

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from examples.finance_tracker.config.settings import settings

# Import from centralized features module - this ensures all models are registered
# with SQLAlchemy, preventing foreign key resolution errors
from examples.finance_tracker.features import Category, Transaction
from pattern_stack.atoms.shared.events.models import SystemEvent

console = Console()


async def show_pending_transactions(session: AsyncSession) -> list[Transaction]:
    """Show all pending transactions."""
    result = await session.execute(
        select(Transaction)
        .where(Transaction.state == "pending")
        .order_by(Transaction.transaction_date.desc())
    )
    transactions = list(result.scalars().all())

    if not transactions:
        console.print("\n[yellow]No pending transactions found[/yellow]")
        return []

    table = Table(title="Pending Transactions", show_header=True)
    table.add_column("#", style="cyan", width=3)
    table.add_column("Reference", style="cyan")
    table.add_column("Date", style="white")
    table.add_column("Description", style="white", max_width=30)
    table.add_column("Amount", style="white", justify="right")
    table.add_column("Category", style="magenta")
    table.add_column("State", style="yellow")

    for idx, txn in enumerate(transactions, 1):
        # Get category name if assigned
        category_name = "Uncategorized"
        if txn.subcategory_id:
            result = await session.execute(
                select(Category).where(Category.id == txn.subcategory_id)
            )
            category = result.scalar_one_or_none()
            if category:
                category_name = category.name

        amount_color = "green" if txn.amount >= 0 else "red"

        table.add_row(
            str(idx),
            txn.reference_number,
            str(txn.transaction_date),
            txn.description[:30] + "..."
            if len(txn.description) > 30
            else txn.description,
            f"[{amount_color}]${txn.amount:,.2f}[/{amount_color}]",
            category_name,
            txn.state,
        )

    console.print("\n", table)
    return transactions


async def show_available_categories(session: AsyncSession) -> list[Category]:
    """Show available child categories for assignment."""
    result = await session.execute(
        select(Category)
        .where(Category.parent_id.isnot(None))
        .order_by(Category.display_order)
    )
    categories = list(result.scalars().all())

    if not categories:
        console.print("\n[yellow]No categories found[/yellow]")
        return []

    table = Table(title="Available Categories", show_header=True)
    table.add_column("#", style="cyan", width=3)
    table.add_column("Icon", width=4)
    table.add_column("Name", style="white")
    table.add_column("Type", style="yellow")
    table.add_column("Description", style="dim")

    for idx, cat in enumerate(categories, 1):
        type_color = {"EXPENSE": "red", "INCOME": "green", "TRANSFER": "blue"}.get(
            cat.category_type, "white"
        )

        table.add_row(
            str(idx),
            cat.icon or "",
            cat.name,
            f"[{type_color}]{cat.category_type}[/{type_color}]",
            cat.description or "",
        )

    console.print("\n", table)
    return categories


async def show_events_for_transaction(session: AsyncSession, transaction_id: str):
    """Show all events for a specific transaction."""
    result = await session.execute(
        select(SystemEvent)
        .where(SystemEvent.entity_id == transaction_id)
        .order_by(SystemEvent.timestamp)
    )
    events = list(result.scalars().all())

    if not events:
        console.print("\n[yellow]No events found for this transaction[/yellow]")
        return

    table = Table(title=f"Events for Transaction {transaction_id}", show_header=True)
    table.add_column("Time", style="cyan")
    table.add_column("Category", style="yellow")
    table.add_column("Event Type", style="white")
    table.add_column("State Change", style="magenta")
    table.add_column("Field Changed", style="blue")

    for event in events:
        time_str = event.timestamp.strftime("%H:%M:%S")

        state_change = ""
        if event.state_from and event.state_to:
            state_change = f"{event.state_from} → {event.state_to}"

        field_change = event.field_name or ""

        category_color = {
            "state": "green",
            "change": "yellow",
            "business": "blue",
        }.get(event.event_category, "white")

        table.add_row(
            time_str,
            f"[{category_color}]{event.event_category}[/{category_color}]",
            event.event_type,
            state_change,
            field_change,
        )

    console.print("\n", table)

    # Show metadata for latest event
    if events:
        latest = events[-1]
        if latest.event_metadata:
            console.print(
                f"\n[dim]Latest Event Metadata: {latest.event_metadata}[/dim]"
            )


async def assign_category_to_transaction(
    session: AsyncSession, transaction: Transaction, category: Category
):
    """Assign a category to a transaction and track the change."""
    console.print(
        f"\n[cyan]Assigning category '[bold]{category.name}[/bold]' to transaction...[/cyan]"
    )

    old_category_id = transaction.subcategory_id
    transaction.subcategory_id = category.id

    await session.commit()
    await session.refresh(transaction)

    console.print(
        f"[green]✅ Category assigned: {old_category_id or 'None'} → {category.id}[/green]"
    )

    # Wait for event persistence
    await asyncio.sleep(2)


async def activate_transaction(session: AsyncSession, transaction: Transaction):
    """Activate a transaction with state transition."""
    if not transaction.subcategory_id:
        console.print("\n[red]❌ Cannot activate: No category assigned[/red]")
        return False

    if transaction.is_active:
        console.print("\n[yellow]Transaction is already active[/yellow]")
        return False

    console.print(
        f"\n[cyan]Transitioning transaction from '{transaction.state}' to 'active'...[/cyan]"
    )

    old_state = transaction.state
    transaction.transition_to("active")

    await session.commit()
    await session.refresh(transaction)

    console.print(
        f"[green]✅ State transition complete: {old_state} → {transaction.state}[/green]"
    )

    # Wait for event persistence
    console.print("[dim]Waiting for event persistence (2 seconds)...[/dim]")
    await asyncio.sleep(2)

    return True


async def show_all_events_summary(session: AsyncSession):
    """Show summary of all events in the system."""
    result = await session.execute(
        select(SystemEvent).order_by(SystemEvent.timestamp.desc()).limit(20)
    )
    events = list(result.scalars().all())

    if not events:
        console.print("\n[yellow]No events found in system[/yellow]")
        return

    table = Table(title="Recent System Events (Last 20)", show_header=True)
    table.add_column("Time", style="cyan")
    table.add_column("Category", style="yellow")
    table.add_column("Entity", style="blue")
    table.add_column("Event Type", style="white")
    table.add_column("State", style="magenta")

    for event in events:
        time_str = event.timestamp.strftime("%m-%d %H:%M:%S")

        state_info = ""
        if event.state_from and event.state_to:
            state_info = f"{event.state_from}→{event.state_to}"

        category_color = {
            "state": "green",
            "change": "yellow",
            "business": "blue",
        }.get(event.event_category, "white")

        entity_ref = (
            event.event_metadata.get("reference_number") if event.event_metadata else ""
        )

        table.add_row(
            time_str,
            f"[{category_color}]{event.event_category}[/{category_color}]",
            entity_ref or event.entity_type,
            event.event_type,
            state_info,
        )

    console.print("\n", table)

    # Summary stats
    result = await session.execute(
        select(SystemEvent.event_category, SystemEvent.event_type).distinct()
    )
    unique_events = result.all()

    console.print(f"\n[dim]Total events in system: {len(events)}[/dim]")
    console.print(f"[dim]Unique event types: {len(unique_events)}[/dim]")


async def main_menu(session: AsyncSession):
    """Display main menu and handle user interaction."""
    while True:
        console.print("\n" + "=" * 70)
        panel = Panel(
            "[bold cyan]Finance Tracker Interactive Demo[/bold cyan]\n\n"
            "[white]Choose an option:[/white]\n"
            "1. View pending transactions\n"
            "2. Assign category to transaction\n"
            "3. Activate transaction (state transition)\n"
            "4. View events for transaction\n"
            "5. View all recent events\n"
            "6. Exit",
            title="🏦 Main Menu",
            border_style="cyan",
        )
        console.print(panel)

        choice = Prompt.ask("Enter your choice", choices=["1", "2", "3", "4", "5", "6"])

        if choice == "1":
            await show_pending_transactions(session)

        elif choice == "2":
            transactions = await show_pending_transactions(session)
            if not transactions:
                continue

            txn_idx = Prompt.ask("Select transaction number", default="1")
            try:
                txn_idx = int(txn_idx) - 1
                if 0 <= txn_idx < len(transactions):
                    transaction = transactions[txn_idx]

                    categories = await show_available_categories(session)
                    if not categories:
                        continue

                    cat_idx = Prompt.ask("Select category number", default="1")
                    cat_idx = int(cat_idx) - 1
                    if 0 <= cat_idx < len(categories):
                        category = categories[cat_idx]
                        await assign_category_to_transaction(
                            session, transaction, category
                        )

                        # Show the change event
                        await show_events_for_transaction(session, str(transaction.id))
                else:
                    console.print("[red]Invalid transaction number[/red]")
            except ValueError:
                console.print("[red]Invalid input[/red]")

        elif choice == "3":
            transactions = await show_pending_transactions(session)
            if not transactions:
                continue

            txn_idx = Prompt.ask("Select transaction number to activate", default="1")
            try:
                txn_idx = int(txn_idx) - 1
                if 0 <= txn_idx < len(transactions):
                    transaction = transactions[txn_idx]
                    success = await activate_transaction(session, transaction)

                    if success:
                        # Show the state transition event
                        await show_events_for_transaction(session, str(transaction.id))
                else:
                    console.print("[red]Invalid transaction number[/red]")
            except ValueError:
                console.print("[red]Invalid input[/red]")

        elif choice == "4":
            transactions = await show_pending_transactions(session)
            if not transactions:
                # Try showing all transactions
                result = await session.execute(
                    select(Transaction)
                    .order_by(Transaction.transaction_date.desc())
                    .limit(10)
                )
                transactions = list(result.scalars().all())

                if transactions:
                    console.print(
                        "\n[yellow]Showing all recent transactions instead:[/yellow]"
                    )
                    for idx, txn in enumerate(transactions, 1):
                        console.print(
                            f"{idx}. {txn.reference_number} - {txn.description[:40]} - {txn.state}"
                        )
                else:
                    continue

            txn_idx = Prompt.ask("Select transaction number", default="1")
            try:
                txn_idx = int(txn_idx) - 1
                if 0 <= txn_idx < len(transactions):
                    transaction = transactions[txn_idx]
                    await show_events_for_transaction(session, str(transaction.id))
                else:
                    console.print("[red]Invalid transaction number[/red]")
            except ValueError:
                console.print("[red]Invalid input[/red]")

        elif choice == "5":
            await show_all_events_summary(session)

        elif choice == "6":
            console.print("\n[cyan]👋 Goodbye![/cyan]\n")
            break


async def main():
    """Main entry point."""
    console.print("\n" + "=" * 70)
    console.print("[bold cyan]🏦 Finance Tracker Interactive Demo[/bold cyan]")
    console.print("=" * 70)
    console.print(f"📊 Database: {settings.DATABASE_URL.split('@')[-1]}")
    console.print(
        "\n[dim]This demo allows you to interact with transactions and observe "
        "event tracking in real-time. All changes are persisted to the database.[/dim]"
    )
    console.print("=" * 70)

    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    try:
        async with async_session() as session:
            await main_menu(session)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        console.print("\n\n[yellow]Interrupted by user[/yellow]")
        sys.exit(0)
