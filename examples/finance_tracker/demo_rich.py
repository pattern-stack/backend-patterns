#!/usr/bin/env python
"""Finance Tracker Rich Demo Script.

A comprehensive demonstration of Pattern Stack's capabilities using the finance tracker
example. Shows all 5 pattern types working together with beautiful Rich console output.

This script demonstrates:
1. BasePattern - Foundation for all entities
2. ActorPattern - Household and FinanceUser entities
3. EventPattern - Transaction with state machine
4. CategoricalPattern - Category hierarchy
5. RelationalPattern - UserHousehold and UserAccount relationships

Features:
- Rich console output with colors and tables
- Progress bars for data generation
- Interactive state transitions
- Visual pattern demonstrations
- Comprehensive reporting
"""

import argparse
import asyncio
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

# Add parent directory to path to import pattern_stack
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from rich.console import Console
from rich.panel import Panel
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeElapsedColumn,
)
from rich.status import Status
from rich.table import Table
from rich.tree import Tree
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from examples.finance_tracker.config.settings import settings
from examples.finance_tracker.features.accounts.models import Account
from examples.finance_tracker.features.categories.models import Category
from examples.finance_tracker.features.finance_users.models import FinanceUser
from examples.finance_tracker.features.households.models import Household
from examples.finance_tracker.features.transactions.models import Transaction
from examples.finance_tracker.features.user_accounts.models import UserAccount
from examples.finance_tracker.features.user_households.models import UserHousehold
from pattern_stack.atoms.data.database import Base
from pattern_stack.atoms.shared.events.models import SystemEvent  # noqa: F401

# Rich console instance
console = Console()

# Global session for demo
session: AsyncSession | None = None


class DemoData:
    """Container for demo data references."""

    def __init__(self) -> None:
        self.household: Household | None = None
        self.users: list[FinanceUser] = []
        self.accounts: list[Account] = []
        self.categories: list[Category] = []
        self.transactions: list[Transaction] = []
        self.user_households: list[UserHousehold] = []
        self.user_accounts: list[UserAccount] = []


async def init_database() -> None:
    """Initialize the database schema."""
    console.print("\n[yellow]🔧 Initializing database...[/yellow]")

    engine = create_async_engine(
        settings.DATABASE_URL,
        echo=False,  # Quiet for demo
    )

    async with engine.begin() as conn:
        # Drop and recreate all tables for clean demo
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    await engine.dispose()
    console.print("[green]✅ Database initialized successfully[/green]")


async def create_demo_household() -> Household:
    """Create a demo household."""
    household = Household(
        display_name="The Smith Family",
        profile_data={
            "address": "123 Main St, Anytown, USA",
            "phone": "+1-555-0123",
            "created_reason": "Demo data generation",
        },
    )

    session.add(household)
    await session.flush()
    return household


async def create_demo_users(household: Household) -> list[FinanceUser]:
    """Create demo users for the household."""
    users_data = [
        {
            "first_name": "John",
            "last_name": "Smith",
            "email": "john.smith@example.com",
            "profile_data": {
                "role": "Primary Account Holder",
                "department": "Engineering",
            },
            "preferences": {
                "theme": "dark",
                "currency": "USD",
                "timezone": "America/New_York",
            },
        },
        {
            "first_name": "Jane",
            "last_name": "Smith",
            "email": "jane.smith@example.com",
            "profile_data": {"role": "Financial Manager", "department": "Finance"},
            "preferences": {
                "theme": "light",
                "currency": "USD",
                "timezone": "America/New_York",
            },
        },
        {
            "first_name": "Tim",
            "last_name": "Smith",
            "email": "tim.smith@example.com",
            "profile_data": {"role": "Household Member", "department": "Student"},
            "preferences": {
                "theme": "auto",
                "currency": "USD",
                "timezone": "America/New_York",
            },
        },
    ]

    users = []
    for user_data in users_data:
        user = FinanceUser(**user_data)
        session.add(user)
        users.append(user)

    await session.flush()
    return users


async def create_demo_accounts(household: Household) -> list[Account]:
    """Create demo accounts for the household."""
    accounts_data = [
        {
            "household_id": household.id,
            "display_name": "Smith Family Checking",
            "account_type": "CHECKING",
            "current_balance": Decimal("2500.00"),
            "available_balance": Decimal("2500.00"),
            "status": "active",
            "profile_data": {
                "description": "Main checking account for daily expenses",
                "bank_name": "First National Bank",
            },
        },
        {
            "household_id": household.id,
            "display_name": "Emergency Fund",
            "account_type": "SAVINGS",
            "current_balance": Decimal("10000.00"),
            "available_balance": Decimal("10000.00"),
            "status": "active",
            "profile_data": {
                "description": "Savings account for emergencies",
                "bank_name": "First National Bank",
            },
        },
        {
            "household_id": household.id,
            "display_name": "Smith Family Credit Card",
            "account_type": "CREDIT_CARD",
            "current_balance": Decimal("-750.50"),
            "available_balance": Decimal("4249.50"),
            "status": "active",
            "profile_data": {
                "description": "Primary credit card account",
                "bank_name": "Chase Bank",
                "credit_limit": 5000.00,
            },
        },
        {
            "household_id": household.id,
            "display_name": "Investment Portfolio",
            "account_type": "INVESTMENT",
            "current_balance": Decimal("25000.00"),
            "available_balance": Decimal("25000.00"),
            "status": "active",
            "profile_data": {
                "description": "Long-term investment account",
                "broker": "Vanguard",
            },
        },
    ]

    accounts = []
    for account_data in accounts_data:
        account = Account(**account_data)
        session.add(account)
        accounts.append(account)

    await session.flush()
    return accounts


async def create_demo_categories(household: Household) -> list[Category]:
    """Create hierarchical demo categories."""
    # Parent categories
    parent_categories_data = [
        {
            "household_id": household.id,
            "name": "Food & Dining",
            "description": "All food-related expenses",
            "category_type": "EXPENSE",
            "color": "#FF6B6B",
            "icon": "🍽️",
            "display_order": 1,
        },
        {
            "household_id": household.id,
            "name": "Housing",
            "description": "Home and utilities",
            "category_type": "EXPENSE",
            "color": "#4ECDC4",
            "icon": "🏠",
            "display_order": 2,
        },
        {
            "household_id": household.id,
            "name": "Income",
            "description": "All income sources",
            "category_type": "INCOME",
            "color": "#45B7D1",
            "icon": "💰",
            "display_order": 3,
        },
        {
            "household_id": household.id,
            "name": "Transportation",
            "description": "Vehicle and travel expenses",
            "category_type": "EXPENSE",
            "color": "#96CEB4",
            "icon": "🚗",
            "display_order": 4,
        },
    ]

    parent_categories = []
    for cat_data in parent_categories_data:
        category = Category(**cat_data)
        session.add(category)
        parent_categories.append(category)

    await session.flush()

    # Child categories
    child_categories_data = [
        # Food & Dining children
        {
            "household_id": household.id,
            "parent_id": parent_categories[0].id,
            "name": "Groceries",
            "description": "Grocery store purchases",
            "category_type": "EXPENSE",
            "color": "#FF8E8E",
            "icon": "🛒",
            "display_order": 1,
        },
        {
            "household_id": household.id,
            "parent_id": parent_categories[0].id,
            "name": "Restaurants",
            "description": "Dining out and takeaway",
            "category_type": "EXPENSE",
            "color": "#FFB3B3",
            "icon": "🍴",
            "display_order": 2,
        },
        # Housing children
        {
            "household_id": household.id,
            "parent_id": parent_categories[1].id,
            "name": "Mortgage",
            "description": "Monthly mortgage payment",
            "category_type": "EXPENSE",
            "color": "#6EDBDB",
            "icon": "🏛️",
            "display_order": 1,
        },
        {
            "household_id": household.id,
            "parent_id": parent_categories[1].id,
            "name": "Utilities",
            "description": "Electric, gas, water, internet",
            "category_type": "EXPENSE",
            "color": "#85E3E3",
            "icon": "⚡",
            "display_order": 2,
        },
        # Income children
        {
            "household_id": household.id,
            "parent_id": parent_categories[2].id,
            "name": "Salary",
            "description": "Regular employment income",
            "category_type": "INCOME",
            "color": "#6BC5EA",
            "icon": "💼",
            "display_order": 1,
        },
        {
            "household_id": household.id,
            "parent_id": parent_categories[2].id,
            "name": "Investment Returns",
            "description": "Dividends and capital gains",
            "category_type": "INCOME",
            "color": "#7DD3FF",
            "icon": "📈",
            "display_order": 2,
        },
        # Transportation children
        {
            "household_id": household.id,
            "parent_id": parent_categories[3].id,
            "name": "Gas",
            "description": "Vehicle fuel expenses",
            "category_type": "EXPENSE",
            "color": "#B8E6C1",
            "icon": "⛽",
            "display_order": 1,
        },
    ]

    child_categories = []
    for cat_data in child_categories_data:
        category = Category(**cat_data)
        session.add(category)
        child_categories.append(category)

    await session.flush()
    return parent_categories + child_categories


async def create_demo_transactions(
    accounts: list[Account], categories: list[Category]
) -> list[Transaction]:
    """Create demo transactions across accounts."""
    # Get child categories for assignment
    child_categories = [cat for cat in categories if not cat.is_parent]

    transactions_data = [
        # Checking account transactions
        {
            "account_id": accounts[0].id,  # Primary Checking
            "amount": Decimal("-120.50"),
            "description": "Whole Foods Market - Weekly Groceries",
            "transaction_date": date(2025, 1, 10),
            "subcategory_id": child_categories[0].id,  # Groceries
        },
        {
            "account_id": accounts[0].id,
            "amount": Decimal("-45.75"),
            "description": "Shell Gas Station",
            "transaction_date": date(2025, 1, 12),
            "subcategory_id": child_categories[6].id,  # Gas
        },
        {
            "account_id": accounts[0].id,
            "amount": Decimal("-65.00"),
            "description": "Luigi's Italian Restaurant",
            "transaction_date": date(2025, 1, 13),
            "subcategory_id": child_categories[1].id,  # Restaurants
        },
        {
            "account_id": accounts[0].id,
            "amount": Decimal("3500.00"),
            "description": "Salary Deposit - TechCorp",
            "transaction_date": date(2025, 1, 15),
            "subcategory_id": child_categories[4].id,  # Salary
        },
        {
            "account_id": accounts[0].id,
            "amount": Decimal("-1850.00"),
            "description": "First National Bank - Mortgage",
            "transaction_date": date(2025, 1, 1),
            "subcategory_id": child_categories[2].id,  # Mortgage
        },
        {
            "account_id": accounts[0].id,
            "amount": Decimal("-185.30"),
            "description": "City Electric Company",
            "transaction_date": date(2025, 1, 5),
            "subcategory_id": child_categories[3].id,  # Utilities
        },
        # Credit card transactions
        {
            "account_id": accounts[2].id,  # Credit Card
            "amount": Decimal("-89.99"),
            "description": "Amazon.com Purchase",
            "transaction_date": date(2025, 1, 8),
        },
        {
            "account_id": accounts[2].id,
            "amount": Decimal("-250.00"),
            "description": "Target - Household Items",
            "transaction_date": date(2025, 1, 11),
        },
        {
            "account_id": accounts[2].id,
            "amount": Decimal("-125.51"),
            "description": "Costco Wholesale",
            "transaction_date": date(2025, 1, 14),
            "subcategory_id": child_categories[0].id,  # Groceries
        },
        # Investment account transactions
        {
            "account_id": accounts[3].id,  # Investment
            "amount": Decimal("285.00"),
            "description": "Dividend Payment - VTSAX",
            "transaction_date": date(2025, 1, 10),
            "subcategory_id": child_categories[5].id,  # Investment Returns
        },
        {
            "account_id": accounts[3].id,
            "amount": Decimal("150.00"),
            "description": "Interest Payment - Bond Fund",
            "transaction_date": date(2025, 1, 15),
            "subcategory_id": child_categories[5].id,  # Investment Returns
        },
        # Savings account transactions
        {
            "account_id": accounts[1].id,  # Emergency Savings
            "amount": Decimal("500.00"),
            "description": "Transfer from Checking",
            "transaction_date": date(2025, 1, 15),
        },
    ]

    transactions = []
    for txn_data in transactions_data:
        transaction = Transaction(**txn_data)
        session.add(transaction)
        transactions.append(transaction)

    await session.flush()
    return transactions


async def create_user_household_relationships(
    users: list[FinanceUser], household: Household
) -> list[UserHousehold]:
    """Create user-household relationships with different roles."""
    roles = ["OWNER", "ADMIN", "MEMBER"]
    user_households = []

    for i, user in enumerate(users):
        user_household = UserHousehold(
            user_id=user.id,
            household_id=household.id,
            role=roles[i],
            invited_by=users[0].id if i > 0 else None,  # First user invited others
        )
        session.add(user_household)
        user_households.append(user_household)

    await session.flush()
    return user_households


async def create_user_account_relationships(
    users: list[FinanceUser], accounts: list[Account]
) -> list[UserAccount]:
    """Create user-account relationships with permissions."""
    user_accounts = []

    # John (OWNER) has full access to all accounts
    for account in accounts:
        user_account = UserAccount(
            user_id=users[0].id, account_id=account.id, can_view=True, can_write=True
        )
        session.add(user_account)
        user_accounts.append(user_account)

    # Jane (ADMIN) has view access to all, write access to checking and savings
    for i, account in enumerate(accounts):
        can_write = i < 2  # Only checking and savings
        user_account = UserAccount(
            user_id=users[1].id,
            account_id=account.id,
            can_view=True,
            can_write=can_write,
        )
        session.add(user_account)
        user_accounts.append(user_account)

    # Tim (MEMBER) has view access to checking only
    user_account = UserAccount(
        user_id=users[2].id,
        account_id=accounts[0].id,  # Only checking account
        can_view=True,
        can_write=False,
    )
    session.add(user_account)
    user_accounts.append(user_account)

    await session.flush()
    return user_accounts


async def accept_household_memberships(user_households: list[UserHousehold]) -> None:
    """Accept pending household memberships (state transition demo)."""
    for user_household in user_households:
        if user_household.state == "invited":
            user_household.transition_to("active")

    await session.flush()


async def activate_transactions(transactions: list[Transaction]) -> None:
    """Activate pending transactions (state transition demo)."""
    for transaction in transactions:
        if transaction.is_pending and transaction.subcategory_id:
            transaction.transition_to("active")

    await session.flush()


async def generate_demo_data(seed_data: bool = True) -> DemoData:
    """Generate all demo data with progress tracking."""
    demo_data = DemoData()

    if not seed_data:
        console.print("[yellow]ℹ️  Demo data generation skipped[/yellow]")  # noqa: RUF001
        return demo_data

    with Progress(
        SpinnerColumn(),
        TextColumn("[bold blue]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TimeElapsedColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Generating demo data...", total=8)

        # Create household
        progress.update(task, description="Creating household...")
        demo_data.household = await create_demo_household()
        progress.advance(task)

        # Create users
        progress.update(task, description="Creating users...")
        demo_data.users = await create_demo_users(demo_data.household)
        progress.advance(task)

        # Create accounts
        progress.update(task, description="Creating accounts...")
        demo_data.accounts = await create_demo_accounts(demo_data.household)
        progress.advance(task)

        # Create categories
        progress.update(task, description="Creating categories...")
        demo_data.categories = await create_demo_categories(demo_data.household)
        progress.advance(task)

        # Create transactions
        progress.update(task, description="Creating transactions...")
        demo_data.transactions = await create_demo_transactions(
            demo_data.accounts, demo_data.categories
        )
        progress.advance(task)

        # Create user-household relationships
        progress.update(task, description="Creating user-household relationships...")
        demo_data.user_households = await create_user_household_relationships(
            demo_data.users, demo_data.household
        )
        progress.advance(task)

        # Create user-account relationships
        progress.update(task, description="Creating user-account relationships...")
        demo_data.user_accounts = await create_user_account_relationships(
            demo_data.users, demo_data.accounts
        )
        progress.advance(task)

        # Commit all data
        progress.update(task, description="Committing to database...")
        await session.commit()
        progress.advance(task)

    console.print("[green]✅ Demo data generated successfully[/green]")
    return demo_data


def display_banner() -> None:
    """Display the demo banner."""
    banner = Panel.fit(
        "[bold blue]Finance Tracker Pattern Stack Demo[/bold blue]\n\n"
        "[white]Demonstrating all 5 Pattern Stack patterns:[/white]\n"
        "[cyan]• BasePattern[/cyan] - Foundation for all entities\n"
        "[yellow]• ActorPattern[/yellow] - Households and Users\n"
        "[green]• EventPattern[/green] - Transactions with states\n"
        "[magenta]• CategoricalPattern[/magenta] - Category hierarchy\n"
        "[red]• RelationalPattern[/red] - User relationships\n",
        title="🏦 Pattern Stack Demo",
        border_style="blue",
    )
    console.print(banner)


def display_pattern_overview(demo_data: DemoData) -> None:
    """Display an overview of the patterns in use."""
    console.print("\n[bold cyan]📋 Pattern Usage Overview[/bold cyan]")

    # Create a tree showing pattern hierarchy
    tree = Tree("🧬 [bold]Pattern Stack Framework[/bold]")

    # BasePattern (foundation)
    base_branch = tree.add("🔹 [cyan]BasePattern[/cyan] - Foundation layer")
    base_branch.add("• All entities inherit from BasePattern")
    base_branch.add("• Provides: id, created_at, updated_at, version")
    base_branch.add("• Change tracking and audit trails")

    # ActorPattern (entities)
    actor_branch = tree.add("👥 [yellow]ActorPattern[/yellow] - Entity management")
    actor_branch.add(
        f"• Household: {demo_data.household.reference_number if demo_data.household else 'N/A'}"
    )
    for user in demo_data.users:
        actor_branch.add(f"• FinanceUser: {user.reference_number} ({user.full_name})")
    for account in demo_data.accounts:
        actor_branch.add(
            f"• Account: {account.reference_number} ({account.display_name})"
        )

    # EventPattern (state machines)
    event_branch = tree.add("⚡ [green]EventPattern[/green] - State management")
    pending_txns = len([t for t in demo_data.transactions if t.is_pending])
    active_txns = len([t for t in demo_data.transactions if t.is_active])
    event_branch.add(f"• Transactions: {pending_txns} pending, {active_txns} active")
    invited_members = len(
        [uh for uh in demo_data.user_households if uh.state == "invited"]
    )
    active_members = len(
        [uh for uh in demo_data.user_households if uh.state == "active"]
    )
    event_branch.add(
        f"• User Households: {invited_members} invited, {active_members} active"
    )

    # CategoricalPattern (classification)
    cat_branch = tree.add("📂 [magenta]CategoricalPattern[/magenta] - Classification")
    parent_cats = len([c for c in demo_data.categories if c.is_parent])
    child_cats = len([c for c in demo_data.categories if not c.is_parent])
    cat_branch.add(f"• Categories: {parent_cats} parent, {child_cats} child")

    # RelationalPattern (relationships)
    rel_branch = tree.add("🔗 [red]RelationalPattern[/red] - Relationships")
    rel_branch.add(f"• UserHousehold: {len(demo_data.user_households)} memberships")
    rel_branch.add(f"• UserAccount: {len(demo_data.user_accounts)} access grants")

    console.print(tree)


def display_accounts_summary(demo_data: DemoData) -> None:
    """Display accounts summary table."""
    console.print("\n[bold cyan]💳 Account Summary[/bold cyan]")

    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Reference", style="cyan")
    table.add_column("Name", style="white")
    table.add_column("Type", style="yellow")
    table.add_column("Status", style="green")
    table.add_column("Current Balance", style="white", justify="right")
    table.add_column("Available Balance", style="white", justify="right")

    for account in demo_data.accounts:
        status_color = "green" if account.status == "active" else "red"
        balance_color = "green" if account.current_balance >= 0 else "red"
        available_color = "green" if account.available_balance >= 0 else "red"

        table.add_row(
            account.reference_number,
            account.display_name,
            account.account_type,
            f"[{status_color}]{account.status}[/{status_color}]",
            f"[{balance_color}]${account.current_balance:,.2f}[/{balance_color}]",
            f"[{available_color}]${account.available_balance:,.2f}[/{available_color}]",
        )

    console.print(table)


def display_transactions_summary(demo_data: DemoData) -> None:
    """Display transactions summary."""
    console.print("\n[bold cyan]📊 Transaction Summary[/bold cyan]")

    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Reference", style="cyan")
    table.add_column("Date", style="white")
    table.add_column("Account", style="yellow")
    table.add_column("Description", style="white", max_width=30)
    table.add_column("Amount", style="white", justify="right")
    table.add_column("Category", style="magenta")
    table.add_column("State", style="green")

    # Sort transactions by date
    sorted_transactions = sorted(
        demo_data.transactions, key=lambda t: t.transaction_date, reverse=True
    )

    for txn in sorted_transactions[:15]:  # Show latest 15
        # Find account name
        account = next((a for a in demo_data.accounts if a.id == txn.account_id), None)
        account_name = account.display_name if account else "Unknown"

        # Find category name
        category = (
            next((c for c in demo_data.categories if c.id == txn.subcategory_id), None)
            if txn.subcategory_id
            else None
        )
        category_name = category.name if category else "Uncategorized"

        # Color amount based on positive/negative
        amount_color = "green" if txn.amount >= 0 else "red"

        # Color state
        state_color = "yellow" if txn.is_pending else "green"

        table.add_row(
            txn.reference_number,
            str(txn.transaction_date),
            account_name,
            txn.description[:30] + "..."
            if len(txn.description) > 30
            else txn.description,
            f"[{amount_color}]${txn.amount:,.2f}[/{amount_color}]",
            category_name,
            f"[{state_color}]{txn.state}[/{state_color}]",
        )

    console.print(table)


def display_household_members(demo_data: DemoData) -> None:
    """Display household members with roles."""
    console.print("\n[bold cyan]👥 Household Members[/bold cyan]")

    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("User", style="cyan")
    table.add_column("Name", style="white")
    table.add_column("Email", style="yellow")
    table.add_column("Role", style="magenta")
    table.add_column("Status", style="green")
    table.add_column("Invited By", style="white")

    for uh in demo_data.user_households:
        user = next((u for u in demo_data.users if u.id == uh.user_id), None)
        invited_by_user = (
            next((u for u in demo_data.users if u.id == uh.invited_by), None)
            if uh.invited_by
            else None
        )

        if user:
            role_color = {
                "OWNER": "red",
                "ADMIN": "yellow",
                "MEMBER": "green",
                "VIEWER": "blue",
            }.get(uh.role, "white")
            status_color = "green" if uh.state == "active" else "yellow"

            table.add_row(
                user.reference_number,
                user.full_name,
                user.email,
                f"[{role_color}]{uh.role}[/{role_color}]",
                f"[{status_color}]{uh.state}[/{status_color}]",
                invited_by_user.first_name if invited_by_user else "Self",
            )

    console.print(table)


def display_category_hierarchy(demo_data: DemoData) -> None:
    """Display category hierarchy as a tree."""
    console.print("\n[bold cyan]📂 Category Hierarchy[/bold cyan]")

    tree = Tree("💰 [bold]Finance Categories[/bold]")

    # Group categories by parent
    parent_categories = [c for c in demo_data.categories if c.is_parent]
    child_categories = [c for c in demo_data.categories if not c.is_parent]

    for parent in parent_categories:
        type_color = {"EXPENSE": "red", "INCOME": "green", "TRANSFER": "blue"}.get(
            parent.category_type, "white"
        )
        parent_branch = tree.add(
            f"{parent.icon} [{type_color}]{parent.name}[/{type_color}] ({parent.category_type})"
        )

        # Add children
        children = [c for c in child_categories if c.parent_id == parent.id]
        for child in children:
            parent_branch.add(f"{child.icon} {child.name}")

    console.print(tree)


def display_pattern_statistics(demo_data: DemoData) -> None:
    """Display comprehensive pattern usage statistics."""
    console.print("\n[bold cyan]📈 Pattern Statistics[/bold cyan]")

    # Calculate statistics
    total_entities = (
        1  # household
        + len(demo_data.users)
        + len(demo_data.accounts)
        + len(demo_data.categories)
        + len(demo_data.transactions)
        + len(demo_data.user_households)
        + len(demo_data.user_accounts)
    )

    # Pattern usage
    pattern_stats = Table(show_header=True, header_style="bold magenta")
    pattern_stats.add_column("Pattern", style="cyan")
    pattern_stats.add_column("Entities", style="white", justify="right")
    pattern_stats.add_column("Features", style="yellow")

    pattern_stats.add_row(
        "BasePattern",
        str(total_entities),
        "ID, timestamps, versioning, change tracking",
    )
    pattern_stats.add_row(
        "ActorPattern",
        str(1 + len(demo_data.users) + len(demo_data.accounts)),
        "Reference numbers, profiles, status management",
    )
    pattern_stats.add_row(
        "EventPattern",
        str(len(demo_data.transactions) + len(demo_data.user_households)),
        "State machines, transitions, event emission",
    )
    pattern_stats.add_row(
        "CategoricalPattern",
        str(len(demo_data.categories)),
        "Hierarchy, classification, display ordering",
    )
    pattern_stats.add_row(
        "RelationalPattern",
        str(len(demo_data.user_households) + len(demo_data.user_accounts)),
        "Entity relationships, permissions, lifecycle",
    )

    console.print(pattern_stats)

    # State distribution
    state_stats = Table(show_header=True, header_style="bold magenta")
    state_stats.add_column("Entity Type", style="cyan")
    state_stats.add_column("States", style="white")
    state_stats.add_column("Distribution", style="yellow")

    # Transaction states
    txn_pending = len([t for t in demo_data.transactions if t.is_pending])
    txn_active = len([t for t in demo_data.transactions if t.is_active])
    state_stats.add_row(
        "Transactions",
        "pending → active",
        f"{txn_pending} pending, {txn_active} active",
    )

    # User household states
    uh_invited = len([uh for uh in demo_data.user_households if uh.state == "invited"])
    uh_active = len([uh for uh in demo_data.user_households if uh.state == "active"])
    state_stats.add_row(
        "User Households",
        "invited → active → suspended → removed",
        f"{uh_invited} invited, {uh_active} active",
    )

    console.print(state_stats)


async def demonstrate_state_transitions(demo_data: DemoData) -> None:
    """Demonstrate state transitions with visual feedback."""
    console.print("\n[bold cyan]⚡ State Transition Demonstrations[/bold cyan]")

    with Status("[bold green]Processing state transitions...", console=console):
        # Accept household memberships
        console.print("🏠 Accepting household memberships...")
        await accept_household_memberships(demo_data.user_households)

        # Activate categorized transactions
        console.print("💳 Activating categorized transactions...")
        await activate_transactions(demo_data.transactions)

        await session.commit()

    console.print("[green]✅ State transitions completed[/green]")

    # Show updated states
    console.print("\n[yellow]Updated States:[/yellow]")
    active_members = len(
        [uh for uh in demo_data.user_households if uh.state == "active"]
    )
    active_txns = len([t for t in demo_data.transactions if t.is_active])
    console.print(f"• Active household members: {active_members}")
    console.print(f"• Active transactions: {active_txns}")


async def main() -> None:
    """Main demo function."""
    parser = argparse.ArgumentParser(description="Finance Tracker Pattern Stack Demo")
    parser.add_argument("--seed", action="store_true", help="Generate demo data")
    parser.add_argument(
        "--skip-init", action="store_true", help="Skip database initialization"
    )
    args = parser.parse_args()

    global session

    try:
        # Display banner
        display_banner()

        # Initialize database
        if not args.skip_init:
            await init_database()

        # Create database session
        engine = create_async_engine(settings.DATABASE_URL, echo=False)
        async_session = sessionmaker(
            engine, class_=AsyncSession, expire_on_commit=False
        )
        session = async_session()

        # Generate demo data
        demo_data = await generate_demo_data(args.seed)

        if args.seed:
            # Display pattern overview
            display_pattern_overview(demo_data)

            # Display data summaries
            display_accounts_summary(demo_data)
            display_transactions_summary(demo_data)
            display_household_members(demo_data)
            display_category_hierarchy(demo_data)

            # Demonstrate state transitions
            await demonstrate_state_transitions(demo_data)

            # Display final statistics
            display_pattern_statistics(demo_data)

            # Final summary
            console.print("\n" + "=" * 80)
            console.print(
                Panel.fit(
                    "[bold green]Demo Complete![/bold green]\n\n"
                    f"[white]Generated:[/white]\n"
                    f"• 1 Household ({demo_data.household.reference_number if demo_data.household else 'N/A'})\n"
                    f"• {len(demo_data.users)} Users\n"
                    f"• {len(demo_data.accounts)} Accounts\n"
                    f"• {len(demo_data.categories)} Categories\n"
                    f"• {len(demo_data.transactions)} Transactions\n"
                    f"• {len(demo_data.user_households)} User-Household relationships\n"
                    f"• {len(demo_data.user_accounts)} User-Account relationships\n\n"
                    "[cyan]All 5 Pattern Stack patterns demonstrated successfully![/cyan]",
                    title="🎉 Pattern Stack Demo Results",
                    border_style="green",
                )
            )
        else:
            console.print(
                "\n[yellow]ℹ️  Use --seed flag to generate and display demo data[/yellow]"  # noqa: RUF001
            )

        await session.close()
        await engine.dispose()

    except Exception as e:
        console.print(f"\n[red]❌ Demo failed: {e}[/red]")
        if session:
            await session.close()
        raise


if __name__ == "__main__":
    asyncio.run(main())
