"""Resultado e trilha do Score (spec 10.2/10.7, reformulado por DEC-10).

A análise passou a ter três eixos independentes, e a classificação é
governada pelo **pior eixo avaliado** -- nunca por uma média. Um documento
pode ter integridade estrutural perfeita (não foi alterado depois de criado)
e procedência inaceitável (foi feito numa ferramenta de design). São
afirmações diferentes e precisam ser ditas separadamente.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class EixoAnalise(str, Enum):
    INTEGRIDADE = "integridade"
    """Foi alterado após a criação?"""

    PROCEDENCIA = "procedencia"
    """A origem é compatível com o que o documento afirma ser?"""

    COERENCIA = "coerencia"
    """Os fatos que o documento afirma concordam entre si?"""


NOME_EIXO: dict[EixoAnalise, str] = {
    EixoAnalise.INTEGRIDADE: "Integridade estrutural",
    EixoAnalise.PROCEDENCIA: "Procedência",
    EixoAnalise.COERENCIA: "Coerência interna",
}


class FaixaClassificacao(str, Enum):
    """Faixas (spec 10.5). INCONCLUSIVA vem por sobreposição (10.6)."""

    INTEGRIDADE_ELEVADA = "integridade_elevada"
    INTEGRIDADE_ELEVADA_COM_OBSERVACOES = "integridade_elevada_com_observacoes"
    INTEGRIDADE_MODERADA = "integridade_moderada"
    INTEGRIDADE_REDUZIDA = "integridade_reduzida"
    INTEGRIDADE_CRITICA = "integridade_critica"
    INCONCLUSIVA = "inconclusiva"
    NAO_AVALIADO = "nao_avaliado"


TEXTO_FAIXA: dict[FaixaClassificacao, str] = {
    FaixaClassificacao.INTEGRIDADE_ELEVADA: "Integridade elevada",
    FaixaClassificacao.INTEGRIDADE_ELEVADA_COM_OBSERVACOES: "Integridade elevada com observações",
    FaixaClassificacao.INTEGRIDADE_MODERADA: "Integridade moderada — atenção",
    FaixaClassificacao.INTEGRIDADE_REDUZIDA: "Integridade reduzida — anomalias relevantes",
    FaixaClassificacao.INTEGRIDADE_CRITICA: "Integridade crítica",
    FaixaClassificacao.INCONCLUSIVA: "Análise inconclusiva",
    FaixaClassificacao.NAO_AVALIADO: "Não avaliado",
}


_TITULO_POR_EIXO: dict[tuple[EixoAnalise, FaixaClassificacao], str] = {
    (EixoAnalise.PROCEDENCIA, FaixaClassificacao.INTEGRIDADE_CRITICA): "Procedência incompatível",
    (EixoAnalise.PROCEDENCIA, FaixaClassificacao.INTEGRIDADE_REDUZIDA): "Procedência duvidosa",
    (EixoAnalise.PROCEDENCIA, FaixaClassificacao.INTEGRIDADE_MODERADA): (
        "Procedência com ressalvas"
    ),
    (EixoAnalise.PROCEDENCIA, FaixaClassificacao.INTEGRIDADE_ELEVADA_COM_OBSERVACOES): (
        "Procedência coerente, com observações"
    ),
    (EixoAnalise.PROCEDENCIA, FaixaClassificacao.INTEGRIDADE_ELEVADA): "Procedência coerente",
    (EixoAnalise.COERENCIA, FaixaClassificacao.INTEGRIDADE_CRITICA): (
        "Contradição interna no documento"
    ),
    (EixoAnalise.COERENCIA, FaixaClassificacao.INTEGRIDADE_REDUZIDA): (
        "Coerência interna comprometida"
    ),
    (EixoAnalise.COERENCIA, FaixaClassificacao.INTEGRIDADE_MODERADA): (
        "Coerência interna com ressalvas"
    ),
    (EixoAnalise.COERENCIA, FaixaClassificacao.INTEGRIDADE_ELEVADA_COM_OBSERVACOES): (
        "Conteúdo coerente, com observações"
    ),
    (EixoAnalise.COERENCIA, FaixaClassificacao.INTEGRIDADE_ELEVADA): "Conteúdo coerente",
}


def titulo_do_eixo(eixo: EixoAnalise, faixa: FaixaClassificacao) -> str:
    """Texto de manchete para um eixo numa faixa -- o que aparece na T3."""
    especifico = _TITULO_POR_EIXO.get((eixo, faixa))
    if especifico is not None:
        return especifico
    return TEXTO_FAIXA[faixa]


@dataclass(frozen=True)
class ResultadoEixo:
    """Resultado de um dos três eixos da análise."""

    eixo: EixoAnalise
    score: int | None
    faixa: FaixaClassificacao
    avaliado: bool
    parcial: bool = False
    """Parte das regras do eixo não pôde ser avaliada.

    Um eixo parcial nunca exibe a faixa mais alta: dizer "coerente" com
    metade das verificações em silêncio seria aprovar por ausência de dado
    (invariante 6). A faixa fica limitada a "com observações" e o motivo
    explica o que falta para completar.
    """

    regras_nao_avaliadas: int = 0
    motivo_nao_avaliado: str | None = None

    @property
    def titulo(self) -> str:
        return titulo_do_eixo(self.eixo, self.faixa)


@dataclass(frozen=True)
class ScoreStep:
    """Um passo da trilha rastreável do score (spec 10.7)."""

    etapa: str
    descricao: str
    rule_id: str | None = None
    delta: int = 0
    eixo: EixoAnalise | None = None


@dataclass(frozen=True)
class ScoreResult:
    """Resultado do motor de score, com a trilha completa (spec 10.2, DEC-10)."""

    score: int | None
    """Score do eixo de integridade estrutural -- mantido para continuidade
    com a especificação original. A leitura correta do resultado, porém, é
    pelos três eixos."""

    classificacao: FaixaClassificacao
    eixos: tuple[ResultadoEixo, ...] = ()
    eixo_determinante: EixoAnalise | None = None
    """Qual eixo governou a classificação final (o pior avaliado)."""

    trail: tuple[ScoreStep, ...] = field(default_factory=tuple)
    tetos_atingidos: dict[str, bool] = field(default_factory=dict)

    @property
    def titulo(self) -> str:
        """Manchete da análise: a faixa do pior eixo, nomeada por esse eixo."""
        if self.eixo_determinante is None:
            return TEXTO_FAIXA[self.classificacao]
        return titulo_do_eixo(self.eixo_determinante, self.classificacao)

    def eixo(self, qual: EixoAnalise) -> ResultadoEixo | None:
        return next((e for e in self.eixos if e.eixo == qual), None)
