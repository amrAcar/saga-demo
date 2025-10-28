"""Simple in-memory order store for the demo.

This keeps order state separate from the orchestrator and is used by the
`order_service.approve_order` task to update the order status.
"""
from typing import Dict, Any

orders: Dict[str, Dict[str, Any]] = {}


def create_order(order: Dict[str, Any]) -> None:
    """Create a new order record in the in-memory store."""
    orders[order.get("order_id")] = {"order": order, "status": "created"}


def approve_order(order_id: str) -> None:
    rec = orders.get(order_id)
    if rec is not None:
        rec["status"] = "approved"


def get_order(order_id: str):
    return orders.get(order_id)
