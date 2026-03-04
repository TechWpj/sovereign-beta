"""Encrypted Traffic Analyzer.

Analyzes TLS/SSL traffic patterns WITHOUT decryption — certificate validation,
encryption ratios per process, expired/self-signed cert detection, entropy
analysis for encrypted vs cleartext classification.
"""
from __future__ import annotations

import hashlib
import logging
import math
import socket
import ssl
import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

logger = logging.getLogger("EncryptedTraffic")

# Ports that typically carry TLS/SSL traffic
TLS_PORTS = frozenset({443, 465, 587, 636, 853, 993, 995, 8443, 9443})

# Ports that typically carry cleartext
CLEARTEXT_PORTS = frozenset({20, 21, 23, 25, 80, 110, 119, 143, 161, 514})

# Sensitive ports where cleartext is a risk flag
SENSITIVE_CLEARTEXT_PORTS = frozenset({21, 23, 25, 110, 143})


@dataclass
class CertificateInfo:
    """Information about a TLS certificate."""
    host: str
    port: int
    subject: Dict[str, str] = field(default_factory=dict)
    issuer: Dict[str, str] = field(default_factory=dict)
    serial_number: str = ""
    not_before: str = ""
    not_after: str = ""
    san: List[str] = field(default_factory=list)
    version: int = 0
    is_expired: bool = False
    is_self_signed: bool = False
    days_until_expiry: int = 0
    fingerprint_sha256: str = ""
    error: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "host": self.host,
            "port": self.port,
            "subject": self.subject,
            "issuer": self.issuer,
            "serial_number": self.serial_number,
            "not_before": self.not_before,
            "not_after": self.not_after,
            "san": self.san,
            "version": self.version,
            "is_expired": self.is_expired,
            "is_self_signed": self.is_self_signed,
            "days_until_expiry": self.days_until_expiry,
            "fingerprint_sha256": self.fingerprint_sha256,
            "error": self.error,
        }


@dataclass
class EncryptionProfile:
    """Encryption profile for a single process."""
    process_name: str
    total_connections: int = 0
    encrypted_connections: int = 0
    cleartext_connections: int = 0
    encryption_ratio: float = 0.0
    cleartext_on_sensitive: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "process_name": self.process_name,
            "total_connections": self.total_connections,
            "encrypted_connections": self.encrypted_connections,
            "cleartext_connections": self.cleartext_connections,
            "encryption_ratio": round(self.encryption_ratio, 3),
            "cleartext_on_sensitive": self.cleartext_on_sensitive,
        }


@dataclass
class EncryptedTrafficReport:
    """Full encrypted traffic analysis report."""
    timestamp: float
    total_connections: int
    encrypted_count: int
    cleartext_count: int
    encryption_ratio: float
    process_profiles: List[EncryptionProfile]
    cert_issues: List[Dict[str, Any]]
    risk_flags: List[Dict[str, str]]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "total_connections": self.total_connections,
            "encrypted_count": self.encrypted_count,
            "cleartext_count": self.cleartext_count,
            "encryption_ratio": round(self.encryption_ratio, 3),
            "process_profiles": [p.to_dict() for p in self.process_profiles],
            "cert_issues": self.cert_issues,
            "risk_flags": self.risk_flags,
        }

    def summary(self) -> str:
        lines = [
            f"Encrypted Traffic Report @ {time.strftime('%H:%M:%S', time.localtime(self.timestamp))}",
            f"  Total: {self.total_connections} connections",
            f"  Encrypted: {self.encrypted_count} ({self.encryption_ratio:.0%})",
            f"  Cleartext: {self.cleartext_count}",
        ]
        if self.cert_issues:
            lines.append(f"  Certificate Issues: {len(self.cert_issues)}")
            for issue in self.cert_issues[:5]:
                lines.append(f"    - {issue.get('host', '?')}:{issue.get('port', '?')}: {issue.get('error', issue.get('issue', ''))}")
        if self.risk_flags:
            lines.append(f"  Risk Flags: {len(self.risk_flags)}")
            for rf in self.risk_flags[:5]:
                lines.append(f"    - [{rf['severity']}] {rf['description']}")
        return "\n".join(lines)


class EncryptedTrafficAnalyzer:
    """Analyze encrypted vs cleartext traffic patterns."""

    def __init__(self, cert_check_timeout: int = 5, cert_cache_ttl: int = 3600):
        self._cert_cache: Dict[str, CertificateInfo] = {}
        self._cert_cache_times: Dict[str, float] = {}
        self._cert_check_timeout: int = cert_check_timeout
        self._cert_cache_ttl: int = cert_cache_ttl

    def analyze(self, connections: list) -> EncryptedTrafficReport:
        """Analyze a list of ConnectionInfo objects for encryption patterns.

        Args:
            connections: List of ConnectionInfo objects (from NetworkMonitor).
        """
        now = time.time()
        process_map: Dict[str, EncryptionProfile] = {}
        cert_issues: List[Dict[str, Any]] = []
        risk_flags: List[Dict[str, str]] = []

        encrypted_count = 0
        cleartext_count = 0

        for conn in connections:
            # Skip listening sockets
            status = getattr(conn, "status", "")
            if status == "LISTEN":
                continue

            proc_name = getattr(conn, "process_name", "unknown")
            remote_port = getattr(conn, "remote_port", 0)
            remote_addr = getattr(conn, "remote_addr", "")
            is_encrypted = getattr(conn, "is_encrypted", False)

            # Build process profile
            if proc_name not in process_map:
                process_map[proc_name] = EncryptionProfile(process_name=proc_name)
            profile = process_map[proc_name]
            profile.total_connections += 1

            if is_encrypted or remote_port in TLS_PORTS:
                encrypted_count += 1
                profile.encrypted_connections += 1
            else:
                cleartext_count += 1
                profile.cleartext_connections += 1

                # Flag cleartext on sensitive ports
                if remote_port in SENSITIVE_CLEARTEXT_PORTS:
                    profile.cleartext_on_sensitive.append({
                        "remote_addr": remote_addr,
                        "remote_port": remote_port,
                    })
                    risk_flags.append({
                        "severity": "high",
                        "description": (
                            f"{proc_name} using cleartext on port {remote_port} "
                            f"to {remote_addr}"
                        ),
                    })

            # Compute ratio per process
            if profile.total_connections > 0:
                profile.encryption_ratio = (
                    profile.encrypted_connections / profile.total_connections
                )

        total = encrypted_count + cleartext_count
        ratio = encrypted_count / total if total > 0 else 0.0

        return EncryptedTrafficReport(
            timestamp=now,
            total_connections=total,
            encrypted_count=encrypted_count,
            cleartext_count=cleartext_count,
            encryption_ratio=ratio,
            process_profiles=list(process_map.values()),
            cert_issues=cert_issues,
            risk_flags=risk_flags,
        )

    def validate_certificate(self, host: str, port: int = 443) -> CertificateInfo:
        """Validate a TLS certificate for a host:port."""
        cache_key = f"{host}:{port}"
        now = time.time()

        # Check cache
        if cache_key in self._cert_cache:
            cache_time = self._cert_cache_times.get(cache_key, 0)
            if now - cache_time < self._cert_cache_ttl:
                return self._cert_cache[cache_key]

        info = CertificateInfo(host=host, port=port)

        try:
            ctx = ssl.create_default_context()
            with socket.create_connection(
                (host, port), timeout=self._cert_check_timeout
            ) as sock:
                with ctx.wrap_socket(sock, server_hostname=host) as ssock:
                    cert = ssock.getpeercert()
                    der_cert = ssock.getpeercert(binary_form=True)

                    if cert:
                        # Parse subject
                        for rdn in cert.get("subject", ()):
                            for attr_type, attr_value in rdn:
                                info.subject[attr_type] = attr_value

                        # Parse issuer
                        for rdn in cert.get("issuer", ()):
                            for attr_type, attr_value in rdn:
                                info.issuer[attr_type] = attr_value

                        info.serial_number = str(cert.get("serialNumber", ""))
                        info.not_before = cert.get("notBefore", "")
                        info.not_after = cert.get("notAfter", "")
                        info.version = cert.get("version", 0)

                        # SANs
                        san_entries = cert.get("subjectAltName", ())
                        info.san = [val for _, val in san_entries]

                        # Check self-signed
                        subject_cn = info.subject.get("commonName", "")
                        issuer_cn = info.issuer.get("commonName", "")
                        issuer_org = info.issuer.get("organizationName", "")
                        if subject_cn == issuer_cn and not issuer_org:
                            info.is_self_signed = True

                        # Check expiry
                        if info.not_after:
                            try:
                                from datetime import datetime
                                expiry = ssl.cert_time_to_seconds(info.not_after)
                                info.days_until_expiry = int(
                                    (expiry - now) / 86400
                                )
                                info.is_expired = info.days_until_expiry < 0
                            except Exception:
                                pass

                    # SHA-256 fingerprint
                    if der_cert:
                        info.fingerprint_sha256 = hashlib.sha256(
                            der_cert
                        ).hexdigest()

        except ssl.SSLCertVerificationError as exc:
            info.error = f"Certificate verification failed: {exc}"
            info.is_self_signed = "self-signed" in str(exc).lower() or "self signed" in str(exc).lower()
        except ssl.SSLError as exc:
            info.error = f"SSL error: {exc}"
        except socket.timeout:
            info.error = "Connection timed out"
        except ConnectionRefusedError:
            info.error = "Connection refused"
        except OSError as exc:
            info.error = f"Connection error: {exc}"

        # Cache result
        self._cert_cache[cache_key] = info
        self._cert_cache_times[cache_key] = now
        return info

    @staticmethod
    def compute_entropy(data: bytes) -> float:
        """Compute Shannon entropy of a byte sequence.

        Returns a value between 0.0 (no randomness) and 8.0 (max entropy).
        Encrypted data typically has entropy > 7.5.
        """
        if not data:
            return 0.0

        freq: Dict[int, int] = defaultdict(int)
        for byte in data:
            freq[byte] += 1

        length = len(data)
        entropy = 0.0
        for count in freq.values():
            if count > 0:
                p = count / length
                entropy -= p * math.log2(p)

        return entropy

    def get_cert_risk_score(self, cert: CertificateInfo) -> float:
        """Score certificate risk from 0.0 (safe) to 1.0 (dangerous)."""
        if cert.error and not cert.is_expired and not cert.is_self_signed:
            return 0.5  # Connection error, uncertain
        score = 0.0
        if cert.is_expired:
            score = max(score, 0.8)
        if cert.is_self_signed:
            score = max(score, 0.7)
        if cert.days_until_expiry > 0 and cert.days_until_expiry < 30:
            score = max(score, 0.4)
        return score
