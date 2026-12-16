import os
import tempfile
import venv
from unittest import TestCase

import clonevirtualenv


class TestFixupActivatePrompt(TestCase):

    def test_fixup_activate_updates_real_venv_prompt(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            old_dir = os.path.realpath(os.path.join(tmpdir, 'old_venv'))
            new_dir = os.path.realpath(os.path.join(tmpdir, 'new_venv'))
            venv.EnvBuilder(with_pip=False).create(old_dir)

            bin_dir = os.path.join(old_dir, clonevirtualenv.env_bin_dir)
            activate_path = os.path.join(bin_dir, 'activate')
            assert os.path.exists(activate_path)

            clonevirtualenv.fixup_activate(activate_path, old_dir, new_dir)

            with open(activate_path, 'rb') as f:
                data = f.read().decode('utf-8')

            assert old_dir not in data
            assert new_dir in data
            assert 'old_venv' not in data
            assert 'new_venv' in data

    def test_fixup_activate_updates_shell_scripts_safely(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            old_dir = os.path.join(tmpdir, 'env')
            new_dir = os.path.join(tmpdir, 'cloned_env')
            os.makedirs(old_dir)

            scripts = {
                'activate': (
                    'VIRTUAL_ENV=\'{old}\'\n'
                    'export VIRTUAL_ENV\n'
                    'VIRTUAL_ENV_PROMPT=\'(env) \'\n'
                    'PS1="("\'(env) \'") ${{PS1:-}}"\n'
                    'deactivate () {{ return 0; }}\n'
                ).format(old=old_dir),
                'activate.csh': (
                    'setenv VIRTUAL_ENV \'{old}\'\n'
                    'set prompt = \'(env) \'"$prompt"\n'
                    'setenv VIRTUAL_ENV_PROMPT \'(env) \'\n'
                ).format(old=old_dir),
                'activate.fish': (
                    'set -gx VIRTUAL_ENV \'{old}\'\n'
                    'printf "%s%s%s" (set_color 4B8BBE) \'(env) \' (set_color normal)\n'
                    'set -gx VIRTUAL_ENV_PROMPT \'(env) \'\n'
                ).format(old=old_dir),
                'activate.bat': (
                    'set "VIRTUAL_ENV={old}"\n'
                    'set PROMPT=(env) %PROMPT%\n'
                    'set "VIRTUAL_ENV_PROMPT=(env) "\n'
                ).format(old=old_dir),
            }

            for name, content in scripts.items():
                path = os.path.join(old_dir, name)
                with open(path, 'wb') as f:
                    f.write(content.encode('utf-8'))

                clonevirtualenv.fixup_activate(path, old_dir, new_dir)

                with open(path, 'rb') as f:
                    updated = f.read().decode('utf-8')

                assert old_dir not in updated
                assert new_dir in updated
                assert '(env) ' not in updated
                assert '(cloned_env) ' in updated
                if name == 'activate':
                    assert 'deactivate ()' in updated
                if name == 'activate.csh':
                    assert 'setenv ' in updated

    def test_fixup_activate_updates_python313_style_prompts(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            old_dir = os.path.join(tmpdir, 'env')
            new_dir = os.path.join(tmpdir, 'cloned_env')
            os.makedirs(old_dir)

            scripts = {
                'activate': (
                    'export VIRTUAL_ENV=\'{old}\'\n'
                    'VIRTUAL_ENV_PROMPT=env\n'
                    'export VIRTUAL_ENV_PROMPT\n'
                    'PS1="("env") ${{PS1:-}}"\n'
                    'deactivate () {{ return 0; }}\n'
                ).format(old=old_dir),
                'activate.csh': (
                    'setenv VIRTUAL_ENV \'{old}\'\n'
                    'setenv VIRTUAL_ENV_PROMPT env\n'
                    'set prompt = "("env") $prompt:q"\n'
                ).format(old=old_dir),
                'activate.fish': (
                    'set -gx VIRTUAL_ENV \'{old}\'\n'
                    'set -gx VIRTUAL_ENV_PROMPT env\n'
                    'printf "%s(%s)%s " (set_color 4B8BBE) env (set_color normal)\n'
                ).format(old=old_dir),
                'activate.bat': (
                    'set "VIRTUAL_ENV={old}"\r\n'
                    'set "PROMPT=(env) %PROMPT%"\r\n'
                    'set "VIRTUAL_ENV_PROMPT=env"\r\n'
                ).format(old=old_dir),
            }

            for name, content in scripts.items():
                path = os.path.join(old_dir, name)
                with open(path, 'wb') as f:
                    f.write(content.encode('utf-8'))

                clonevirtualenv.fixup_activate(path, old_dir, new_dir)

                with open(path, 'rb') as f:
                    updated = f.read().decode('utf-8')

                assert old_dir not in updated
                assert new_dir in updated
                if name == 'activate':
                    assert 'VIRTUAL_ENV_PROMPT=cloned_env\n' in updated
                    assert 'PS1="("cloned_env") ${PS1:-}"\n' in updated
                    assert 'deactivate ()' in updated
                elif name == 'activate.csh':
                    assert 'setenv VIRTUAL_ENV_PROMPT cloned_env\n' in updated
                    assert 'set prompt = "("cloned_env") $prompt:q"\n' in updated
                    assert 'setenv ' in updated
                elif name == 'activate.fish':
                    assert 'set -gx VIRTUAL_ENV_PROMPT cloned_env\n' in updated
                    assert '(set_color 4B8BBE) cloned_env (set_color normal)' in updated
                elif name == 'activate.bat':
                    assert 'set "PROMPT=(cloned_env) %PROMPT%"\r\n' in updated
                    assert 'set "VIRTUAL_ENV_PROMPT=cloned_env"\r\n' in updated

    def test_fixup_activate_preserves_quotes_for_spaced_paths(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            old_dir = os.path.join(tmpdir, 'old venv')
            new_dir = os.path.join(tmpdir, 'new_venv')
            os.makedirs(old_dir)
            path = os.path.join(old_dir, 'activate.xsh')
            content = (
                "$VIRTUAL_ENV = r'{old}'\n"
                "VIRTUAL_ENV_PROMPT='old venv'\n"
            ).format(old=old_dir)
            with open(path, 'wb') as f:
                f.write(content.encode('utf-8'))

            clonevirtualenv.fixup_activate(path, old_dir, new_dir)

            with open(path, 'rb') as f:
                updated = f.read().decode('utf-8')

            assert "$VIRTUAL_ENV = r'%s'\n" % new_dir in updated
            assert "VIRTUAL_ENV_PROMPT='new_venv'\n" in updated

    def test_fixup_activate_preserves_custom_prompt(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            old_dir = os.path.join(tmpdir, 'old_venv')
            new_dir = os.path.join(tmpdir, 'new_venv')
            os.makedirs(old_dir)
            path = os.path.join(old_dir, 'activate')
            content = (
                'export VIRTUAL_ENV=\'{old}\'\n'
                'VIRTUAL_ENV_PROMPT=\'(custom) \'\n'
                'PS1="("\'(custom) \'") ${{PS1:-}}"\n'
            ).format(old=old_dir)
            with open(path, 'wb') as f:
                f.write(content.encode('utf-8'))

            clonevirtualenv.fixup_activate(path, old_dir, new_dir)

            with open(path, 'rb') as f:
                updated = f.read().decode('utf-8')

            assert new_dir in updated
            assert '(custom) ' in updated

            path_313 = os.path.join(old_dir, 'activate_313')
            content_313 = (
                'export VIRTUAL_ENV=\'{old}\'\n'
                'VIRTUAL_ENV_PROMPT=custom\n'
                'PS1="("custom") ${{PS1:-}}"\n'
            ).format(old=old_dir)
            with open(path_313, 'wb') as f:
                f.write(content_313.encode('utf-8'))

            clonevirtualenv.fixup_activate(path_313, old_dir, new_dir)

            with open(path_313, 'rb') as f:
                updated_313 = f.read().decode('utf-8')

            assert new_dir in updated_313
            assert 'VIRTUAL_ENV_PROMPT=custom\n' in updated_313
            assert 'PS1="("custom") ${PS1:-}"\n' in updated_313
