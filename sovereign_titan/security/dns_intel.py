"""DNS Intelligence & Threat Detection.

Passive DNS monitoring via Windows DNS cache, malicious domain detection,
DNS tunneling detection, DoH bypass detection, and domain age checking.
"""
from __future__ import annotations

import logging
import re
import subprocess
import time
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

logger = logging.getLogger("DNSIntel")

# Known DoH provider IPs
DOH_PROVIDER_IPS: Set[str] = {
    "1.1.1.1", "1.0.0.1",          # Cloudflare
    "8.8.8.8", "8.8.4.4",          # Google
    "9.9.9.9", "149.112.112.112",  # Quad9
    "208.67.222.222", "208.67.220.220",  # OpenDNS
    "94.140.14.14", "94.140.15.15",      # AdGuard
}

# Built-in threat domain patterns (user can extend via file)
_BUILTIN_THREAT_DOMAINS: Set[str] = {
    "malware-traffic-analysis.net",
    "cryptomining-pool.example",
    "c2-server.example",
    "phishing-kit.example",
    "ransomware-drop.example",
}

# Suspicious TLDs often used in phishing
SUSPICIOUS_TLDS: Set[str] = {
    ".tk", ".ml", ".ga", ".cf", ".gq",
    ".top", ".xyz", ".buzz", ".work", ".click",
}


@dataclass
class DNSRecord:
    """A parsed DNS cache entry."""
    domain: str
    record_type: str  # A, AAAA, CNAME, etc.
    ttl: int
    data: str  # IP address or CNAME target
    section: str  # "Answer" or "Additional"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "domain": self.domain,
            "record_type": self.record_type,
            "ttl": self.ttl,
            "data": self.data,
            "section": self.section,
        }


@dataclass
class ThreatIndicator:
    """A detected threat from DNS analysis."""
    domain: str
    threat_type: str  # "known_malicious", "tunneling", "doh_bypass", "suspicious_tld", "dga"
    confidence: float  # 0.0 to 1.0
    description: str
    evidence: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "domain": self.domain,
            "threat_type": self.threat_type,
            "confidence": round(self.confidence, 3),
            "description": self.description,
            "evidence": self.evidence,
        }


@dataclass
class DNSReport:
    """Full DNS intelligence report."""
    timestamp: float
    total_records: int
    unique_domains: int
    threats: List[ThreatIndicator]
    doh_detected: bool
    tunneling_suspects: List[str]
    top_queried: List[Dict[str, Any]]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "total_records": self.total_records,
            "unique_domains": self.unique_domains,
            "threats": [t.to_dict() for t in self.threats],
            "doh_detected": self.doh_detected,
            "tunneling_suspects": self.tunneling_suspects,
            "top_queried": self.top_queried,
        }

    def summary(self) -> str:
        lines = [
            f"DNS Intelligence Report @ {time.strftime('%H:%M:%S', time.localtime(self.timestamp))}",
            f"  Records: {self.total_records}, Unique Domains: {self.unique_domains}",
        ]
        if self.threats:
            lines.append(f"  Threats Detected: {len(self.threats)}")
            for t in self.threats[:5]:
                lines.append(f"    - [{t.threat_type}] {t.domain} (confidence: {t.confidence:.0%})")
        else:
            lines.append("  No threats detected")
        if self.doh_detected:
            lines.append("  WARNING: DNS-over-HTTPS bypass detected")
        if self.tunneling_suspects:
            lines.append(f"  Tunneling Suspects: {', '.join(self.tunneling_suspects[:3])}")
        return "\n".join(lines)


# Known-good parent domains whose subdomains legitimately have long labels
# (e.g., Amazon Minerva device IDs are 64-char SHA-256 hashes under a2z.com).
# Domains ending with these parents skip tunneling and DGA heuristics.
_KNOWN_GOOD_PARENTS: Set[str] = {
    "a2z.com",
    "amazonaws.com",
    "amazon.com",
    "windows.com",
    "microsoft.com",
    "microsoftonline.com",
    "apple.com",
    "icloud.com",
    "google.com",
    "googleapis.com",
    "gstatic.com",
    "cloudfront.net",
    "akamaiedge.net",
    "akadns.net",
    "azureedge.net",
    "trafficmanager.net",
    "office.com",
    "office365.com",
    "live.com",
    "outlook.com",
    "xboxlive.com",
    "xbox.com",
    "skype.com",
    "msn.com",
    "bing.com",
    "windowsupdate.com",
    "digicert.com",
}


class DNSIntelligenceEngine:
    """DNS intelligence and threat detection engine."""

    def __init__(self, threat_feed_path: Optional[str] = None):
        self._threat_domains: Set[str] = set(_BUILTIN_THREAT_DOMAINS)
        self._query_history: Dict[str, List[float]] = defaultdict(list)
        self._threat_feed_path = threat_feed_path
        self._reported_threats: Dict[str, float] = {}

        # Load user-provided threat feed
        if threat_feed_path:
            self._load_threat_feed(threat_feed_path)

    def dump_dns_cache(self) -> List[DNSRecord]:
        """Dump Windows DNS cache via ipconfig /displaydns."""
        try:
            result = subprocess.run(
                ["ipconfig", "/displaydns"],
                capture_output=True, text=True, timeout=15,
            )
            if result.returncode != 0:
                logger.warning("ipconfig /displaydns failed: %s", result.stderr[:200])
                return []
            return self._parse_dns_output(result.stdout)
        except subprocess.TimeoutExpired:
            logger.warning("DNS cache dump timed out")
            return []
        except FileNotFoundError:
            logger.warning("ipconfig not found")
            return []
        except Exception as exc:
            logger.error("DNS cache dump error: %s", exc)
            return []

    def analyze(
        self,
        dns_records: Optional[List[DNSRecord]] = None,
        connections: Optional[list] = None,
    ) -> DNSReport:
        """Run full DNS intelligence analysis.

        Args:
            dns_records: Parsed DNS records (if None, dumps cache automatically).
            connections: Optional ConnectionInfo list for DoH detection.
        """
        now = time.time()

        if dns_records is None:
            dns_records = self.dump_dns_cache()

        from sovereign_titan import settings
        cooldown = getattr(settings, "TITAN_SECURITY_ALERT_COOLDOWN", 600)

        threats: List[ThreatIndicator] = []
        tunneling_suspects: List[str] = []
        domain_counts: Dict[str, int] = defaultdict(int)
        unique_domains: Set[str] = set()

        for record in dns_records:
            domain = record.domain.lower().rstrip(".")
            unique_domains.add(domain)
            domain_counts[domain] += 1

            # Track query times for tunneling detection
            self._query_history[domain].append(now)

            # Check threat feeds
            threat = self._check_threat_feed(domain)
            if threat and not self._is_recently_reported(domain, "feed", now, cooldown):
                threats.append(threat)

            # Check suspicious TLDs
            tld_threat = self._check_suspicious_tld(domain)
            if tld_threat and not self._is_recently_reported(domain, "tld", now, cooldown):
                threats.append(tld_threat)

            # Check for DGA-like domains
            dga_threat = self._check_dga(domain)
            if dga_threat and not self._is_recently_reported(domain, "dga", now, cooldown):
                threats.append(dga_threat)

        # Tunneling detection
        for domain, times in self._query_history.items():
            recent = [t for t in times if now - t < 60]
            self._query_history[domain] = recent  # Cleanup old entries

            if self._is_tunneling_suspect(domain, recent):
                if not self._is_recently_reported(domain, "tunnel", now, cooldown):
                    tunneling_suspects.append(domain)
                    threats.append(ThreatIndicator(
                        domain=domain,
                        threat_type="tunneling",
                        confidence=0.7,
                        description=f"Possible DNS tunneling: {len(recent)} queries in 60s with long labels",
                        evidence={"query_count_60s": len(recent)},
                    ))

        # DoH detection
        doh_detected = False
        if connections:
            doh_detected = self._detect_doh(connections)
            if doh_detected:
                threats.append(ThreatIndicator(
                    domain="(DoH provider)",
                    threat_type="doh_bypass",
                    confidence=0.6,
                    description="DNS-over-HTTPS detected — DNS queries may bypass local monitoring",
                ))

        # Top queried domains
        top_queried = sorted(
            domain_counts.items(), key=lambda x: -x[1]
        )[:10]
        top_queried_list = [{"domain": d, "count": c} for d, c in top_queried]

        return DNSReport(
            timestamp=now,
            total_records=len(dns_records),
            unique_domains=len(unique_domains),
            threats=threats,
            doh_detected=doh_detected,
            tunneling_suspects=tunneling_suspects,
            top_queried=top_queried_list,
        )

    def check_domain(self, domain: str) -> Dict[str, Any]:
        """Check a single domain against threat feeds."""
        domain = domain.lower().rstrip(".")
        result: Dict[str, Any] = {
            "domain": domain,
            "is_threat": False,
            "threat_type": None,
            "confidence": 0.0,
        }

        threat = self._check_threat_feed(domain)
        if threat:
            result["is_threat"] = True
            result["threat_type"] = threat.threat_type
            result["confidence"] = threat.confidence
            return result

        tld_threat = self._check_suspicious_tld(domain)
        if tld_threat:
            result["is_threat"] = True
            result["threat_type"] = tld_threat.threat_type
            result["confidence"] = tld_threat.confidence

        dga_threat = self._check_dga(domain)
        if dga_threat:
            result["is_threat"] = True
            result["threat_type"] = dga_threat.threat_type
            result["confidence"] = dga_threat.confidence

        return result

    def check_domain_age(self, domain: str) -> Dict[str, Any]:
        """Check domain age via python-whois (optional dependency)."""
        try:
            import whois
            w = whois.whois(domain)
            creation = w.creation_date
            if isinstance(creation, list):
                creation = creation[0]
            if creation:
                from datetime import datetime
                age_days = (datetime.now() - creation).days
                return {
                    "domain": domain,
                    "creation_date": str(creation),
                    "age_days": age_days,
                    "is_new": age_days < 30,
                }
            return {"domain": domain, "error": "No creation date found"}
        except ImportError:
            return {"domain": domain, "error": "python-whois not installed"}
        except Exception as exc:
            return {"domain": domain, "error": str(exc)}

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _parse_dns_output(self, raw: str) -> List[DNSRecord]:
        """Parse ipconfig /displaydns output into structured records."""
        records: List[DNSRecord] = []
        if not raw:
            return records

        current_domain = ""
        current_section = "Answer"

        for line in raw.splitlines():
            line = line.strip()
            if not line or line.startswith("-"):
                continue

            # Record Name line marks a new entry
            # Format: "Record Name . . . . . : www.google.com"
            name_match = re.match(r"Record Name[\s.]*:\s*(.+)", line, re.IGNORECASE)
            if name_match:
                current_domain = name_match.group(1).strip()
                continue

            # Record Type
            type_match = re.match(r"Record Type[\s.]*:\s*(\d+)", line, re.IGNORECASE)
            record_type = ""
            if type_match:
                type_num = int(type_match.group(1))
                type_map = {1: "A", 5: "CNAME", 28: "AAAA", 12: "PTR", 15: "MX", 6: "SOA"}
                record_type = type_map.get(type_num, f"TYPE{type_num}")
                continue

            # TTL
            ttl_match = re.match(r"Time To Live[\s.]*:\s*(\d+)", line, re.IGNORECASE)
            ttl = 0
            if ttl_match:
                ttl = int(ttl_match.group(1))
                continue

            # Section
            section_match = re.match(r"Section[\s.]*:\s*(\w+)", line, re.IGNORECASE)
            if section_match:
                current_section = section_match.group(1).strip()
                continue

            # Data lines (A Record, CNAME Record, etc.)
            data_match = re.match(
                r"(?:A \(Host\)|AAAA|CNAME|PTR)\s+Record[\s.]*:\s*(.+)",
                line, re.IGNORECASE,
            )
            if data_match and current_domain:
                data_value = data_match.group(1).strip()
                records.append(DNSRecord(
                    domain=current_domain,
                    record_type=record_type or "A",
                    ttl=ttl,
                    data=data_value,
                    section=current_section,
                ))

        return records

    def _check_threat_feed(self, domain: str) -> Optional[ThreatIndicator]:
        """Check domain against known threat list."""
        # Direct match
        if domain in self._threat_domains:
            return ThreatIndicator(
                domain=domain,
                threat_type="known_malicious",
                confidence=0.9,
                description=f"Domain matches threat feed: {domain}",
            )
        # Subdomain match
        parts = domain.split(".")
        for i in range(1, len(parts)):
            parent = ".".join(parts[i:])
            if parent in self._threat_domains:
                return ThreatIndicator(
                    domain=domain,
                    threat_type="known_malicious",
                    confidence=0.85,
                    description=f"Subdomain of known threat: {parent}",
                    evidence={"parent_domain": parent},
                )
        return None

    @staticmethod
    def _check_suspicious_tld(domain: str) -> Optional[ThreatIndicator]:
        """Flag domains with suspicious TLDs."""
        for tld in SUSPICIOUS_TLDS:
            if domain.endswith(tld):
                return ThreatIndicator(
                    domain=domain,
                    threat_type="suspicious_tld",
                    confidence=0.3,
                    description=f"Domain uses suspicious TLD: {tld}",
                    evidence={"tld": tld},
                )
        return None

    @staticmethod
    def _check_dga(domain: str) -> Optional[ThreatIndicator]:
        """Detect Domain Generation Algorithm (DGA) patterns.

        Heuristic: high consonant ratio + long random-looking label.
        """
        # Skip known-good parent domains
        if DNSIntelligenceEngine._has_known_good_parent(domain):
            return None

        # Get the main label (second-level domain)
        parts = domain.split(".")
        if len(parts) < 2:
            return None
        label = parts[0] if len(parts) == 2 else parts[-2]

        if len(label) < 10:
            return None

        # Count consonants vs vowels
        vowels = set("aeiou")
        consonants = sum(1 for c in label.lower() if c.isalpha() and c not in vowels)
        letters = sum(1 for c in label if c.isalpha())
        digits = sum(1 for c in label if c.isdigit())

        if letters == 0:
            return None

        consonant_ratio = consonants / letters
        digit_ratio = digits / len(label) if len(label) > 0 else 0

        # DGA typically has high consonant ratio and/or mixed digits
        if len(label) > 15 and (consonant_ratio > 0.75 or digit_ratio > 0.3):
            return ThreatIndicator(
                domain=domain,
                threat_type="dga",
                confidence=0.5,
                description=f"Possible DGA domain: {label} (consonant ratio: {consonant_ratio:.2f})",
                evidence={
                    "label": label,
                    "label_length": len(label),
                    "consonant_ratio": round(consonant_ratio, 3),
                    "digit_ratio": round(digit_ratio, 3),
                },
            )
        return None

    @staticmethod
    def _has_known_good_parent(domain: str) -> bool:
        """Check if domain ends with a known-good parent domain."""
        for parent in _KNOWN_GOOD_PARENTS:
            if domain == parent or domain.endswith("." + parent):
                return True
        return False

    @staticmethod
    def _is_tunneling_suspect(domain: str, recent_queries: List[float]) -> bool:
        """Check if domain shows DNS tunneling patterns."""
        # Skip known-good parent domains — their long labels are legitimate
        if DNSIntelligenceEngine._has_known_good_parent(domain):
            return False

        # High query rate
        if len(recent_queries) > 20:
            return True

        # Long subdomain labels (common in DNS tunneling)
        parts = domain.split(".")
        for part in parts[:-2]:  # Skip TLD and SLD
            if len(part) > 50:
                return True

        return False

    @staticmethod
    def _detect_doh(connections: list) -> bool:
        """Detect DNS-over-HTTPS by checking connections to known DoH providers on 443."""
        for conn in connections:
            remote_addr = getattr(conn, "remote_addr", "")
            remote_port = getattr(conn, "remote_port", 0)
            if remote_port == 443 and remote_addr in DOH_PROVIDER_IPS:
                return True
        return False

    def _is_recently_reported(
        self, domain: str, threat_type: str, now: float, cooldown: float,
    ) -> bool:
        """Return True if this domain+threat_type was reported within cooldown."""
        key = f"{domain}|{threat_type}"
        last = self._reported_threats.get(key)
        if last is not None and (now - last) < cooldown:
            return True
        self._reported_threats[key] = now
        return False

    def _load_threat_feed(self, path: str) -> None:
        """Load user-provided threat domain list."""
        try:
            p = Path(path)
            if not p.exists():
                logger.debug("Threat feed file not found: %s", path)
                return
            for line in p.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line and not line.startswith("#"):
                    self._threat_domains.add(line.lower())
            logger.info("Loaded %d threat domains from %s", len(self._threat_domains), path)
        except Exception as exc:
            logger.warning("Failed to load threat feed: %s", exc)

    def add_threat_domain(self, domain: str) -> None:
        """Add a domain to the threat list at runtime."""
        self._threat_domains.add(domain.lower().rstrip("."))
