import pydantic


class Request(pydantic.BaseModel):
    """A datastructure that contains all elements on a HTTP request."""
    version: str = pydantic.Field(
        default=...,
        description="Specifies the HTTP version used."
    )

    host: str = pydantic.Field(
        default=...,
        description=(
            "The IP address of the client, as seen by the "
            "server."
        )
    )

    url: str = pydantic.Field(
        default=...,
        description="The full URL that was requested."
    )