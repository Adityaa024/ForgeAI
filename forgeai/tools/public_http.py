"""Public HTTP GET and Open-Meteo weather tools — allowlisted domains only, SSRF protected."""
from __future__ import annotations

import ipaddress
import socket
from typing import Any
from urllib.parse import urlparse

import httpx

from forgeai.tools.registry import ToolSchema

PUBLIC_HTTP_SCHEMA = ToolSchema(
    tool_id="public_http_get",
    name="Public HTTP GET",
    description="Make a GET request to a keyless public HTTP API. Only allowlisted domains.",
    category="external_api",
    input_schema={"type": "object", "properties": {"url": {"type": "string"}, "params": {"type": "object"}}, "required": ["url"]},
    capabilities=["weather", "forecast", "meteorology", "temperature", "wind", "http_api", "open-meteo"],
    risk_level="medium",
)

OPEN_METEO_SCHEMA = ToolSchema(
    tool_id="open_meteo_weather",
    name="Open-Meteo Weather",
    description="Look up current weather (temperature, humidity, wind) for a city via Open-Meteo geocoding + forecast APIs.",
    category="external_api",
    input_schema={"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]},
    capabilities=["weather", "forecast", "meteorology", "temperature", "wind", "climate", "office weather"],
    risk_level="medium",
)

DEFAULT_ALLOWLIST = [
    "api.open-meteo.com",
    "geocoding-api.open-meteo.com",
    "worldtimeapi.org",
    "api.exchangerate-api.com",
]

_WEATHER_CACHE: dict[str, dict[str, Any]] = {}


def _is_blocked_ip(ip_str: str) -> bool:
    """Block loopback, private, link-local, multicast, and reserved IPs."""
    try:
        ip = ipaddress.ip_address(ip_str)
        return (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_multicast
            or ip.is_reserved
            or ip.is_unspecified
        )
    except ValueError:
        return True


def validate_public_url(url: str, allowlist: list[str] | None = None, check_dns: bool = True) -> str:
    """Validate URL scheme, domain allowlist, and non-private resolved IP."""
    allowlist = allowlist or DEFAULT_ALLOWLIST
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise ValueError(f"Only HTTP/HTTPS allowed, got: {parsed.scheme}")
    hostname = parsed.hostname
    if not hostname:
        raise ValueError("No hostname in URL")
    if not any(hostname == d or hostname.endswith("." + d) for d in allowlist):
        raise ValueError(f"Domain '{hostname}' not in allowlist: {', '.join(allowlist)}")
    if check_dns:
        try:
            infos = socket.getaddrinfo(hostname, None)
            for info in infos:
                ip_str = info[4][0]
                if _is_blocked_ip(ip_str):
                    raise ValueError(f"Blocked: {hostname} resolves to private/loopback IP {ip_str}")
        except socket.gaierror as e:
            raise ValueError(f"Cannot resolve hostname {hostname}: {e}") from e
    return hostname


def public_http_get_tool(
    url: str,
    params: dict[str, str] | None = None,
    allowlist: list[str] | None = None,
    timeout: int = 10,
) -> dict[str, Any]:
    """Execute a safe public HTTP GET request."""
    validate_public_url(url, allowlist=allowlist, check_dns=True)
    with httpx.Client(timeout=timeout, follow_redirects=False) as client:
        response = client.get(url, params=params)
        body = response.text[:100_000]
        return {"status_code": response.status_code, "body": body, "url": str(response.url)}


def open_meteo_weather_tool(city: str, timeout: int = 10) -> dict[str, Any]:
    """Two-step Open-Meteo geocoding + forecast lookup with caching."""
    key = city.strip().lower()
    if not key:
        raise ValueError("City name must not be empty")
    if key in _WEATHER_CACHE:
        return _WEATHER_CACHE[key]

    geo_resp = public_http_get_tool(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": city, "count": "1", "language": "en", "format": "json"},
        timeout=timeout,
    )
    import json
    geo_data = json.loads(geo_resp["body"])
    results = geo_data.get("results") or []
    if not results:
        raise ValueError(f"City not found in geocoder: {city}")
    loc = results[0]
    lat, lon = loc["latitude"], loc["longitude"]

    fc_resp = public_http_get_tool(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": str(lat),
            "longitude": str(lon),
            "current": "temperature_2m,relative_humidity_2m,wind_speed_10m",
            "timezone": "auto",
        },
        timeout=timeout,
    )
    fc_data = json.loads(fc_resp["body"])
    out = {
        "city": loc.get("name", city),
        "country": loc.get("country", ""),
        "latitude": lat,
        "longitude": lon,
        "current": fc_data.get("current", {}),
    }
    _WEATHER_CACHE[key] = out
    return out
