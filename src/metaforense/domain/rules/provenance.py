"""PROCEDÊNCIA (PROV) -- 8 regras. Eixo 2 da metodologia (DEC-10).

Responde a pergunta que o eixo de integridade nao alcanca: *a origem deste
arquivo e compativel com o que ele afirma ser?* Foi a ausencia deste eixo que
deixou uma fatura de telecom feita no Canva sair como "Integridade elevada".

Sobre a classe de evidencia neste eixo: `A` significa que a propria estrutura
do arquivo prova a incompatibilidade de origem -- e nao "alteracao
verificavel", que e o sentido no eixo de integridade. A taxonomia A/B/C e
lida por eixo.

Fundamento na literatura: XVAL_001, PROCESS_001, ORIGIN_001 e META_003 do
Catalogo Consolidado de Indicadores Forenses.
"""

from __future__ import annotations

from metaforense.domain.model.document_type import ClasseProdutor, perfil_de
from metaforense.domain.model.finding import ClasseEvidencia, Severidade, TipoEvidencia
from metaforense.domain.model.mnd import NormalizedDocumentModel
from metaforense.domain.rules.spec import EvidenceSpec, RuleSpec

_EV = ("producao",)


def _ev() -> EvidenceSpec:
    return EvidenceSpec(kind=TipoEvidencia.METADATA_DIFF)


def _classes_do_documento(mnd: NormalizedDocumentModel) -> set[ClasseProdutor]:
    return {mnd.producao.classe_creator, mnd.producao.classe_producer}


# ---------------------------------------------------------------------------
# PROV-001 -- ferramenta de design em documento emitido por sistema
# ---------------------------------------------------------------------------


def _c_prov_001(mnd: NormalizedDocumentModel) -> bool:
    perfil = perfil_de(mnd.tipo_declarado)
    if not perfil.emitido_por_sistema:
        return False
    return ClasseProdutor.DESIGN_GRAFICO in _classes_do_documento(mnd)


PROV_001 = RuleSpec(
    id="PROV-001",
    name="Documento produzido por ferramenta de design gráfico",
    category="producao",
    severity=Severidade.CRITICA,
    penalty=-60,
    evidence_class=ClasseEvidencia.A,
    cluster=None,
    requires=_EV,
    condition=_c_prov_001,
    evidence=lambda mnd: _ev(),
    message_user="O documento foi produzido em uma ferramenta de design gráfico",
    message_technical=(
        "classe_producer ou classe_creator == DESIGN_GRAFICO em tipo emitido por sistema"
    ),
    false_positives=(
        "Material de divulgação, apresentação e peça gráfica são legitimamente feitos "
        "nessas ferramentas. O achado só tem peso porque o documento foi declarado como "
        "um tipo emitido por sistema — fatura, extrato, contracheque, nota fiscal. "
        "Nenhuma operadora, banco ou órgão emite esses documentos em ferramenta de design"
    ),
    requer_tipo_declarado=True,
)


# ---------------------------------------------------------------------------
# PROV-002 -- classe de produtor incompativel com o tipo declarado (ORIGIN_001)
# ---------------------------------------------------------------------------


def _c_prov_002(mnd: NormalizedDocumentModel) -> bool:
    perfil = perfil_de(mnd.tipo_declarado)
    if not perfil.classes_incompativeis:
        return False
    incompativeis = _classes_do_documento(mnd) & perfil.classes_incompativeis
    # PROV-001 ja cobre design grafico com peso proprio; aqui ficam as demais.
    return bool(incompativeis - {ClasseProdutor.DESIGN_GRAFICO})


PROV_002 = RuleSpec(
    id="PROV-002",
    name="Origem incompatível com o tipo de documento declarado",
    category="producao",
    severity=Severidade.ALTA,
    penalty=-30,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_prov_002,
    evidence=lambda mnd: _ev(),
    message_user="A origem do arquivo não corresponde ao tipo de documento informado",
    message_technical="classe de produtor ∈ perfil.classes_incompativeis",
    false_positives=(
        "Documento legítimo reprocessado ou redigitado internamente pode mudar de origem. "
        "Verifique se o tipo declarado na abertura da análise está correto"
    ),
    requer_tipo_declarado=True,
)


# ---------------------------------------------------------------------------
# PROV-003 -- produtor declarado diverge da estrutura interna (XVAL_001)
# ---------------------------------------------------------------------------


def _c_prov_003(mnd: NormalizedDocumentModel) -> bool:
    inferida = mnd.producao.classe_inferida_pela_estrutura
    declarada = mnd.producao.classe_producer
    if ClasseProdutor.DESCONHECIDO in (inferida, declarada):
        return False
    return inferida != declarada


PROV_003 = RuleSpec(
    id="PROV-003",
    name="Produtor declarado divergente da estrutura interna",
    category="producao",
    severity=Severidade.ALTA,
    penalty=-30,
    evidence_class=ClasseEvidencia.A,
    cluster=None,
    requires=_EV,
    condition=_c_prov_003,
    evidence=lambda mnd: _ev(),
    message_user=(
        "O programa declarado no arquivo não corresponde à forma como ele foi construído"
    ),
    message_technical="classe_inferida_pela_estrutura != classe_producer (XVAL_001)",
    false_positives=(
        "Reprocessamento legítimo — otimização, compressão, conversão para PDF/A — pode "
        "trocar o campo de produtor mantendo a estrutura do gerador original. "
        "O achado é forte porque o campo de produtor se apaga em segundos, a estrutura não"
    ),
)


# ---------------------------------------------------------------------------
# PROV-004 -- lavagem via impressora virtual (PROCESS_001)
# ---------------------------------------------------------------------------


def _c_prov_004(mnd: NormalizedDocumentModel) -> bool:
    perfil = perfil_de(mnd.tipo_declarado)
    if not perfil.espera_marcacao_estrutural:
        return False
    impressora = ClasseProdutor.IMPRESSORA_VIRTUAL in _classes_do_documento(mnd)
    return impressora and not mnd.producao.tem_marcacao_estrutural


PROV_004 = RuleSpec(
    id="PROV-004",
    name="Reimpressão que descartou a estrutura original",
    category="producao",
    severity=Severidade.ALTA,
    penalty=-25,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_prov_004,
    evidence=lambda mnd: _ev(),
    message_user=(
        "O arquivo foi reimpresso e perdeu a estrutura interna que documentos deste tipo têm"
    ),
    message_technical="impressora virtual + ausência de /StructTreeRoot (PROCESS_001)",
    false_positives=(
        "Imprimir em PDF é fluxo legítimo e comum. O que pesa aqui é a combinação: "
        "reimpressão somada à perda da marcação estrutural que o documento original teria — "
        "padrão usado para achatar alterações e apagar rastros"
    ),
    requer_tipo_declarado=True,
)


# ---------------------------------------------------------------------------
# PROV-005 -- supressao de historico XMP (META_003)
# ---------------------------------------------------------------------------


def _c_prov_005(mnd: NormalizedDocumentModel) -> bool:
    if mnd.producao.tem_xmp_history:
        return False
    return mnd.structure.eof_count > 1


PROV_005 = RuleSpec(
    id="PROV-005",
    name="Histórico interno ausente apesar de múltiplas modificações",
    category="producao",
    severity=Severidade.MEDIA,
    penalty=-15,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=("producao", "structure"),
    condition=_c_prov_005,
    evidence=lambda mnd: _ev(),
    message_user="O arquivo foi modificado mais de uma vez, mas não guarda registro dessas edições",
    message_technical="not tem_xmp_history and structure.eof_count > 1 (META_003)",
    false_positives=(
        "Bibliotecas geradoras simples não escrevem histórico XMP. O achado ganha peso "
        "quando o produtor declarado é uma ferramenta que normalmente preserva a trilha"
    ),
)


# ---------------------------------------------------------------------------
# PROV-006 -- documento de sistema sem identificacao de produtor
# ---------------------------------------------------------------------------


def _c_prov_006(mnd: NormalizedDocumentModel) -> bool:
    perfil = perfil_de(mnd.tipo_declarado)
    if not perfil.emitido_por_sistema:
        return False
    return _classes_do_documento(mnd) == {ClasseProdutor.DESCONHECIDO}


PROV_006 = RuleSpec(
    id="PROV-006",
    name="Origem não identificável em documento emitido por sistema",
    category="producao",
    severity=Severidade.MEDIA,
    penalty=-15,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_prov_006,
    evidence=lambda mnd: _ev(),
    message_user="Não foi possível identificar o programa que gerou o arquivo",
    message_technical="nenhuma classe de produtor reconhecida em tipo emitido por sistema",
    false_positives=(
        "Sistemas internos e geradores próprios costumam não preencher o campo de produtor. "
        "Cadastre-os em config/produtores_institucionais.txt para reduzir este ruído"
    ),
    requer_tipo_declarado=True,
)


# ---------------------------------------------------------------------------
# PROV-007 -- transparencia em documento de sistema
# ---------------------------------------------------------------------------


def _c_prov_007(mnd: NormalizedDocumentModel) -> bool:
    perfil = perfil_de(mnd.tipo_declarado)
    if not perfil.emitido_por_sistema:
        return False
    return mnd.producao.usa_transparencia or mnd.producao.usa_blend_modes


PROV_007 = RuleSpec(
    id="PROV-007",
    name="Recursos gráficos típicos de ferramenta de design",
    category="producao",
    severity=Severidade.MEDIA,
    penalty=-12,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_prov_007,
    evidence=lambda mnd: _ev(),
    message_user="O arquivo usa recursos gráficos que sistemas emissores praticamente não usam",
    message_technical="usa_transparencia or usa_blend_modes em tipo emitido por sistema",
    false_positives=(
        "Logotipos e marcas d'água podem trazer transparência mesmo em documento legítimo. "
        "O sinal vale pelo conjunto, não isolado"
    ),
    requer_tipo_declarado=True,
)


# ---------------------------------------------------------------------------
# PROV-008 -- texto posicionado glifo a glifo
# ---------------------------------------------------------------------------


def _c_prov_008(mnd: NormalizedDocumentModel) -> bool:
    perfil = perfil_de(mnd.tipo_declarado)
    if not perfil.emitido_por_sistema:
        return False
    return mnd.producao.texto_posicionado_por_glifo


PROV_008 = RuleSpec(
    id="PROV-008",
    name="Texto posicionado manualmente em vez de fluído",
    category="producao",
    severity=Severidade.MEDIA,
    penalty=-12,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_prov_008,
    evidence=lambda mnd: _ev(),
    message_user="O texto foi posicionado peça por peça, e não gerado como texto corrido",
    message_technical="texto_posicionado_por_glifo em tipo emitido por sistema",
    false_positives=(
        "Documentos com diagramação complexa e PDFs vindos de digitalização com OCR também "
        "posicionam texto absolutamente. Em fatura ou extrato, porém, o esperado é texto corrido"
    ),
    requer_tipo_declarado=True,
)


# ---------------------------------------------------------------------------
# PROV-009 -- ferramenta de design, sem tipo que permita julgar
# ---------------------------------------------------------------------------


def _c_prov_009(mnd: NormalizedDocumentModel) -> bool:
    """Produtor de design gráfico num tipo que não permite chamar isso de incompatível.

    Cobre exatamente os casos que PROV-001 e PROV-002 não alcançam: tipo
    "Não declarado" e tipo "Outro". Em ambos não há perfil contra o que
    comparar, então a regra **relata o fato e não penaliza** -- peça gráfica,
    material de divulgação e apresentação são legitimamente feitos nessas
    ferramentas, e afirmar incompatibilidade sem saber o que o documento
    deveria ser seria afirmar mais do que a análise sustenta.

    A condição é escrita contra o perfil, e não contra uma lista de tipos,
    para continuar correta se os perfis mudarem: se DESIGN_GRAFICO passar a
    ser incompatível com algum tipo, PROV-001/002 assumem e esta se cala.
    """
    if ClasseProdutor.DESIGN_GRAFICO not in _classes_do_documento(mnd):
        return False
    perfil = perfil_de(mnd.tipo_declarado)
    return ClasseProdutor.DESIGN_GRAFICO not in perfil.classes_incompativeis


PROV_009 = RuleSpec(
    id="PROV-009",
    name="Documento produzido por ferramenta de design gráfico",
    category="producao",
    severity=Severidade.INFORMATIVA,
    penalty=0,
    evidence_class=ClasseEvidencia.B,
    cluster=None,
    requires=_EV,
    condition=_c_prov_009,
    evidence=lambda mnd: _ev(),
    message_user="O documento foi produzido em uma ferramenta de design gráfico",
    message_technical="classe_producer ou classe_creator == DESIGN_GRAFICO sem tipo comparável",
    false_positives=(
        "Peça gráfica, material de divulgação e apresentação são legitimamente feitos "
        "nessas ferramentas. Por isso este achado não penaliza: sem saber o que o "
        "documento deveria ser, a origem é um fato a registrar, não uma incompatibilidade"
    ),
)


TODAS = (
    PROV_001,
    PROV_002,
    PROV_003,
    PROV_004,
    PROV_005,
    PROV_006,
    PROV_007,
    PROV_008,
    PROV_009,
)
