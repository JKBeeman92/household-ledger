"""Where the app may send an outbound request (webhook, CPI series, review provider base URL).

LAN and localhost targets are allowed on purpose: this is a self-hosted app and the receiver is usually ntfy, Home Assistant or
Ollama next door. What is refused is the host that is, or resolves to, a link-local, unspecified or multicast address or a cloud
metadata address, in any spelling (dotted, integer 2852039166, hex 0xa9.0xfe.0xa9.0xfe, IPv4-mapped IPv6, a name that resolves
there). The host is resolved with the system resolver, the same one the HTTP client then uses, so the spelling cannot differ.
A name can be re-pointed between this check and the request (a small, accepted window); the check runs at save and again at send.
"""
from __future__ import annotations
import ipaddress, socket
from urllib.parse import urlsplit

# Metadata endpoints that are not link-local: the AWS IPv6 one and Alibaba's (the link-local ones are caught by the range test).
METADATA = {ipaddress.ip_address("fd00:ec2::254"), ipaddress.ip_address("100.100.100.200")}
BAD_ADDRESS = "that address is not a valid destination (link-local, unspecified, multicast or a cloud metadata address)"


def _bad(ip) -> bool:
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return ip.is_link_local or ip.is_unspecified or ip.is_multicast or ip in METADATA


def bad_host(host: str, port: int | None = None) -> str | None:
    """Why `host` is refused, or None. A name that does not resolve is not refused here: the request itself fails and says so."""
    host = host.strip("[]")
    try:
        ips = [ipaddress.ip_address(host)]
    except ValueError:
        try:
            ips = [ipaddress.ip_address(a[4][0].split("%")[0]) for a in socket.getaddrinfo(host, port or 80, type=socket.SOCK_STREAM)]
        except (OSError, ValueError, UnicodeError):
            return None
    return BAD_ADDRESS if any(_bad(ip) for ip in ips) else None


def bad_url(url: str) -> str | None:
    """Why `url` is not an acceptable outbound http(s) target, or None: scheme, a host, no credentials, and `bad_host`."""
    try:
        parts = urlsplit(url)
        host, port = parts.hostname, parts.port
    except ValueError:
        return "not a valid URL"
    if parts.scheme not in ("http", "https") or not host:
        return "the URL must start with http:// or https://"
    if parts.username or parts.password:
        return "put no user name or password in the URL"
    return bad_host(host, port)
