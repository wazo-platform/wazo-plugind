# Copyright 2026 The Wazo Authors  (see the AUTHORS file)
# SPDX-License-Identifier: GPL-3.0-or-later

from unittest import TestCase
from unittest.mock import Mock, patch

from hamcrest import assert_that, has_entries

from wazo_plugind.context import Context
from wazo_plugind.tasks import PackageAndInstallTask


@patch('wazo_plugind.tasks._PackageBuilder')
@patch('wazo_plugind.tasks.get_publisher')
class TestPackageAndInstallTask(TestCase):
    def test_unexpected_error_does_not_publish_git_url_credentials(
        self, get_publisher, PackageBuilder
    ):
        publisher = get_publisher.return_value
        PackageBuilder.return_value.download.side_effect = RuntimeError
        task = PackageAndInstallTask({'debug': False}, Mock())
        ctx = Context(
            {'debug': False},
            method='git',
            install_options={
                'url': 'https://user:s3cr3t@example.com/repo.git',
                'ref': 'master',
            },
        )

        task.execute(ctx)

        publisher.install_error.assert_called_once()
        details = publisher.install_error.call_args.kwargs['details']
        assert_that(
            details['install_options'],
            has_entries(url='https://***@example.com/repo.git', ref='master'),
        )
