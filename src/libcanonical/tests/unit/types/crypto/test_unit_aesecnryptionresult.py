import os
from typing import Any

import pytest
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives import hmac
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.ciphers import Cipher
from cryptography.hazmat.primitives.ciphers import algorithms
from cryptography.hazmat.primitives.ciphers import modes
from cryptography.hazmat.primitives.ciphers.aead import AESCCM
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.ciphers.aead import AESGCMSIV
from cryptography.hazmat.primitives.ciphers.aead import AESOCB3
from cryptography.hazmat.primitives.ciphers.aead import AESSIV
from pydantic import ValidationError

from libcanonical.types.base64 import Base64
from libcanonical.types.crypto import AESEncryptionResult


@pytest.mark.parametrize(
    'aead_cls,bit_length,alg',
    [
        (AESGCM, 128, 'AES-128-GCM'),
        (AESGCM, 192, 'AES-192-GCM'),
        (AESGCM, 256, 'AES-256-GCM'),
        (AESGCMSIV, 128, 'AES-128-GCM-SIV'),
        (AESGCMSIV, 192, 'AES-192-GCM-SIV'),
        (AESGCMSIV, 256, 'AES-256-GCM-SIV'),
        (AESCCM, 128, 'AES-128-CCM'),
        (AESCCM, 192, 'AES-192-CCM'),
        (AESCCM, 256, 'AES-256-CCM'),
        (AESOCB3, 128, 'AES-128-OCB'),
        (AESOCB3, 192, 'AES-192-OCB'),
        (AESOCB3, 256, 'AES-256-OCB')
    ]
)
def test_aes_aead_variants_with_aad(aead_cls: Any, bit_length: int, alg: str):
    plaintext = b'secret payload for aes encryption result'
    aad = b'authenticated-header'
    key = aead_cls.generate_key(bit_length=bit_length)
    nonce = os.urandom(12)

    raw = aead_cls(key).encrypt(nonce, plaintext, aad)
    result = AESEncryptionResult.fromresult(
        alg=alg,
        ct=raw[:-16],
        aad=aad,
        iv=nonce,
        tag=raw[-16:]
    )

    dumped = result.model_dump()
    assert all(isinstance(dumped[k], str) for k in ('aad', 'ct', 'iv', 'tag'))

    loaded_from_str = AESEncryptionResult.model_validate(dumped)
    loaded_from_json = AESEncryptionResult.model_validate_json(result.model_dump_json())
    assert loaded_from_str == result
    assert loaded_from_json == result
    assert loaded_from_str.alg == alg
    assert aead_cls(key).decrypt(
        bytes(loaded_from_str.iv),
        bytes(loaded_from_str.ct) + bytes(loaded_from_str.tag),
        bytes(loaded_from_str.aad)
    ) == plaintext


@pytest.mark.parametrize(
    'aead_cls,alg',
    [
        (AESGCM, 'AES-256-GCM'),
        (AESGCMSIV, 'AES-256-GCM-SIV'),
        (AESCCM, 'AES-256-CCM'),
        (AESOCB3, 'AES-256-OCB')
    ]
)
def test_aes_aead_variants_empty_aad(aead_cls: Any, alg: str):
    plaintext = b'payload without explicit aad'
    key = aead_cls.generate_key(bit_length=256)
    nonce = os.urandom(12)

    raw = aead_cls(key).encrypt(nonce, plaintext, None)
    result = AESEncryptionResult.fromresult(
        alg=alg,
        ct=raw[:-16],
        aad=b'',
        iv=nonce,
        tag=raw[-16:]
    )

    assert result.aad == Base64()
    assert result.aad.is_empty() is True

    dumped = result.model_dump()
    del dumped['aad']
    loaded = AESEncryptionResult.model_validate(dumped)
    assert loaded.aad == Base64()
    assert loaded.alg == alg
    assert aead_cls(key).decrypt(
        bytes(loaded.iv),
        bytes(loaded.ct) + bytes(loaded.tag),
        bytes(loaded.aad)
    ) == plaintext


@pytest.mark.parametrize(
    'bit_length,alg',
    [
        (256, 'AES-128-SIV'),
        (384, 'AES-192-SIV'),
        (512, 'AES-256-SIV')
    ]
)
def test_aes_siv_variant(bit_length: int, alg: str):
    plaintext = b'secret payload for aes-siv'
    aad = b'authenticated-header'
    nonce = os.urandom(16)
    key = AESSIV.generate_key(bit_length)

    raw = AESSIV(key).encrypt(plaintext, [aad, nonce])
    result = AESEncryptionResult.fromresult(
        alg=alg,
        ct=raw[16:],
        aad=aad,
        iv=nonce,
        tag=raw[:16]
    )

    loaded = AESEncryptionResult.model_validate(result.model_dump())
    assert loaded.alg == alg
    assert AESSIV(key).decrypt(
        bytes(loaded.tag) + bytes(loaded.ct),
        [bytes(loaded.aad), bytes(loaded.iv)]
    ) == plaintext


@pytest.mark.parametrize(
    'algorithm_cls,key_bytes,alg',
    [
        (algorithms.AES, 16, 'AES-128-GCM'),
        (algorithms.AES, 24, 'AES-192-GCM'),
        (algorithms.AES, 32, 'AES-256-GCM'),
        (algorithms.AES128, 16, 'AES-128-GCM'),
        (algorithms.AES256, 32, 'AES-256-GCM')
    ]
)
def test_aes_cipher_gcm_mode(algorithm_cls: Any, key_bytes: int, alg: str):
    plaintext = b'secret payload for low-level aes-gcm'
    aad = b'authenticated-header'
    key = os.urandom(key_bytes)
    iv = os.urandom(12)

    encryptor = Cipher(algorithm_cls(key), modes.GCM(iv)).encryptor()
    encryptor.authenticate_additional_data(aad)
    ct = encryptor.update(plaintext) + encryptor.finalize()

    result = AESEncryptionResult.fromresult(
        alg=alg,
        ct=ct,
        aad=aad,
        iv=iv,
        tag=encryptor.tag
    )

    loaded = AESEncryptionResult.model_validate(result.model_dump())
    assert loaded.alg == alg
    decryptor = Cipher(
        algorithm_cls(key),
        modes.GCM(bytes(loaded.iv), bytes(loaded.tag))
    ).decryptor()
    decryptor.authenticate_additional_data(bytes(loaded.aad))
    assert decryptor.update(bytes(loaded.ct)) + decryptor.finalize() == plaintext


def test_aes_cipher_cbc_and_ctr_with_hmac():
    plaintext = b'secret payload for cbc and ctr'
    aad = b'authenticated-header'
    enc_key = os.urandom(32)
    mac_key = os.urandom(32)

    # AES-256-CBC met PKCS7 padding + HMAC-SHA256 tag
    cbc_iv = os.urandom(16)
    padder = padding.PKCS7(128).padder()
    padded = padder.update(plaintext) + padder.finalize()
    cbc_enc = Cipher(algorithms.AES(enc_key), modes.CBC(cbc_iv)).encryptor()
    cbc_ct = cbc_enc.update(padded) + cbc_enc.finalize()

    h_cbc = hmac.HMAC(mac_key, hashes.SHA256())
    h_cbc.update(aad + cbc_iv + cbc_ct)
    cbc_result = AESEncryptionResult.fromresult(
        alg='AES-256-CBC-HMAC-SHA256',
        ct=cbc_ct,
        aad=aad,
        iv=cbc_iv,
        tag=h_cbc.finalize()
    )

    loaded_cbc = AESEncryptionResult.model_validate(cbc_result.model_dump())
    assert loaded_cbc.alg == 'AES-256-CBC-HMAC-SHA256'
    h_cbc_verify = hmac.HMAC(mac_key, hashes.SHA256())
    h_cbc_verify.update(bytes(loaded_cbc.aad) + bytes(loaded_cbc.iv) + bytes(loaded_cbc.ct))
    h_cbc_verify.verify(bytes(loaded_cbc.tag))

    cbc_dec = Cipher(algorithms.AES(enc_key), modes.CBC(bytes(loaded_cbc.iv))).decryptor()
    decrypted_padded = cbc_dec.update(bytes(loaded_cbc.ct)) + cbc_dec.finalize()
    unpadder = padding.PKCS7(128).unpadder()
    assert unpadder.update(decrypted_padded) + unpadder.finalize() == plaintext

    # AES-256-CTR + HMAC-SHA256 tag
    ctr_iv = os.urandom(16)
    ctr_enc = Cipher(algorithms.AES(enc_key), modes.CTR(ctr_iv)).encryptor()
    ctr_ct = ctr_enc.update(plaintext) + ctr_enc.finalize()

    h_ctr = hmac.HMAC(mac_key, hashes.SHA256())
    h_ctr.update(aad + ctr_iv + ctr_ct)
    ctr_result = AESEncryptionResult.fromresult(
        alg='AES-256-CTR',
        ct=ctr_ct,
        aad=aad,
        iv=ctr_iv,
        tag=h_ctr.finalize()
    )

    loaded_ctr = AESEncryptionResult.model_validate(ctr_result.model_dump())
    assert loaded_ctr.alg == 'AES-256-CTR'
    h_ctr_verify = hmac.HMAC(mac_key, hashes.SHA256())
    h_ctr_verify.update(bytes(loaded_ctr.aad) + bytes(loaded_ctr.iv) + bytes(loaded_ctr.ct))
    h_ctr_verify.verify(bytes(loaded_ctr.tag))

    ctr_dec = Cipher(algorithms.AES(enc_key), modes.CTR(bytes(loaded_ctr.iv))).decryptor()
    assert ctr_dec.update(bytes(loaded_ctr.ct)) + ctr_dec.finalize() == plaintext


def test_aes_encryption_result_validation_and_schema():
    with pytest.raises(ValidationError):
        AESEncryptionResult.model_validate({})

    with pytest.raises(ValidationError):
        AESEncryptionResult.model_validate({
            'alg': 'AES-256-GCM',
            'ct': 'a',
            'iv': 'Zm9v',
            'tag': 'Zm9v'
        })

    from_res = AESEncryptionResult.fromresult(
        alg='AES-256-GCM',
        ct=b'cipher',
        aad=b'aad',
        iv=b'0123456789ab',
        tag=b'0123456789abcde'
    )
    assert from_res.alg == 'AES-256-GCM'
    assert bytes(from_res.aad) == b'aad'
    assert bytes(from_res.ct) == b'cipher'
    assert bytes(from_res.iv) == b'0123456789ab'
    assert bytes(from_res.tag) == b'0123456789abcde'

    from_str_input = AESEncryptionResult.model_validate({
        'alg': 'AES-256-GCM',
        'aad': 'YWFk',
        'ct': 'Y2lwaGVy',
        'iv': 'MDEyMzQ1Njc4OWFi',
        'tag': 'MDEyMzQ1Njc4OWFiY2Rl'
    })
    assert from_str_input == from_res

    schema = AESEncryptionResult.model_json_schema()
    assert set(schema['properties'].keys()) >= {'aad', 'ct', 'iv', 'tag'}
    assert schema['properties']['aad']['title'] == 'Additional Authenticated Data (AAD)'
    assert schema['properties']['ct']['title'] == 'Ciphertext'
    assert schema['properties']['iv']['title'] == 'Initialization Vector (IV)'
    assert schema['properties']['tag']['title'] == 'Authentication tag'


@pytest.mark.parametrize(
    'aead_cls,bit_length,alg',
    [
        (AESGCM, 128, 'AES-128-GCM'),
        (AESGCM, 192, 'AES-192-GCM'),
        (AESGCM, 256, 'AES-256-GCM'),
        (AESGCMSIV, 256, 'AES-256-GCM-SIV'),
        (AESCCM, 256, 'AES-256-CCM'),
        (AESOCB3, 256, 'AES-256-OCB')
    ]
)
def test_aes_encrypt_serialize_deserialize_decrypt(aead_cls: Any, bit_length: int, alg: str):
    plaintext = b'end-to-end encrypt serialize deserialize decrypt payload'
    aad = b'context-aad'
    key = aead_cls.generate_key(bit_length=bit_length)
    nonce = os.urandom(12)

    # 1. Encrypt
    raw = aead_cls(key).encrypt(nonce, plaintext, aad)
    encrypted = AESEncryptionResult.fromresult(
        alg=alg,
        ct=raw[:-16],
        aad=aad,
        iv=nonce,
        tag=raw[-16:]
    )

    # 2. Serialize
    serialized_dict = encrypted.model_dump()
    serialized_json = encrypted.model_dump_json()
    assert isinstance(serialized_json, str)
    assert all(isinstance(serialized_dict[k], str) for k in ('aad', 'ct', 'iv', 'tag'))

    # 3. Deserialize
    deserialized_from_dict = AESEncryptionResult.model_validate(serialized_dict)
    deserialized_from_json = AESEncryptionResult.model_validate_json(serialized_json)
    assert deserialized_from_dict == encrypted
    assert deserialized_from_json == encrypted

    # 4. Decrypt
    decrypted_from_dict = aead_cls(key).decrypt(
        bytes(deserialized_from_dict.iv),
        bytes(deserialized_from_dict.ct) + bytes(deserialized_from_dict.tag),
        bytes(deserialized_from_dict.aad)
    )
    decrypted_from_json = aead_cls(key).decrypt(
        bytes(deserialized_from_json.iv),
        bytes(deserialized_from_json.ct) + bytes(deserialized_from_json.tag),
        bytes(deserialized_from_json.aad)
    )
    assert decrypted_from_dict == plaintext
    assert decrypted_from_json == plaintext