# Copyright 2026 The Wazo Authors  (see the AUTHORS file)
# SPDX-License-Identifier: GPL-3.0-or-later

from unittest import TestCase
from unittest.mock import Mock

from hamcrest import assert_that, contains_string, not_

from wazo_plugind.exceptions import CommandExecutionFailed
from wazo_plugind.helpers import exec_and_log

FAILING_ECHO = 'echo "fatal: unable to access $0" >&2; exit 1'


class TestExecAndLog(TestCase):
    def test_default_hides_url_credentials(self):
        self._assert_secret_hidden('https://user:S3CRET@host/repo.git', 'S3CRET')

    def test_custom_redaction_is_applied(self):
        url = 'https://user:S3/CRET@host/repo.git'

        self._assert_secret_hidden(
            url, 'CRET', redact=lambda text: text.replace(url, '<redacted url>')
        )

    def _assert_secret_hidden(self, url, secret, **kwargs):
        stdout_logger, stderr_logger = Mock(), Mock()
        cmd = ['sh', '-c', FAILING_ECHO, url]

        with self.assertRaises(CommandExecutionFailed) as raised:
            exec_and_log(stdout_logger, stderr_logger, cmd, **kwargs)
        error = raised.exception

        logged = str(stdout_logger.call_args_list + stderr_logger.call_args_list)
        assert_that(logged, contains_string('fatal: unable to access'))
        assert_that(logged, not_(contains_string(secret)))
        for text in (str(error), repr(error), str(error.args)):
            assert_that(text, not_(contains_string(secret)))
