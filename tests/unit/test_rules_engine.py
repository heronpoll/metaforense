"""Testes do motor de regras: mecanica de NAO_AVALIADA/DISPARADA/NAO_DISPARADA,
cobertura e alguns casos representativos do catalogo, contra MND fabricado em
memoria (spec 8.1) -- sem executar nenhuma ferramenta externa.

Nao cobre as 54 regras uma a uma (isso fica para quando o corpus real puder
calibrar os limiares); cobre a mecanica do motor e os casos mais delicados
(severidade dinamica de SIG-004, clusters, cobertura por dominio ausente).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from metaforense.domain.model.finding import Severidade, StatusRegra
from metaforense.domain.model.mnd import (
    ConteudoAtivo,
    Datas,
    Fonts,
    Images,
    Metadata,
    NormalizedDocumentModel,
    ParIds,
    Processing,
    Produtores,
    Revisions,
    Signatures,
    Structure,
    Text,
)
from metaforense.domain.rules.catalog import CATALOGO
from metaforense.domain.rules.engine import avaliar_catalogo, avaliar_regra, calcular_cobertura
from metaforense.domain.rules.signatures import SIG_004

TZ = timezone(timedelta(hours=-3))
BASE = datetime(2025, 3, 12, 9, 14, 0, tzinfo=TZ)


def _mnd_indisponivel() -> NormalizedDocumentModel:
    return NormalizedDocumentModel(
        metadata=Metadata(available=False, unavailable_reason="ExifTool indisponivel"),
        structure=Structure(available=False, unavailable_reason="qpdf indisponivel"),
        revisions=Revisions(available=False, unavailable_reason="sem dado"),
        fonts=Fonts(available=False, unavailable_reason="pdffonts indisponivel"),
        images=Images(available=False, unavailable_reason="pdfimages indisponivel"),
        text=Text(available=False, unavailable_reason="pdfplumber indisponivel"),
        signatures=Signatures(available=False, unavailable_reason="pyHanko indisponivel"),
        processing=Processing(available=False, unavailable_reason="sem dado"),
    )


def _mnd_limpo() -> NormalizedDocumentModel:
    return NormalizedDocumentModel(
        metadata=Metadata(
            available=True,
            docinfo={"Creator": "Microsoft Word", "Producer": "Microsoft Word"},
            xmp={},
            dates=Datas(
                creation=BASE, modification=BASE, xmp_create=None, xmp_modify=None,
                metadata_date=None, timezones_consistent=True,
            ),
            producers=Produtores(
                creator="Microsoft Word", producer="Microsoft Word", creator_tool="Microsoft Word"
            ),
            ids=ParIds(trailer_id_0="abc", trailer_id_1="abc", id_pair_matches=True),
            field_count=2,
            docinfo_empty=False,
            xmp_present=False,
        ),
        structure=Structure(
            available=True,
            pdf_version_header="1.7",
            pdf_version_catalog="1.7",
            object_count=10,
            eof_count=1,
            xref_reconstructed=False,
            trailer_size_consistent=True,
            active_content=ConteudoAtivo(),
            page_count=3,
            pages=(),
        ),
        revisions=Revisions(available=True, count=1, items=()),
        fonts=Fonts(available=True, items=(), embedded_ratio=1.0, type_mix=("TrueType",)),
        images=Images(available=True, items=()),
        text=Text(available=True, pages=()),
        signatures=Signatures(available=True, count=0, items=()),
        processing=Processing(available=True),
    )


def test_requires_ausente_produz_nao_avaliada_para_todas_as_regras() -> None:
    mnd = _mnd_indisponivel()
    findings, evidencias = avaliar_catalogo(CATALOGO, mnd)
    assert len(findings) == len(CATALOGO)
    assert all(f.status == StatusRegra.NAO_AVALIADA for f in findings)
    assert all(f.penalty_applied == 0 for f in findings)
    assert evidencias == ()


def test_cobertura_zero_quando_tudo_indisponivel() -> None:
    cov = calcular_cobertura(_mnd_indisponivel())
    assert cov.percent == 0
    assert cov.is_inconclusive


def test_cobertura_cem_por_cento_quando_tudo_disponivel() -> None:
    cov = calcular_cobertura(_mnd_limpo())
    assert cov.percent == 100
    assert not cov.is_inconclusive


def test_documento_limpo_nao_dispara_regras_de_alteracao() -> None:
    mnd = _mnd_limpo()
    findings, _ = avaliar_catalogo(CATALOGO, mnd)
    disparadas = [f for f in findings if f.status == StatusRegra.DISPARADA]
    ids_disparados = {f.rule_id for f in disparadas}
    # SIG-001 (sem assinatura) e META-007-like informativos podem disparar; nenhuma
    # regra penalizante deve disparar num documento limpo e coerente.
    penalizantes_disparadas = [f for f in disparadas if f.penalty_applied != 0]
    assert penalizantes_disparadas == [], penalizantes_disparadas
    assert "SIG-001" in ids_disparados  # sem assinatura -> informativa, esperado


def test_meta_002_dispara_quando_moddate_anterior_a_creation() -> None:
    mnd = _mnd_limpo()
    mnd = _substituir_dates(mnd, modification=BASE - timedelta(days=1))
    findings, _ = avaliar_catalogo(CATALOGO, mnd)
    achado = _achado(findings, "META-002")
    assert achado.status == StatusRegra.DISPARADA
    assert achado.penalty_applied == -10


def test_meta_002_nao_dispara_em_ordem_normal() -> None:
    mnd = _mnd_limpo()
    findings, _ = avaliar_catalogo(CATALOGO, mnd)
    achado = _achado(findings, "META-002")
    assert achado.status == StatusRegra.NAO_DISPARADA


def test_meta_013_par_id_divergente() -> None:
    mnd = _mnd_limpo()
    metadata_alterada = mnd.metadata
    ids_divergentes = ParIds(trailer_id_0="aaa", trailer_id_1="bbb", id_pair_matches=False)
    from dataclasses import replace

    mnd = replace(mnd, metadata=replace(metadata_alterada, ids=ids_divergentes))
    finding, evidencia = avaliar_regra(
        next(r for r in CATALOGO if r.id == "META-013"), mnd
    )
    assert finding.status == StatusRegra.DISPARADA
    assert finding.penalty_applied == -10


def test_sig_004_severidade_dinamica_benigna() -> None:
    from dataclasses import replace

    from metaforense.domain.model.mnd import MudancaAposAssinatura, SignatureItem

    sig = SignatureItem(
        index=1, field_name="Signature1", byte_range=(0, 100, 200, 50),
        covers_whole_file=True, digest_matches=True, revisions_after=1,
        changes_after=(MudancaAposAssinatura(revision=2, benign=True, description="anotacao"),),
    )
    mnd = replace(_mnd_limpo(), signatures=Signatures(available=True, count=1, items=(sig,)))
    finding, _ = avaliar_regra(SIG_004, mnd)
    assert finding.status == StatusRegra.DISPARADA
    assert finding.severity == Severidade.ALTA
    assert finding.penalty_applied == -30


def test_sig_004_severidade_dinamica_nao_benigna() -> None:
    from dataclasses import replace

    from metaforense.domain.model.mnd import MudancaAposAssinatura, SignatureItem

    sig = SignatureItem(
        index=1, field_name="Signature1", byte_range=(0, 100, 200, 50),
        covers_whole_file=True, digest_matches=True, revisions_after=1,
        changes_after=(
            MudancaAposAssinatura(revision=2, benign=False, description="conteudo reescrito"),
        ),
    )
    mnd = replace(_mnd_limpo(), signatures=Signatures(available=True, count=1, items=(sig,)))
    finding, _ = avaliar_regra(SIG_004, mnd)
    assert finding.status == StatusRegra.DISPARADA
    assert finding.severity == Severidade.CRITICA
    assert finding.penalty_applied == -50


def _substituir_dates(mnd: NormalizedDocumentModel, **kwargs: object) -> NormalizedDocumentModel:
    from dataclasses import replace

    assert mnd.metadata.dates is not None
    novas_dates = replace(mnd.metadata.dates, **kwargs)  # type: ignore[arg-type]
    return replace(mnd, metadata=replace(mnd.metadata, dates=novas_dates))


def _achado(findings: tuple, rule_id: str):  # type: ignore[no-untyped-def]
    return next(f for f in findings if f.rule_id == rule_id)
