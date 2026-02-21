from __future__ import annotations

import logging
import secrets
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from sovereign_titan.security.types import ClearanceLevel, SecuritySession
from sovereign_titan.security.exceptions import AuthorizationDenied
from sovereign_titan.security.kernel import SecurityKernel
from sovereign_titan.security.decorators import pre_authorized


@dataclass
class TradeRequest:
    """A trade execution request."""
    id: str
    symbol: str
    side: str  # "buy" or "sell"
    quantity: float
    price: Optional[float]  # None for market order
    order_type: str  # "market", "limit", "stop"
    timestamp: float = field(default_factory=time.time)

    # Security metadata
    session_id: Optional[str] = None
    policy_id: Optional[str] = None
    pre_authorized: bool = False

    # Execution status
    status: str = "pending"  # pending, approved, executed, rejected
    executed_at: Optional[float] = None
    execution_result: Optional[Dict] = None


class SecureTradeExecutor:
    """
    Trade Executor with integrated security controls.

    Demonstrates how trading logic integrates with SecurityKernel.
    """

    def __init__(self, security_kernel: SecurityKernel,
                 legacy_bridge: Optional[Any] = None):
        self._security_kernel = security_kernel
        self._legacy_bridge = legacy_bridge
        self.logger = logging.getLogger("TradeExecutor")

        # Pending trades for review
        self._review_queue: Dict[str, TradeRequest] = {}
        self._lock = threading.Lock()

        # Execution history
        self._execution_history: deque = deque(maxlen=1000)

    @pre_authorized("trade")
    def execute_trade(self, symbol: str, side: str, quantity: float,
                     price: Optional[float] = None,
                     order_type: str = "market",
                     **kwargs) -> Dict[str, Any]:
        """
        Execute a trade.

        If pre-authorized: Executes immediately
        If not pre-authorized: Queues for manual review
        """
        session = self._security_kernel.get_current_session()
        pre_authorized_flag = kwargs.get('_pre_authorized', False)
        policy_id = kwargs.get('_policy_id')

        # Create trade request
        trade = TradeRequest(
            id=f"TRD-{int(time.time()*1000)}-{secrets.token_urlsafe(4)}",
            symbol=symbol,
            side=side,
            quantity=quantity,
            price=price,
            order_type=order_type,
            session_id=session.session_id if session else None,
            policy_id=policy_id,
            pre_authorized=pre_authorized_flag
        )

        if pre_authorized_flag:
            # Execute immediately
            return self._execute_trade_internal(trade)
        else:
            # Queue for review
            return self._queue_for_review(trade)

    def _execute_trade_internal(self, trade: TradeRequest) -> Dict[str, Any]:
        """Internal trade execution logic."""
        trade.status = "executing"

        try:
            # If we have a legacy bridge, use it to interact with broker UI
            if self._legacy_bridge:
                result = self._execute_via_legacy_bridge(trade)
            else:
                # Placeholder: Would call actual trading API
                result = self._execute_via_api(trade)

            trade.status = "executed"
            trade.executed_at = time.time()
            trade.execution_result = result

            with self._lock:
                self._execution_history.append(trade)

            self.logger.info(
                f"Trade executed: {trade.id} | {trade.side} {trade.quantity} {trade.symbol}"
            )

            return {
                "success": True,
                "trade_id": trade.id,
                "status": "executed",
                "result": result
            }

        except Exception as e:
            trade.status = "failed"
            trade.execution_result = {"error": str(e)}

            self.logger.error(f"Trade execution failed: {e}")

            return {
                "success": False,
                "trade_id": trade.id,
                "status": "failed",
                "error": str(e)
            }

    def _execute_via_legacy_bridge(self, trade: TradeRequest) -> Dict[str, Any]:
        """Execute trade via Legacy Integration Bridge (for brokers without API)."""
        # Security check: Verify the bridge action is authorized
        session = self._security_kernel.get_current_session()
        if not session:
            raise AuthorizationDenied("No active session for bridge execution")

        # Check pre-authorization for the click action
        click_params = {
            "action": "click",
            "target": f"trade_{trade.side}_{trade.symbol}",
            "context": "trade_execution"
        }

        is_auth, policy_id, reason = self._security_kernel.policy_manager.check_authorization(
            "click", click_params
        )

        if not is_auth and not trade.pre_authorized:
            raise AuthorizationDenied(f"Bridge click not pre-authorized: {reason}")

        # Execute via bridge
        # bridge.locate_and_click(f"order_entry_{trade.side}.png")
        # bridge.safe_keyboard_input(str(trade.quantity))
        # ...

        return {
            "method": "legacy_bridge",
            "clicks_performed": 3,
            "fields_filled": 2
        }

    def _execute_via_api(self, trade: TradeRequest) -> Dict[str, Any]:
        """Execute trade via direct API (placeholder)."""
        # Placeholder for actual API call
        return {
            "method": "api",
            "order_id": f"ORD-{secrets.token_urlsafe(8)}",
            "filled_quantity": trade.quantity,
            "avg_price": trade.price or 100.0
        }

    def _queue_for_review(self, trade: TradeRequest) -> Dict[str, Any]:
        """Queue trade for manual review."""
        trade.status = "pending_review"

        with self._lock:
            self._review_queue[trade.id] = trade

        self._security_kernel.audit.log(
            action_type="trade_queued",
            actor_id=self._security_kernel.get_current_session().actor_id if self._security_kernel.get_current_session() else "system",
            actor_role="system",
            clearance_level=0,
            action_details={
                "trade_id": trade.id,
                "symbol": trade.symbol,
                "side": trade.side,
                "quantity": trade.quantity
            },
            result="queued",
            reason="No matching pre-authorization policy"
        )

        self.logger.info(f"Trade queued for review: {trade.id}")

        return {
            "success": True,
            "trade_id": trade.id,
            "status": "pending_review",
            "message": "Trade requires manual approval"
        }

    def approve_trade(self, trade_id: str) -> Dict[str, Any]:
        """Manually approve a queued trade."""
        session = self._security_kernel.get_current_session()
        if not session or session.clearance < ClearanceLevel.OPERATOR:
            raise AuthorizationDenied("OPERATOR clearance required to approve trades")

        with self._lock:
            if trade_id not in self._review_queue:
                return {"success": False, "error": "Trade not found in review queue"}

            trade = self._review_queue.pop(trade_id)

        trade.status = "approved"
        return self._execute_trade_internal(trade)

    def reject_trade(self, trade_id: str, reason: str = "") -> Dict[str, Any]:
        """Reject a queued trade."""
        session = self._security_kernel.get_current_session()
        if not session or session.clearance < ClearanceLevel.OPERATOR:
            raise AuthorizationDenied("OPERATOR clearance required to reject trades")

        with self._lock:
            if trade_id not in self._review_queue:
                return {"success": False, "error": "Trade not found in review queue"}

            trade = self._review_queue.pop(trade_id)

        trade.status = "rejected"

        self._security_kernel.audit.log(
            action_type="trade_rejected",
            actor_id=session.actor_id,
            actor_role=session.role.value,
            clearance_level=session.clearance,
            action_details={"trade_id": trade_id, "reason": reason},
            result="rejected"
        )

        return {"success": True, "trade_id": trade_id, "status": "rejected"}

    def get_pending_trades(self) -> List[TradeRequest]:
        """Get trades pending review."""
        with self._lock:
            return list(self._review_queue.values())

    def get_execution_history(self, limit: int = 100) -> List[TradeRequest]:
        """Get recent execution history."""
        with self._lock:
            return list(self._execution_history)[-limit:]
