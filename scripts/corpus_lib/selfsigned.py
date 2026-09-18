"""Certificado autoassinado descartavel, usado so para fabricar o corpus sintetico.

Nao tem relacao com nenhuma AC real, nao e valido para nenhum uso fora deste
gerador de corpus. A aplicacao MetaForense nunca valida certificados (spec
invariante 9); o corpus so precisa de uma assinatura PDF estruturalmente
correta para exercitar as regras SIG-*, que operam sobre a integridade do
arquivo assinado, nao sobre a confianca no certificado.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey
from cryptography.x509.oid import NameOID


@dataclass(frozen=True)
class SelfSignedIdentity:
    private_key: RSAPrivateKey
    certificate: x509.Certificate


def generate(common_name: str = "TESTE SINTETICO CORPUS:00000000000") -> SelfSignedIdentity:
    """Gera um par chave/certificado autoassinado valido por 10 anos, so para testes."""
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, common_name)])
    now = dt.datetime.now(dt.timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - dt.timedelta(days=1))
        .not_valid_after(now + dt.timedelta(days=3650))
        .sign(key, hashes.SHA256())
    )
    return SelfSignedIdentity(private_key=key, certificate=cert)
