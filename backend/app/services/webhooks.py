"""Outbound team notifications over an HTTP webhook (Slack-compatible payload)."""

import ipaddress
import socket
from typing import Any
from urllib.parse import urlsplit

import httpx

from app.core.config import Settings


class WebhookDeliveryError(Exception):
    """The notification was not delivered; the message is safe to show to users."""


def _resolved_addresses(host: str) -> list[ipaddress.IPv4Address | ipaddress.IPv6Address]:
    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror as exc:
        raise WebhookDeliveryError(f"The webhook host '{host}' could not be resolved") from exc
    return [ipaddress.ip_address(info[4][0]) for info in infos]


def check_destination(url: str, settings: Settings) -> None:
    """Refuse destinations that would let a webhook reach internal services (SSRF)."""
    parts = urlsplit(url)
    if parts.scheme not in {"http", "https"} or not parts.hostname:
        raise WebhookDeliveryError("The webhook URL must be an http(s) URL")
    if settings.allow_private_webhook_hosts:
        return
    if parts.scheme != "https":
        raise WebhookDeliveryError("The webhook URL must use https")
    for address in _resolved_addresses(parts.hostname):
        if not address.is_global:
            raise WebhookDeliveryError("The webhook URL points to a private or reserved network address")


def post_notification(url: str, payload: dict[str, Any], settings: Settings) -> int:
    """Deliver the payload and return the receiver's HTTP status code."""
    check_destination(url, settings)
    try:
        response = httpx.post(
            url, json=payload, timeout=settings.webhook_timeout_seconds, follow_redirects=False
        )
    except httpx.HTTPError as exc:
        raise WebhookDeliveryError(f"The webhook could not be reached ({type(exc).__name__})") from exc
    if not response.is_success:
        raise WebhookDeliveryError(f"The webhook answered with HTTP {response.status_code}")
    return response.status_code
