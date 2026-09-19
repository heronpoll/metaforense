"""Cálculo por eixo (DEC-10).

Cada eixo é pontuado de forma independente, a partir apenas das categorias
de regra que lhe pertencem. Um eixo cujas regras ficaram todas
`NAO_AVALIADA` é reportado como **não avaliado** -- nunca como 100. Essa
distinção é a aplicação direta da invariante 6 no nível de eixo: não ter
perguntado não é o mesmo que estar tudo certo.
"""

from __future__ import annotations

from metaforense.domain.model.finding import Finding, StatusRegra
from metaforense.domain.model.score import EixoAnalise, FaixaClassificacao, ResultadoEixo
from metaforense.domain.scoring.bands import faixa_do_score

EIXO_POR_CATEGORIA: dict[str, EixoAnalise] = {
    # Eixo 1 -- o documento foi manipulado?
    "metadata": EixoAnalise.INTEGRIDADE,
    "structure": EixoAnalise.INTEGRIDADE,
    "fonts": EixoAnalise.INTEGRIDADE,
    "images": EixoAnalise.INTEGRIDADE,
    "signatures": EixoAnalise.INTEGRIDADE,
    "processing": EixoAnalise.INTEGRIDADE,
    "tipografia": EixoAnalise.INTEGRIDADE,
    "geometria": EixoAnalise.INTEGRIDADE,
    # Eixo 2 -- a origem é plausível?
    "producao": EixoAnalise.PROCEDENCIA,
    # Eixo 3 -- os fatos batem entre si?
    "conteudo": EixoAnalise.COERENCIA,
}

_MOTIVO_NAO_AVALIADO: dict[EixoAnalise, str] = {
    EixoAnalise.PROCEDENCIA: (
        "Nenhuma verificação de procedência pôde ser feita. Informar o tipo de documento "
        "na abertura da análise habilita este eixo."
    ),
    EixoAnalise.COERENCIA: (
        "Não foi possível extrair conteúdo suficiente para verificar a coerência interna "
        "do documento."
    ),
    EixoAnalise.INTEGRIDADE: (
        "Nenhuma verificação de integridade estrutural pôde ser concluída."
    ),
}

_MOTIVO_PARCIAL: dict[EixoAnalise, str] = {
    EixoAnalise.PROCEDENCIA: (
        "Parte das verificações de procedência depende de saber o que o documento deveria "
        "ser. Informe o tipo na abertura da análise para completar este eixo."
    ),
    EixoAnalise.COERENCIA: (
        "Parte das verificações de coerência não pôde ser feita por falta de dado extraível."
    ),
    EixoAnalise.INTEGRIDADE: (
        "Parte das verificações de integridade não pôde ser concluída — veja a cobertura."
    ),
}

_TETO_PARCIAL = FaixaClassificacao.INTEGRIDADE_ELEVADA_COM_OBSERVACOES
"""Um eixo com verificações em silêncio nunca exibe a faixa mais alta."""


def eixo_da_categoria(categoria: str) -> EixoAnalise:
    return EIXO_POR_CATEGORIA.get(categoria, EixoAnalise.INTEGRIDADE)


def calcular_eixo(eixo: EixoAnalise, findings: tuple[Finding, ...]) -> ResultadoEixo:
    """Pontua um eixo a partir dos achados das categorias que lhe pertencem."""
    do_eixo = [f for f in findings if eixo_da_categoria(f.category) == eixo]

    if not do_eixo:
        return ResultadoEixo(
            eixo=eixo,
            score=None,
            faixa=FaixaClassificacao.NAO_AVALIADO,
            avaliado=False,
            motivo_nao_avaliado=_MOTIVO_NAO_AVALIADO[eixo],
        )

    avaliaveis = [f for f in do_eixo if f.status != StatusRegra.NAO_AVALIADA]
    nao_avaliadas = len(do_eixo) - len(avaliaveis)

    if not avaliaveis:
        return ResultadoEixo(
            eixo=eixo,
            score=None,
            faixa=FaixaClassificacao.NAO_AVALIADO,
            avaliado=False,
            regras_nao_avaliadas=nao_avaliadas,
            motivo_nao_avaliado=_MOTIVO_NAO_AVALIADO[eixo],
        )

    penalidade = sum(
        abs(f.penalty_applied) for f in avaliaveis if f.status == StatusRegra.DISPARADA
    )
    score = max(0, min(100, 100 - penalidade))
    faixa = faixa_do_score(score)

    parcial = nao_avaliadas > 0
    if parcial and faixa == FaixaClassificacao.INTEGRIDADE_ELEVADA:
        faixa = _TETO_PARCIAL

    return ResultadoEixo(
        eixo=eixo,
        score=score,
        faixa=faixa,
        avaliado=True,
        parcial=parcial,
        regras_nao_avaliadas=nao_avaliadas,
        motivo_nao_avaliado=_MOTIVO_PARCIAL[eixo] if parcial else None,
    )


_ORDEM_GRAVIDADE: dict[FaixaClassificacao, int] = {
    FaixaClassificacao.INTEGRIDADE_ELEVADA: 0,
    FaixaClassificacao.INTEGRIDADE_ELEVADA_COM_OBSERVACOES: 1,
    FaixaClassificacao.INTEGRIDADE_MODERADA: 2,
    FaixaClassificacao.INTEGRIDADE_REDUZIDA: 3,
    FaixaClassificacao.INTEGRIDADE_CRITICA: 4,
    FaixaClassificacao.INCONCLUSIVA: 5,
    FaixaClassificacao.NAO_AVALIADO: -1,
}


def pior_eixo(eixos: tuple[ResultadoEixo, ...]) -> ResultadoEixo | None:
    """O eixo avaliado em pior situação -- é ele que governa a classificação."""
    avaliados = [e for e in eixos if e.avaliado]
    if not avaliados:
        return None
    return max(avaliados, key=lambda e: (_ORDEM_GRAVIDADE[e.faixa], -(e.score or 0)))
