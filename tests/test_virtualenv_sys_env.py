import os
import subprocess
import tempfile
import venv
from unittest import TestCase
from unittest import mock

import clonevirtualenv


class TestVirtualenvSysEnv(TestCase):

    def test_virtualenv_sys_preserves_ld_library_path(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            venv_dir = os.path.realpath(os.path.join(tmpdir, 'env'))
            venv.EnvBuilder(with_pip=False).create(venv_dir)

            captured_envs = []
            real_popen = subprocess.Popen

            def spy_popen(*args, **kwargs):
                captured_envs.append(kwargs.get('env'))
                return real_popen(*args, **kwargs)

            fake_environ = {
                'LD_LIBRARY_PATH': '/opt/python/lib',
                'PYTHONPATH': '/should/not/leak',
                'PYTHONHOME': '/should/not/leak',
            }
            with mock.patch.dict(os.environ, fake_environ, clear=True):
                with mock.patch.object(subprocess, 'Popen', side_effect=spy_popen):
                    version, sys_path = clonevirtualenv._virtualenv_sys(venv_dir)

            assert version
            assert sys_path
            assert captured_envs == [{'LD_LIBRARY_PATH': '/opt/python/lib'}]

    def test_virtualenv_sys_omits_unset_ld_library_path(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            venv_dir = os.path.realpath(os.path.join(tmpdir, 'env'))
            venv.EnvBuilder(with_pip=False).create(venv_dir)

            captured_envs = []
            real_popen = subprocess.Popen

            def spy_popen(*args, **kwargs):
                captured_envs.append(kwargs.get('env'))
                return real_popen(*args, **kwargs)

            with mock.patch.dict(os.environ, {}, clear=True):
                with mock.patch.object(subprocess, 'Popen', side_effect=spy_popen):
                    version, sys_path = clonevirtualenv._virtualenv_sys(venv_dir)

            assert version
            assert sys_path
            assert captured_envs == [{}]
