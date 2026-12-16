# Copyright 2026 The Wazo Authors  (see the AUTHORS file)
# SPDX-License-Identifier: GPL-3.0-or-later

import time

import pytest
from hamcrest import assert_that, equal_to, less_than

from wazo_plugind.credentials import (
    REDACTED_URL,
    git_url_redactor,
    hide_options_credentials,
    hide_url_credentials,
    safe_git_url,
)


@pytest.mark.parametrize(
    'url, expected',
    [
        (
            'https://s3cr3t@github.com/org/repo.git',
            'https://***@github.com/org/repo.git',
        ),
        ('https://user:pw@host:8443/r.git', 'https://***@host:8443/r.git'),
        ('HTTPS://tok@Host/r.git', 'https://***@Host/r.git'),
        ('https://[::1]:8443/r.git', 'https://[::1]:8443/r.git'),
        ('https://github.com/org/repo.git', 'https://github.com/org/repo.git'),
        ('https://host/repo.git?access_token=SECRET', 'https://host/repo.git'),
        ('https://host/repo.git#SECRET', 'https://host/repo.git'),
        ('file:///data/git/repo', 'file:///data/git/repo'),
        ('git@github.com:org/repo.git', 'git@github.com:org/repo.git'),
        ('/opt/plugins-repo', '/opt/plugins-repo'),
        ('https://user:S3/CRET@host/repo.git', REDACTED_URL),
        ('https://u:pa ss@h/r.git', REDACTED_URL),
        ('https://u:pw@host:notaport/r.git', REDACTED_URL),
        ('user:SECRET@github.com/org/repo.git', REDACTED_URL),
        ('https://ghp_abc#xyz@host/r.git', REDACTED_URL),
        ('https://user:12345#def@host/r.git', REDACTED_URL),
        ('https://tok?en@host/r.git', REDACTED_URL),
    ],
)
def test_safe_git_url(url, expected):
    assert_that(safe_git_url(url), equal_to(expected))


@pytest.mark.parametrize(
    'text, expected',
    [
        (
            "['git', 'clone', 'https://u:SECRET@h/r', 'x']",
            "['git', 'clone', 'https://***@h/r', 'x']",
        ),
        (
            'https://a:SECRET@h/r and http://SECRET@h2/r',
            'https://***@h/r and http://***@h2/r',
        ),
        ('x_https://u:SECRET@h/r', 'x_https://***@h/r'),
        ('no url here: user@host', 'no url here: user@host'),
    ],
)
def test_hide_url_credentials(text, expected):
    assert_that(hide_url_credentials(text), equal_to(expected))


def test_hide_url_credentials_is_fast_on_long_output():
    text = '://a' * 100_000

    start = time.monotonic()
    hide_url_credentials(text)

    assert_that(time.monotonic() - start, less_than(0.5))


def test_hide_options_credentials():
    options = {
        'url': 'https://user:S3/CRET@host/repo.git',
        'ref': 'master',
        'subdirectory': None,
    }

    assert_that(
        hide_options_credentials(options),
        equal_to({'url': REDACTED_URL, 'ref': 'master', 'subdirectory': None}),
    )


@pytest.mark.parametrize(
    'url, text, expected',
    [
        (
            'https://tok@host/r.git',
            'git clone https://tok@host/r.git /tmp/x',
            'git clone https://***@host/r.git /tmp/x',
        ),
        (
            'https://ghp_abc#xyz@host/r.git',
            "fatal: unable to access 'https://ghp_abc#xyz@host/r.git/': "
            'Could not resolve host: ghp_abc',
            "fatal: unable to access '<redacted url>/': "
            'Could not resolve host: <redacted url>',
        ),
    ],
)
def test_git_url_redactor(url, text, expected):
    assert_that(git_url_redactor(url)(text), equal_to(expected))
