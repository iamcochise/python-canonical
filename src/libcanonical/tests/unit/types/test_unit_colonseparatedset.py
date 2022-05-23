import types
from typing import Any

import pytest
import pydantic
from pydantic import BaseModel
from pydantic import TypeAdapter
from pydantic import ValidationError

from libcanonical.types import ColonSeparatedSet


def test_serialize():
    assert ColonSeparatedSet.serialize(set()) == ''
    assert ColonSeparatedSet.serialize({'c', 'a', 'b'}) == 'a:b:c'
    assert ColonSeparatedSet.serialize({3, 1, 2}) == '1:2:3'
    assert ColonSeparatedSet.serialize({1, 'a'}) == '1:a'


def test_pydantic_untyped_validation_and_serialization():
    adapter = TypeAdapter(ColonSeparatedSet[str])

    empty = adapter.validate_python('')
    assert isinstance(empty, ColonSeparatedSet)
    assert empty == set()

    from_str = adapter.validate_python('a:b:c')
    assert isinstance(from_str, ColonSeparatedSet)
    assert from_str == {'a', 'b', 'c'}

    from_set = adapter.validate_python({'x', 'y'})
    assert isinstance(from_set, ColonSeparatedSet)
    assert from_set == {'x', 'y'}

    from_json_str = adapter.validate_json('"a:b"')
    assert isinstance(from_json_str, ColonSeparatedSet)
    assert from_json_str == {'a', 'b'}

    from_json_list = adapter.validate_json('["a", "b"]')
    assert isinstance(from_json_list, ColonSeparatedSet)
    assert from_json_list == {'a', 'b'}

    assert adapter.dump_python(ColonSeparatedSet({'b', 'a'})) == 'a:b'
    assert adapter.dump_json(ColonSeparatedSet({'b', 'a'})) == b'"a:b"'

    with pytest.raises(ValidationError):
        adapter.validate_python(123)


def test_pydantic_typed_parameterized_and_subclasses():
    param_adapter = TypeAdapter(ColonSeparatedSet[int])
    res_str = param_adapter.validate_python('1:2:3')
    assert isinstance(res_str, ColonSeparatedSet)
    assert res_str == {1, 2, 3}

    res_set = param_adapter.validate_python({'1', 2})
    assert isinstance(res_set, ColonSeparatedSet)
    assert res_set == {1, 2}

    with pytest.raises(ValidationError):
        param_adapter.validate_python('1:invalid')

    with pytest.raises(ValidationError):
        param_adapter.validate_python({'invalid'})

    typevar_adapter = TypeAdapter(ColonSeparatedSet[str])
    res_typevar = typevar_adapter.validate_python('a:b')
    assert isinstance(res_typevar, ColonSeparatedSet)
    assert res_typevar == {'a', 'b'}

    IntSet = types.new_class('IntSet', [ColonSeparatedSet[int]])
    int_adapter = TypeAdapter(IntSet)
    res_int = int_adapter.validate_python('10:20')
    assert isinstance(res_int, IntSet)
    assert res_int == {10, 20}

    with pytest.raises(ValidationError):
        int_adapter.validate_python('10:invalid')

    GenericSet = types.new_class('GenericSet', [ColonSeparatedSet[Any]])
    generic_adapter = TypeAdapter(GenericSet)
    res_generic = generic_adapter.validate_python('x:y')
    assert isinstance(res_generic, GenericSet)
    assert res_generic == {'x', 'y'}

    Mixin = type('Mixin', (), {})
    MixedSet = types.new_class('MixedSet', (Mixin, ColonSeparatedSet))
    mixed_adapter = TypeAdapter(MixedSet)
    res_mixed = mixed_adapter.validate_python('x:y')
    assert isinstance(res_mixed, MixedSet)
    assert res_mixed == {'x', 'y'}


def test_pydantic_with_default_in_model():
    class Model(BaseModel):
        tags: ColonSeparatedSet[str] = pydantic.Field(default=ColonSeparatedSet({'a', 'b'}))

    default_instance = Model()
    assert isinstance(default_instance.tags, ColonSeparatedSet)
    assert default_instance.tags == {'a', 'b'}

    custom_instance = Model.model_validate({'tags': 'a:c'})
    assert isinstance(custom_instance.tags, ColonSeparatedSet)
    assert custom_instance.tags == {'a', 'c'}
    assert custom_instance.model_dump() == {'tags': 'a:c'}


# use case
def test_deserialize_and_serialize():
    class Model(BaseModel):
        scope: ColonSeparatedSet[str] = pydantic.Field(default=ColonSeparatedSet({'openid', 'email'}))

    m = Model.model_validate({})
    assert m.scope == {'email', 'openid'}
    d = m.model_dump()
    assert d['scope'] == 'email:openid' # also tests the order
    assert m.model_dump_json() == '{"scope":"email:openid"}'