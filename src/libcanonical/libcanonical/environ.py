import ipaddress
import os
import pathlib
from typing import Any
from typing import Literal

import pydantic
from jinja2 import StrictUndefined
from jinja2 import Template


class EnvironmentVariables(pydantic.BaseModel):
    debug: bool = pydantic.Field(
        alias='DEBUG',
        default=False
    )

    deployment_env: Literal['development', 'testing', 'staging', 'production'] = pydantic.Field(
        alias='DEPLOYMENT_ENV',
        default='production'
    )

    name: str = pydantic.Field(
        default=...
    )

    loglevel: str = pydantic.Field(
        alias='LOGLEVEL',
        default='INFO'
    )

    etcdir: pathlib.Path = pydantic.Field(
        alias='ETCDIR',
        default=...
    )

    vardir: pathlib.Path = pydantic.Field(
        alias='VARDIR',
        default=...
    )

    #: The bind address of the primary HTTP interface.
    http_bind_address: ipaddress.IPv4Address = pydantic.Field(
        alias='HTTP_HOST',
        default=ipaddress.IPv4Address('127.0.0.1')
    )

    #: The port of the primary HTTP interface.
    http_bind_port: int = pydantic.Field(
        alias='HTTP_PORT',
        default=8000
    )

    @pydantic.model_validator(mode='before')
    @classmethod
    def validate_params(cls, params: Any) -> dict[str, Any]:
        """Validate raw input parameters and populate default ETCDIR and VARDIR paths."""
        if not isinstance(params, dict):
            raise ValueError(f"Can not create EnvironmentVariables from {type(params).__name__}")
        params = dict(params) # type: ignore
        name = params.get('name')
        if not isinstance(name, str):
            raise ValueError("Field 'name' must be a string.")
        if not params.get('ETCDIR'):
            params['ETCDIR'] = f'/etc/{name}'
        if not params.get('VARDIR'):
            params['VARDIR'] = f'/var/lib/{name}'
        return params

    @classmethod
    def parse(cls, app_name: str):
        """Parse and validate environment variables for the given application name."""
        return cls.model_validate({**os.environ, 'name': app_name})

    def parse_config_file(self, filename: str) -> str:
        """Parses a configuration file relative to :attr:`etcdir`."""
        source = self.etcdir.joinpath(filename).read_text(encoding='utf-8')
        t = Template(
            source=source,
            variable_start_string='${',
            variable_end_string='}',
            undefined=StrictUndefined
        )
        return t.render(
            env={
                **os.environ,
                **self.model_dump(
                    mode='json',
                    by_alias=True,
                    exclude_none=True
                )
            }
        )


defaults = EnvironmentVariables.parse(os.environ.get('APP_NAME', 'UNDEFINED'))