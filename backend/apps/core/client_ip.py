"""Client IP for Gunicorn behind a single local OpenLiteSpeed proxy."""

from ipaddress import ip_address

from django.core.exceptions import SuspiciousOperation


def litespeed_client_ip(request):
    """Enable only when the local proxy appends the connection peer to XFF."""
    peer = request.META.get("REMOTE_ADDR", "")
    if peer in ("127.0.0.1", "::1"):
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
        peer = forwarded.rsplit(",", 1)[-1].strip()
    try:
        if "%" in peer:
            raise ValueError
        address = ip_address(peer)
    except ValueError:
        raise SuspiciousOperation("Missing or invalid client IP from proxy") from None
    return str(getattr(address, "ipv4_mapped", None) or address)
