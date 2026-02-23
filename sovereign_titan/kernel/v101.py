from __future__ import annotations

import logging
import time
from typing import Any, Dict, List, Optional

from sovereign_titan.kernel.v100 import SovereignTitan
from sovereign_titan.security.kernel import SecurityKernel
from sovereign_titan.security.trade import SecureTradeExecutor
from sovereign_titan.security.bridge import SecuredLegacyBridge
from sovereign_titan.legacy_bridge.bridge import LegacyIntegrationBridge
from sovereign_titan.autodidactic.embedded_data import EmbeddedDataLoader


class SovereignTitanV101Unified:
    """
    Sovereign Titan v101 - Unified Autonomous Operating System

    Integrates Cognitive Core, Security Kernel, and Legacy Bridge
    with embedded training data and auto-deployment.
    """

    VERSION = "101.0.0"
    CODENAME = "Unified-Autonomous-SelfDeploying"

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.start_time = time.time()
        self.logger = logging.getLogger("SovereignTitan.v101")
        self._setup_logging()

        self.logger.info(f"Initializing Sovereign Titan v{self.VERSION}")

        # Phase 1: Cognitive Core
        self.cognitive_core = None
        try:
            self.cognitive_core = SovereignTitan(self.config)
            self.logger.info("Cognitive Core initialized")
        except Exception as e:
            self.logger.warning(f"Cognitive Core failed: {e}")

        # Phase 2: Security Kernel
        self.security = None
        try:
            self.security = SecurityKernel(self.config.get("security", {}))
            self.logger.info("Security Kernel initialized")
        except Exception as e:
            self.logger.warning(f"Security Kernel failed: {e}")

        # Phase 3: Legacy Bridge
        self.bridge = None
        self.secured_bridge = None
        try:
            self.bridge = LegacyIntegrationBridge(self.config.get("bridge", {}))
            if self.security:
                self.secured_bridge = SecuredLegacyBridge(self.security, self.bridge)
            self.logger.info("Legacy Bridge initialized")
        except Exception as e:
            self.logger.warning(f"Legacy Bridge failed: {e}")

        # Phase 4: Trade Executor
        self.trade_executor = None
        if self.security:
            try:
                self.trade_executor = SecureTradeExecutor(self.security, self.bridge)
                self.logger.info("Trade Executor initialized")
            except Exception as e:
                self.logger.warning(f"Trade Executor failed: {e}")

        # Phase 5: Load Training Data
        self.autodidactic_loader = None
        if self.cognitive_core and hasattr(self.cognitive_core, 'memory'):
            try:
                self.autodidactic_loader = EmbeddedDataLoader(self.cognitive_core.memory)
                loaded = self.autodidactic_loader.load_embedded_data()
                self.logger.info(f"Loaded {loaded} training examples")
            except Exception as e:
                self.logger.warning(f"Autodidactic loading failed: {e}")

        # State
        self._session = None
        self._authenticated = False

        self.logger.info("Initialization complete")

    def _setup_logging(self):
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
        )

    def authenticate(self, admin_key: str) -> bool:
        """Authenticate as administrator."""
        if not self.security:
            self._authenticated = True
            return True

        self._session = self.security.authenticate({"admin_key": admin_key})
        if self._session:
            self._authenticated = True
            self.logger.info(f"Authenticated as {self._session.role.value}")
            return True
        return False

    def is_authenticated(self) -> bool:
        if not self.security:
            return True
        return self._session is not None and self._session.is_valid

    def process(self, query: str, context: Optional[Dict] = None) -> Dict[str, Any]:
        """Process query through cognitive core."""
        if not self.cognitive_core:
            return {"success": False, "response": "Cognitive core not available."}

        try:
            return self.cognitive_core.process_input(query, context)
        except Exception as e:
            self.logger.error("process() failed: %s", e)
            return {"success": False, "response": f"Error: {e}"}

    def get_metabolic_state(self) -> Dict[str, Any]:
        if self.cognitive_core and hasattr(self.cognitive_core, 'metabolism'):
            return self.cognitive_core.metabolism.get_status()
        return {"energy": 0, "entropy": 0}

    def create_trading_policy(self, name: str, symbols: List[str],
                              max_quantity: float, max_value: float,
                              directions: List[str] = ["buy", "sell"],
                              expires_in_hours: float = 8):
        """Create pre-authorization trading policy."""
        if not self.is_authenticated() or not self.security:
            return None

        constraints = {
            "symbol": symbols,
            "quantity": {"max": max_quantity},
            "side": directions
        }
        if max_value:
            constraints["value"] = {"max": max_value}

        try:
            return self.security.policy_manager.create_policy(
                session=self._session,
                name=name,
                action_type="trade",
                constraints=constraints,
                expires_in=expires_in_hours * 3600
            )
        except Exception as e:
            self.logger.error(f"Policy creation failed: {e}")
            return None

    def execute_trade(self, symbol: str, side: str, quantity: float,
                      price: Optional[float] = None, order_type: str = "market"):
        """Execute trade (pre-authorized or queued)."""
        if not self.is_authenticated():
            return {"success": False, "error": "Not authenticated"}
        if not self.trade_executor:
            return {"success": False, "error": "Trade executor unavailable"}

        return self.trade_executor.execute_trade(
            symbol=symbol, side=side, quantity=quantity,
            price=price, order_type=order_type
        )

    def get_pending_trades(self):
        if not self.trade_executor:
            return []
        return [{"id": t.id, "symbol": t.symbol, "side": t.side,
                 "quantity": t.quantity} for t in self.trade_executor.get_pending_trades()]

    def approve_trade(self, trade_id: str):
        if not self.is_authenticated() or not self.trade_executor:
            return {"success": False}
        return self.trade_executor.approve_trade(trade_id)

    def emergency_stop(self, reason: str = "Manual stop") -> bool:
        """Emergency stop - ALWAYS allowed."""
        self.logger.critical(f"EMERGENCY STOP: {reason}")
        if self.security and self._session:
            self.security.trigger_emergency_stop(self._session, reason)
        if self.bridge:
            self.bridge.emergency_stop()
        return True

    @property
    def is_emergency_stopped(self) -> bool:
        if self.security:
            return self.security.is_emergency_stopped
        return False

    def get_status(self) -> Dict[str, Any]:
        status = {
            "version": self.VERSION,
            "codename": self.CODENAME,
            "uptime": time.time() - self.start_time,
            "authenticated": self._authenticated,
            "emergency_stopped": self.is_emergency_stopped,
            "components": {
                "cognitive_core": self.cognitive_core is not None,
                "security_kernel": self.security is not None,
                "legacy_bridge": self.bridge is not None,
                "trade_executor": self.trade_executor is not None
            }
        }

        if self._session:
            status["session"] = {"role": self._session.role.value, "clearance": int(self._session.clearance)}

        if self.cognitive_core and hasattr(self.cognitive_core, 'metabolism'):
            status["metabolic"] = self.cognitive_core.metabolism.get_status()

        if self.autodidactic_loader:
            status["training"] = self.autodidactic_loader.get_stats()

        return status

    def shutdown(self):
        self.logger.info("Shutting down...")
        if self.security:
            self.security.audit.force_flush()
        if self.bridge:
            self.bridge.shutdown()
        if self.cognitive_core:
            self.cognitive_core.shutdown()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.shutdown()
        return False
