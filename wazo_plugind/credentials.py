# Copyright 2026 The Wazo Authors  (see the AUTHORS file)
# SPDX-License-Identifier: GPL-3.0-or-later

import re
from collections.abc import Callable, Mapping
from typing import Any
from urllib.parse import urlsplit, urlunsplit

REDACTED_URL = '<redacted url>'

# Anchored on '://' and stopped by '/', so the scan stays linear.
_URL_USERINFO = re.compile(r'://[^/\s]+@')


def hide_url_credentials(text: str) -> str:
    return _URL_USERINFO.sub('://***@', text)


def safe_git_url(url: str) -> str:
    if any(char.isspace() for char in url):
        return REDACTED_URL
    if '://' in url:
        return _safe_standard_url(url)
    # git reads 'host:path' with no '/' before the first ':' as scp-like syntax
    host, colon, path = url.partition(':')
    if colon and '/' not in host and '@' in path:
        return REDACTED_URL
    return url


def _safe_standard_url(url: str) -> str:
    try:
        parts = urlsplit(url)
        parts.port  # raises ValueError on an invalid port
    except ValueError:
        return REDACTED_URL
    if '@' in parts.path or '@' in parts.query or '@' in parts.fragment:
        return REDACTED_URL
    _, at, host = parts.netloc.rpartition('@')
    netloc = f'***@{host}' if at else host
    return urlunsplit((parts.scheme, netloc, parts.path, '', ''))


def git_url_redactor(url: str) -> Callable[[str], str]:
    replacements = {url: safe_git_url(url)}
    if replacements[url] == REDACTED_URL and '://' in url:
        # git error messages can name the host parsed from a malformed URL
        try:
            netloc = urlsplit(url).netloc
        except ValueError:
            netloc = ''
        if netloc:
            replacements[netloc] = REDACTED_URL

    def redact(text: str) -> str:
        for raw, safe in replacements.items():
            text = text.replace(raw, safe)
        return hide_url_credentials(text)

    return redact


def hide_options_credentials(options: Mapping[str, Any]) -> dict[str, Any]:
    return {key: _hide_option_credentials(key, value) for key, value in options.items()}


def _hide_option_credentials(key: str, value: Any) -> Any:
    if not isinstance(value, str):
        return value
    if key == 'url':
        return safe_git_url(value)
    return hide_url_credentials(value)
