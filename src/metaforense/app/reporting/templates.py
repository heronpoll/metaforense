"""Textos padronizados do relatorio, vinculados a classificacao (spec 13.5).

Gerados por template, nunca livres. Nenhum termo proibido (invariante 8:
"falso", "verdadeiro", "fraudulento", "autêntico", "adulterado") aparece
aqui nem em nenhum texto gerado automaticamente.
"""

from __future__ import annotations

from metaforense.domain.model.score import FaixaClassificacao

CONCLUSAO_PADRAO: dict[FaixaClassificacao, str] = {
    FaixaClassificacao.INTEGRIDADE_ELEVADA: (
        "Não foram identificadas anomalias técnicas relevantes nas verificações realizadas. "
        "Registra-se que a análise se limita a características estruturais e de metadados do "
        "arquivo e não avalia a veracidade material de seu conteúdo."
    ),
    FaixaClassificacao.INTEGRIDADE_ELEVADA_COM_OBSERVACOES: (
        "Foram identificadas ocorrências técnicas de baixa severidade, compatíveis com fluxos "
        "legítimos de produção documental. Não foram identificados indícios de alteração do "
        "conteúdo."
    ),
    FaixaClassificacao.INTEGRIDADE_MODERADA: (
        "Foram identificadas anomalias técnicas que, embora não constituam evidência de "
        "alteração, recomendam verificação documental complementar."
    ),
    FaixaClassificacao.INTEGRIDADE_REDUZIDA: (
        "Foram identificadas anomalias técnicas relevantes, incluindo indícios consistentes de "
        "modificação posterior à criação do documento. Recomenda-se análise documental "
        "complementar."
    ),
    FaixaClassificacao.INTEGRIDADE_CRITICA: (
        "Foi identificada evidência técnica verificável de modificação do documento após sua "
        "criação ou assinatura, detalhada na seção de achados. Recomenda-se análise pericial."
    ),
    FaixaClassificacao.INCONCLUSIVA: (
        "A análise não alcançou cobertura suficiente para conclusão técnica. As verificações "
        "indisponíveis estão listadas na seção de limitações. Recomenda-se nova análise, se "
        "possível com as ferramentas ou condições que faltaram."
    ),
}

AVISO_LIMITACAO = (
    "A técnica mais eficaz de falsificação de um documento — editar a origem e gerar um PDF "
    "novo e único — produz um arquivo com integridade estrutural alta. Esta análise não "
    "substitui a leitura crítica do conteúdo nem a perícia formal."
)

LIMITACOES_SCORE = (
    "O Score de Integridade não é probabilidade de fraude, não é comparável entre documentos "
    "de tipos diferentes, não substitui a leitura dos achados e não é calibrado contra base "
    "estatística de fraudes reais."
)
