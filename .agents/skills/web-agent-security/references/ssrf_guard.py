"""
SSRF (Server-Side Request Forgery) Guard
Validates outbound URLs before requests are dispatched by web scrapers or feed ingestors.
Blocks loopback, private RFC-1918 networks, and cloud instance metadata services (e.g., 169.254.169.254).
"""

import socket
from ipaddress import ip_address
from urllib.parse import urlparse
from typing import Tuple


BLOCKED_HOSTNAMES = {
    "localhost",
    "metadata.google.internal",
    "169.254.169.254",
}


def validate_url_safety(url: str) -> Tuple[bool, str]:
    """
    Validate that a URL is safe to fetch via HTTP/HTTPS.
    
    Returns:
        (is_safe: bool, reason: str)
    """
    if not url or not isinstance(url, str):
        return False, "Empty or invalid URL"

    try:
        parsed = urlparse(url)
    except Exception as exc:
        return False, f"Malformed URL: {exc}"

    if parsed.scheme.lower() not in ("http", "https"):
        return False, f"Unsupported scheme: {parsed.scheme}. Only HTTP/HTTPS are allowed."

    hostname = (parsed.hostname or "").strip().lower()
    if not hostname:
        return False, "URL missing hostname"

    if hostname in BLOCKED_HOSTNAMES:
        return False, f"Access to restricted hostname '{hostname}' is blocked."

    # Prevent direct IP addresses from accessing private ranges
    try:
        direct_ip = ip_address(hostname)
        if direct_ip.is_private or direct_ip.is_loopback or direct_ip.is_link_local or direct_ip.is_reserved:
            return False, f"Access to private/internal IP address {hostname} is forbidden."
    except ValueError:
        # Not a raw IP literal, proceed to DNS resolution check
        pass

    # Resolve hostname to check all resolved IP addresses against private subnets
    try:
        addr_info = socket.getaddrinfo(hostname, None, proto=socket.IPPROTO_TCP)
        if not addr_info:
            return False, f"Could not resolve hostname '{hostname}'."

        for *_, sockaddr in addr_info:
            resolved_ip_str = sockaddr[0]
            ip = ip_address(resolved_ip_str)
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                return False, f"Hostname '{hostname}' resolves to restricted internal IP {resolved_ip_str}."

    except (socket.gaierror, socket.herror) as exc:
        return False, f"DNS resolution failed for hostname '{hostname}': {exc}"
    except Exception as exc:
        return False, f"Unexpected error during URL security validation: {exc}"

    return True, "Safe"
