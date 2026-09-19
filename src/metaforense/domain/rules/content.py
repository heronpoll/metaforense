"""COERÊNCIA INTERNA (CONT) -- 6 regras. Eixo 3 da metodologia (DEC-10).

Responde: *os fatos que o documento afirma sobre si mesmo concordam entre si?*

E o eixo que pega o caso da homologacao: a fatura somava 112,19 no
detalhamento e declarava 212,19 no total. Quem editou trocou os valores do
quadro-resumo e nao refez a tabela de baixo -- uma contradicao aritmetica que
o proprio documento carrega, verificavel sem nenhuma referencia externa.

Classe A aqui significa: o documento se contradiz, e a contradicao esta
inteiramente contida nele. Nao depende de confrontar com nenhuma fonte fora.
"""

from __future__ import annotations

from metaforense.domain.model.document_type import perfil_de
from metaforense.domain.model.finding import ClasseEvidencia, Severidade, TipoEvidencia
from metaforense.domain.model.mnd import NormalizedDocumentModel
from metaforense.domain.rules.spec import EvidenceSpec, RuleSpec

_EV = ("conteudo",)


# ---------------------------------------------------------------------------
# CONT-001 -- soma das parcelas nao fecha com o total declarado
# ---------------------------------------------------------------------------


def _c_cont_001(mnd: NormalizedDocumentModel) -> bool:
    return len(mnd.conteudo.divergencias_aritmeticas) > 0


def _ev_cont_001(mnd: NormalizedDocumentModel) -> EvidenceSpec:
    paginas = tuple(sorted({d.pagina for d in mnd.conteudo.divergencias_aritmeticas}))
    detalhe = "; ".join(d.descricao for d in mnd.conteudo.divergencias_aritmeticas[:3])
    return EvidenceSpec(
        kind=TipoEvidencia.PAGE_HIGHLIGHT, pages=paginas, raw={"divergencias": detalhe}
    )


CONT_001 = RuleSpec(
    id="CONT-001",
    name="A soma das parcelas não confere com o total declarado",
    category="conteudo",
    severity=Severidade.CRITICA,
    penalty=-60,
    evidence_class=ClasseEvidencia.A,
    cluster=None,
    requires=_EV,
    condition=_c_cont_001,
    evidence=_ev_cont_001,
    message_user="Os valores do documento não fecham entre si",
    message_technical="conteudo.divergencias_aritmeticas != []",
    false_positives=(
        "Documento com descontos, tributos retidos ou arredondamento pode ter diferença "
        "pequena e legítima entre a soma das linhas e o total. Diferenças redondas e "
        "expressivas — dezenas ou centenas — não se explicam por arredondamento"
    ),
)


# ---------------------------------------------------------------------------
# CONT-002 -- anos incoerentes entre periodo de referencia e itens
# ---------------------------------------------------------------------------


def _c_cont_002(mnd: NormalizedDocumentModel) -> bool:
    return len(mnd.conteudo.anos_incoerentes) > 0


CONT_002 = RuleSpec(
    id="CONT-002",
    name="Datas do documento apontam para anos diferentes",
    category="conteudo",
    severity=Severidade.ALTA,
    penalty=-30,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_cont_002,
    evidence=lambda mnd: EvidenceSpec(
        kind=TipoEvidencia.RAW_TEXT,
        raw={"anos": ", ".join(str(a) for a in mnd.conteudo.anos_incoerentes)},
    ),
    message_user="O documento mistura datas de anos diferentes sem explicação aparente",
    message_technical="conteudo.anos_incoerentes != []",
    false_positives=(
        "Documento com histórico, parcelamento ou vigência plurianual cita vários anos "
        "legitimamente. O sinal é forte quando o período dos itens é de um ano e o "
        "cabeçalho é de outro — padrão de modelo antigo reaproveitado"
    ),
)


# ---------------------------------------------------------------------------
# CONT-003 -- CPF/CNPJ com digito verificador invalido
# ---------------------------------------------------------------------------


def _c_cont_003(mnd: NormalizedDocumentModel) -> bool:
    return any(not ident.digito_confere for ident in mnd.conteudo.identificadores)


def _ev_cont_003(mnd: NormalizedDocumentModel) -> EvidenceSpec:
    invalidos = [i.valor for i in mnd.conteudo.identificadores if not i.digito_confere]
    return EvidenceSpec(kind=TipoEvidencia.RAW_TEXT, raw={"invalidos": ", ".join(invalidos[:5])})


CONT_003 = RuleSpec(
    id="CONT-003",
    name="CPF ou CNPJ com dígito verificador inválido",
    category="conteudo",
    severity=Severidade.ALTA,
    penalty=-35,
    evidence_class=ClasseEvidencia.A,
    cluster=None,
    requires=_EV,
    condition=_c_cont_003,
    evidence=_ev_cont_003,
    message_user="Há um CPF ou CNPJ no documento que não é um número válido",
    message_technical="any(not identificador.digito_confere)",
    false_positives=(
        "Erro de digitação e número usado como exemplo em modelo também produzem dígito "
        "inválido. O cálculo do dígito verificador é aritmético e não depende de consulta "
        "a nenhuma base — um número inválido nunca foi emitido"
    ),
)


# ---------------------------------------------------------------------------
# CONT-004 -- linha digitavel com digito verificador invalido
# ---------------------------------------------------------------------------


def _c_cont_004(mnd: NormalizedDocumentModel) -> bool:
    return any(linha.digitos_conferem is False for linha in mnd.conteudo.linhas_digitaveis)


CONT_004 = RuleSpec(
    id="CONT-004",
    name="Linha digitável com dígito verificador inválido",
    category="conteudo",
    severity=Severidade.ALTA,
    penalty=-35,
    evidence_class=ClasseEvidencia.A,
    cluster=None,
    requires=_EV,
    condition=_c_cont_004,
    evidence=lambda mnd: EvidenceSpec(kind=TipoEvidencia.RAW_TEXT),
    message_user="O código de barras do documento não é um código válido",
    message_technical="any(linha.digitos_conferem is False)",
    false_positives=(
        "Falha de leitura do texto sob o código de barras pode corromper os dígitos. "
        "Confirme lendo a linha impressa no documento antes de concluir"
    ),
)


# ---------------------------------------------------------------------------
# CONT-005 -- valor da linha digitavel diverge do valor impresso
# ---------------------------------------------------------------------------


def _c_cont_005(mnd: NormalizedDocumentModel) -> bool:
    total = mnd.conteudo.valor_total_declarado_centavos
    if total is None:
        return False
    for linha in mnd.conteudo.linhas_digitaveis:
        if linha.valor_embutido_centavos is None or linha.valor_embutido_centavos == 0:
            continue
        if linha.valor_embutido_centavos != total:
            return True
    return False


CONT_005 = RuleSpec(
    id="CONT-005",
    name="Valor no código de barras diferente do valor impresso",
    category="conteudo",
    severity=Severidade.CRITICA,
    penalty=-60,
    evidence_class=ClasseEvidencia.A,
    cluster=None,
    requires=_EV,
    condition=_c_cont_005,
    evidence=lambda mnd: EvidenceSpec(kind=TipoEvidencia.RAW_TEXT),
    message_user="O valor gravado no código de barras não é o valor exibido no documento",
    message_technical="linha.valor_embutido_centavos != conteudo.valor_total_declarado_centavos",
    false_positives=(
        "Documento com valor atualizado por juros ou multa após a emissão pode divergir "
        "legitimamente. Fora disso, o valor vai embutido no próprio código: quem altera o "
        "número impresso quase nunca refaz o código de barras"
    ),
)


# ---------------------------------------------------------------------------
# CONT-006 -- ausencia de linha digitavel onde o tipo a pressupoe
# ---------------------------------------------------------------------------


def _c_cont_006(mnd: NormalizedDocumentModel) -> bool:
    perfil = perfil_de(mnd.tipo_declarado)
    if not perfil.espera_linha_digitavel:
        return False
    return len(mnd.conteudo.linhas_digitaveis) == 0


CONT_006 = RuleSpec(
    id="CONT-006",
    name="Documento sem linha digitável onde ela seria esperada",
    category="conteudo",
    severity=Severidade.MEDIA,
    penalty=-12,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_cont_006,
    evidence=lambda mnd: EvidenceSpec(kind=TipoEvidencia.RAW_TEXT),
    message_user="Não foi encontrada linha digitável em um documento que normalmente tem uma",
    message_technical="perfil.espera_linha_digitavel and conteudo.linhas_digitaveis == []",
    false_positives=(
        "Segunda via informativa, fatura já paga e documento com débito automático "
        "legitimamente não trazem linha digitável"
    ),
    requer_tipo_declarado=True,
)


TODAS = (CONT_001, CONT_002, CONT_003, CONT_004, CONT_005, CONT_006)
