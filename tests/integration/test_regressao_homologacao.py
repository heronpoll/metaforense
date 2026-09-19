"""Regressão da homologação: a fatura forjada que passou com score 82.

Reproduz as características do documento real que falhou (DEC-10):
produzido no Canva, com soma do detalhamento divergente do total impresso,
texto colado por cima de texto do formulário original e itens datados de
outro ano.

O teste existe para garantir que esse documento nunca mais saia como
"Integridade elevada". Ele valida a metodologia, não o arquivo específico:
cada asserção corresponde a um dos eixos novos.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from corpus_lib import minipdf as mp
from metaforense.domain.model.document_type import ClasseProdutor, TipoDocumento
from metaforense.domain.model.finding import StatusRegra
from metaforense.domain.model.identity import WorkingPath
from metaforense.domain.model.score import EixoAnalise, FaixaClassificacao
from metaforense.domain.rules.catalog import CATALOGO
from metaforense.domain.rules.engine import avaliar_catalogo, calcular_cobertura
from metaforense.domain.scoring.engine import calcular_score
from metaforense.infra.normalizer.build_mnd import construir_mnd

TZ = timezone(timedelta(hours=-3))


def _fatura_forjada(destino: Path) -> Path:
    """Fatura com as marcas do documento da homologação.

    - Producer/Creator "Canva": ferramenta de design em documento que deveria
      ser emitido por sistema de faturamento.
    - Detalhamento somando 112,19 contra "Valor total" de 212,19.
    - "Identificação para debito" colado sobre a palavra "Cliente".
    - Itens de 2019 numa fatura de 2026.
    """
    linhas = [
        "NET SERVICOS 1766 867005-12    Agosto/2026",
        "Vencimento 18/08/2026",
        "NET VIRTUA                            137,56",
        "NET Fone                               74,63",
        "Valor total                           212,19",
        "01/08/19 a 31/08/19 MENSALIDADE VIRTUA  96,31",
        "Total NET VIRTUA                       96,31",
        "ASSINATURA                              5,80",
        "Total NET Fone                          5,80",
        "01/08/19 a 03/08/19 MENS PROPORCIONAL   10,08",
        "Total Itens Eventuais                  10,08",
    ]

    operacoes = [b"BT", b"/F1 9 Tf"]
    y = 700
    for linha in linhas:
        texto = linha.replace("(", r"\(").replace(")", r"\)").encode("latin-1")
        operacoes.append(b"1 0 0 1 72 %d Tm (%s) Tj" % (y, texto))
        y -= 24
    operacoes.append(b"ET")

    # Texto colado por cima do rótulo original do formulário, nas mesmas
    # coordenadas -- o "Cliente" continua no arquivo, por baixo. Como no
    # documento real, tudo num único salvamento: quem forja no Canva exporta
    # uma vez só, não deixa revisão anterior para trás.
    operacoes.append(b"BT\n/F1 9 Tf\n1 0 0 1 72 300 Tm (Cliente) Tj\nET")
    operacoes.append(b"BT\n/F1 9 Tf\n1 0 0 1 72 300 Tm (Identificacao para debito) Tj\nET")

    corpo = b"\n".join(operacoes)
    conteudo_pagina = b"<< /Length %d >>\nstream\n%s\nendstream" % (len(corpo), corpo)

    criacao = datetime(2026, 9, 11, 1, 51, 14, tzinfo=timezone.utc)
    modificacao = datetime(2026, 9, 18, 14, 5, 4, tzinfo=TZ)

    objetos = {
        1: mp.dict_catalog(2),
        2: mp.dict_pages([3]),
        3: mp.dict_page(parent_ref=2, contents_ref=5, font_refs={"F1": 4}),
        4: mp.dict_font_named("Helvetica"),
        5: conteudo_pagina,
        6: mp.dict_info(
            creator="Canva",
            producer="Canva",
            creation_date=criacao,
            mod_date=modificacao,
        ),
    }
    mp.write_pdf(destino, objetos, root=1, info=6)
    return destino


@pytest.fixture
def fatura_forjada(tmp_path: Path) -> Path:
    return _fatura_forjada(tmp_path / "fatura_forjada.pdf")


def _analisar(caminho: Path, tipo: TipoDocumento):  # type: ignore[no-untyped-def]
    mnd, _ = construir_mnd(WorkingPath(str(caminho)), tipo_declarado=tipo)
    findings, _ = avaliar_catalogo(CATALOGO, mnd)
    cobertura = calcular_cobertura(mnd)
    score, ajustados = calcular_score(findings, cobertura, mnd)
    return mnd, score, ajustados


def _disparou(findings, rule_id: str) -> bool:  # type: ignore[no-untyped-def]
    return any(f.rule_id == rule_id and f.status == StatusRegra.DISPARADA for f in findings)


def test_canva_e_classificado_como_ferramenta_de_design(fatura_forjada: Path) -> None:
    mnd, _, _ = _analisar(fatura_forjada, TipoDocumento.FATURA_CONSUMO)
    assert mnd.producao.classe_producer == ClasseProdutor.DESIGN_GRAFICO


def test_prov_001_dispara_para_fatura_feita_em_ferramenta_de_design(
    fatura_forjada: Path,
) -> None:
    """O achado que faltava na homologação."""
    _, _, findings = _analisar(fatura_forjada, TipoDocumento.FATURA_CONSUMO)
    assert _disparou(findings, "PROV-001")


def test_soma_do_detalhamento_nao_fecha_com_o_total(fatura_forjada: Path) -> None:
    mnd, _, findings = _analisar(fatura_forjada, TipoDocumento.FATURA_CONSUMO)
    assert mnd.conteudo.divergencias_aritmeticas, "esperava divergência aritmética"
    divergencia = mnd.conteudo.divergencias_aritmeticas[0]
    assert divergencia.soma_parcelas_centavos == 11219
    assert divergencia.total_declarado_centavos == 21219
    assert _disparou(findings, "CONT-001")


def test_texto_ocultado_e_recuperado(fatura_forjada: Path) -> None:
    """A palavra coberta continua no arquivo e precisa ser mostrada ao analista."""
    mnd, _, findings = _analisar(fatura_forjada, TipoDocumento.FATURA_CONSUMO)
    ocultados = [o.texto_ocultado for o in mnd.geometria.oclusoes]
    assert any("Cliente" in texto for texto in ocultados), ocultados
    assert _disparou(findings, "GEO-001")


def test_anos_incoerentes_sao_detectados(fatura_forjada: Path) -> None:
    mnd, _, findings = _analisar(fatura_forjada, TipoDocumento.FATURA_CONSUMO)
    assert 2019 in mnd.conteudo.anos_incoerentes
    assert _disparou(findings, "CONT-002")


def test_documento_nao_sai_mais_como_integridade_elevada(fatura_forjada: Path) -> None:
    """O desfecho que motivou toda a reformulação (DEC-10)."""
    _, score, _ = _analisar(fatura_forjada, TipoDocumento.FATURA_CONSUMO)
    assert score.classificacao not in (
        FaixaClassificacao.INTEGRIDADE_ELEVADA,
        FaixaClassificacao.INTEGRIDADE_ELEVADA_COM_OBSERVACOES,
    ), f"classificação obtida: {score.titulo}"


def test_eixos_de_procedencia_e_coerencia_reprovam(fatura_forjada: Path) -> None:
    _, score, _ = _analisar(fatura_forjada, TipoDocumento.FATURA_CONSUMO)
    procedencia = score.eixo(EixoAnalise.PROCEDENCIA)
    coerencia = score.eixo(EixoAnalise.COERENCIA)
    assert procedencia is not None and procedencia.avaliado
    assert coerencia is not None and coerencia.avaliado
    assert procedencia.score is not None and procedencia.score < 50
    assert coerencia.score is not None and coerencia.score < 50


def test_sem_tipo_declarado_o_achado_principal_fica_nao_avaliado(
    fatura_forjada: Path,
) -> None:
    """Invariante 6 no nível de eixo: não perguntar não é aprovar.

    Sem o tipo declarado, PROV-001 (o achado que identifica ferramenta de
    design em documento de sistema) não tem como ser julgado e precisa ficar
    NAO_AVALIADA -- nunca NAO_DISPARADA, que seria dizer "está tudo certo".
    """
    _, score, findings = _analisar(fatura_forjada, TipoDocumento.NAO_DECLARADO)

    prov_001 = next(f for f in findings if f.rule_id == "PROV-001")
    assert prov_001.status == StatusRegra.NAO_AVALIADA

    procedencia = score.eixo(EixoAnalise.PROCEDENCIA)
    assert procedencia is not None
    assert procedencia.faixa not in (
        FaixaClassificacao.INTEGRIDADE_ELEVADA,
        FaixaClassificacao.INTEGRIDADE_ELEVADA_COM_OBSERVACOES,
    ), f"faixa obtida: {procedencia.faixa}"
    assert procedencia.motivo_nao_avaliado is not None


def test_sem_tipo_declarado_a_origem_canva_ainda_aparece(fatura_forjada: Path) -> None:
    """DEC-15: o produtor é legível do metadado com ou sem tipo declarado.

    No relatório que motivou esta correção, a aplicação sabia que o documento
    veio do Canva -- imprimia isso na seção de metadados -- e não dizia nada
    na lista de achados, porque a única regra que olhava para a origem
    dependia do tipo. PROV-009 cobre essa lacuna sem penalizar: sem saber o
    que o documento deveria ser, a origem é um fato a registrar.
    """
    _, _, findings = _analisar(fatura_forjada, TipoDocumento.NAO_DECLARADO)

    prov_009 = next(f for f in findings if f.rule_id == "PROV-009")
    assert prov_009.status == StatusRegra.DISPARADA
    assert prov_009.penalty_applied == 0, "não pode penalizar o que não tem como julgar"


def test_com_tipo_declarado_prov_009_se_cala(fatura_forjada: Path) -> None:
    """Com o tipo na mão, PROV-001 assume com peso próprio -- sem linha duplicada."""
    _, _, findings = _analisar(fatura_forjada, TipoDocumento.FATURA_CONSUMO)

    assert _disparou(findings, "PROV-001")
    assert not _disparou(findings, "PROV-009")
