# Copyright 2017-2026 The Wazo Authors  (see the AUTHORS file)
# SPDX-License-Identifier: GPL-3.0-or-later

import logging
import os
import subprocess
from collections.abc import Callable

from wazo_auth_client import Client as AuthClient
from wazo_confd_client import Client as ConfdClient
from xivo.token_renewer import TokenRenewer

from wazo_plugind.credentials import hide_url_credentials
from wazo_plugind.exceptions import CommandExecutionFailed

_DEFAULT_PLUGIN_FORMAT_VERSION = 0

logger = logging.getLogger(__name__)


def exec_and_log(
    stdout_logger,
    stderr_logger,
    *args,
    redact: Callable[[str], str] = hide_url_credentials,
    **kwargs,
):
    p = subprocess.Popen(
        *args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **kwargs
    )
    out, err = p.communicate()
    cmd = redact(' '.join(args[0]))
    if out:
        stdout_logger(
            '%s\n==== STDOUT ====\n%s==== END ====',
            cmd,
            redact(out.decode('utf8')),
        )
    if err:
        stdout_logger(
            '%s\n==== STDERR====\n%s==== END ====',
            cmd,
            redact(err.decode('utf8')),
        )
    if p.returncode != 0:
        raise CommandExecutionFailed(cmd, p.returncode)
    return p


class WazoVersionFinder:
    def __init__(self, config):
        self._token = None
        self._config = config
        self._token_renewer = TokenRenewer(AuthClient(**config['auth']))
        self._token_renewer.subscribe_to_token_change(self.set_token)
        self._version = None

    def get_version(self):
        if not self._version:
            self._version = os.getenv('WAZO_VERSION') or self._query_for_version()
        return self._version

    def set_token(self, token):
        self._token = token

    def _query_for_version(self):
        logger.debug('Using the current version from confd')
        with self._token_renewer:
            client = ConfdClient(token=self._token, **self._config['confd'])
            return client.infos()['wazo_version']
