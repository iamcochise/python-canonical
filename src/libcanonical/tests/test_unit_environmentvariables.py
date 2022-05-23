import ipaddress
import os
import pathlib
from typing import Any

import pytest
from jinja2 import UndefinedError
from pydantic import ValidationError

from libcanonical.environ import EnvironmentVariables
from libcanonical.environ import defaults


def test_module_defaults():
    assert isinstance(defaults, EnvironmentVariables)
    assert defaults.name == os.environ.get('APP_NAME', 'UNDEFINED')


def test_parse_with_defaults(monkeypatch: Any):
    for var in ('DEBUG', 'DEPLOYMENT_ENV', 'LOGLEVEL', 'ETCDIR', 'VARDIR', 'HTTP_HOST', 'HTTP_PORT'):
        monkeypatch.delenv(var, raising=False)

    env = EnvironmentVariables.parse('myapp')

    assert env.name == 'myapp'
    assert env.debug is False
    assert env.deployment_env == 'production'
    assert env.loglevel == 'INFO'
    assert env.etcdir == pathlib.Path('/etc/myapp')
    assert env.vardir == pathlib.Path('/var/lib/myapp')
    assert env.http_bind_address == ipaddress.IPv4Address('127.0.0.1')
    assert env.http_bind_port == 8000


def test_parse_with_overridden_env_vars(monkeypatch: Any, tmp_path: pathlib.Path):
    custom_etc = tmp_path.joinpath('etc')
    custom_var = tmp_path.joinpath('var')

    monkeypatch.setenv('DEBUG', 'true')
    monkeypatch.setenv('DEPLOYMENT_ENV', 'staging')
    monkeypatch.setenv('LOGLEVEL', 'DEBUG')
    monkeypatch.setenv('ETCDIR', str(custom_etc))
    monkeypatch.setenv('VARDIR', str(custom_var))
    monkeypatch.setenv('HTTP_HOST', '0.0.0.0')
    monkeypatch.setenv('HTTP_PORT', '9090')

    env = EnvironmentVariables.parse('myapp')

    assert env.debug is True
    assert env.deployment_env == 'staging'
    assert env.loglevel == 'DEBUG'
    assert env.etcdir == custom_etc
    assert env.vardir == custom_var
    assert env.http_bind_address == ipaddress.IPv4Address('0.0.0.0')
    assert env.http_bind_port == 9090


def test_validate_params_empty_etcdir_and_vardir_fallback():
    raw = {'name': 'svc', 'ETCDIR': '', 'VARDIR': ''}
    env = EnvironmentVariables.model_validate(raw)

    assert env.etcdir == pathlib.Path('/etc/svc')
    assert env.vardir == pathlib.Path('/var/lib/svc')
    assert raw == {'name': 'svc', 'ETCDIR': '', 'VARDIR': ''}


@pytest.mark.parametrize(
    'invalid_params',
    [
        'not-a-dict',
        {},
        {'name': 123},
        {'name': 'myapp', 'DEPLOYMENT_ENV': 'invalid'},
        {'name': 'myapp', 'HTTP_HOST': 'not-an-ip'},
        {'name': 'myapp', 'HTTP_PORT': 'not-an-int'}
    ]
)
def test_validation_errors(invalid_params: Any):
    with pytest.raises(ValidationError):
        EnvironmentVariables.model_validate(invalid_params)


def test_parse_config_file(monkeypatch: Any, tmp_path: pathlib.Path):
    monkeypatch.setenv('CUSTOM_VAR', 'extra-value')
    config_file = tmp_path.joinpath('app.conf')
    config_file.write_text(
        'name=${env.name}\n'
        'host=${env.HTTP_HOST}:${env.HTTP_PORT}\n'
        'etc=${env.ETCDIR}\n'
        'custom=${env.CUSTOM_VAR}',
        encoding='utf-8'
    )

    env = EnvironmentVariables.model_validate({
        'name': 'myapp',
        'ETCDIR': str(tmp_path),
        'HTTP_HOST': '10.0.0.1',
        'HTTP_PORT': 8080
    })

    rendered = env.parse_config_file('app.conf')
    assert rendered == (
        'name=myapp\n'
        'host=10.0.0.1:8080\n'
        f'etc={tmp_path}\n'
        'custom=extra-value'
    )


def test_parse_config_file_errors(tmp_path: pathlib.Path):
    env = EnvironmentVariables.model_validate({
        'name': 'myapp',
        'ETCDIR': str(tmp_path)
    })

    with pytest.raises(FileNotFoundError):
        env.parse_config_file('does_not_exist.conf')

    bad_template = tmp_path.joinpath('bad.conf')
    bad_template.write_text('${env.DEFINITELY_MISSING_VAR}', encoding='utf-8')

    with pytest.raises(UndefinedError):
        env.parse_config_file('bad.conf')