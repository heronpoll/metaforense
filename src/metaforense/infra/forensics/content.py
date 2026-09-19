"""Coerência interna do conteúdo -- domínio `conteudo` (DEC-10, eixo 3).

Verifica se os fatos que o documento afirma concordam entre si: se as
parcelas somam o total, se as datas apontam para o mesmo período, se os
identificadores têm dígito verificador válido, se o valor embutido na linha
digitável é o mesmo que está impresso.

Nada aqui consulta fonte externa -- toda a contradição é interna ao arquivo,
verificável por aritmética. É o que permite afirmar sem depender de base de
dados nenhuma.
"""

from __future__ import annotations

import re
from pathlib import Path

import pdfplumber

from metaforense.domain.model.mnd import (
    Conteudo,
    DivergenciaAritmetica,
    DocumentoIdentificador,
    LinhaDigitavel,
    ValorMonetario,
)

# ---------------------------------------------------------------------------
# Extração de valores monetários
# ---------------------------------------------------------------------------

_RE_VALOR = re.compile(r"(?<![\d,.])(\d{1,3}(?:\.\d{3})*|\d+),(\d{2})(?![\d])")
_RE_ANO = re.compile(r"\b(?:\d{1,2}/\d{1,2}/)(\d{2,4})\b|\b(20\d{2})\b")
# As âncoras precisam rejeitar ocorrência dentro de sequência numérica maior.
# `\b` não serve: ponto não é caractere de palavra, então "3.121.383.013-87"
# -- uma chave de acesso de DF-e -- casava como se fosse o CPF "121.383.013-87"
# e era acusado de dígito inválido num extrato bancário legítimo.
_LIMITE_ESQ = r"(?<![\d./\-])"
_LIMITE_DIR = r"(?![\d./\-])"
_RE_CPF = re.compile(_LIMITE_ESQ + r"(\d{3}\.\d{3}\.\d{3}-\d{2})" + _LIMITE_DIR)
_RE_CNPJ = re.compile(_LIMITE_ESQ + r"(\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2})" + _LIMITE_DIR)
_RE_LINHA_DIGITAVEL = re.compile(r"(?:\d[\d.\-\s]{25,}\d)")

_DISTANCIA_MAXIMA_ANOS = 2
"""Documento citando anos separados por mais que isso mistura exercícios."""

_RE_TOTAL_PARCIAL = re.compile(r"^\s*(?:sub[-\s]?)?total\s+(?!geral\b)(\S.*?)\s+", re.IGNORECASE)
_RE_TOTAL_GERAL = re.compile(
    r"\b(?:valor\s+total|total\s+geral|total\s+a\s+pagar|valor\s+a\s+pagar)\b", re.IGNORECASE
)


def _para_centavos(inteiro: str, decimais: str) -> int:
    return int(inteiro.replace(".", "")) * 100 + int(decimais)


def _valores_da_linha(linha: str) -> list[int]:
    return [_para_centavos(m.group(1), m.group(2)) for m in _RE_VALOR.finditer(linha)]


# ---------------------------------------------------------------------------
# Dígitos verificadores
# ---------------------------------------------------------------------------


def validar_cpf(cpf: str) -> bool:
    digitos = [int(c) for c in cpf if c.isdigit()]
    if len(digitos) != 11 or len(set(digitos)) == 1:
        return False
    for posicao in (9, 10):
        soma = sum(d * ((posicao + 1) - i) for i, d in enumerate(digitos[:posicao]))
        resto = soma % 11
        esperado = 0 if resto < 2 else 11 - resto
        if digitos[posicao] != esperado:
            return False
    return True


def validar_cnpj(cnpj: str) -> bool:
    digitos = [int(c) for c in cnpj if c.isdigit()]
    if len(digitos) != 14 or len(set(digitos)) == 1:
        return False
    pesos_primeiro = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    pesos_segundo = [6, *pesos_primeiro]
    for pesos, posicao in ((pesos_primeiro, 12), (pesos_segundo, 13)):
        soma = sum(d * p for d, p in zip(digitos[:posicao], pesos, strict=True))
        resto = soma % 11
        esperado = 0 if resto < 2 else 11 - resto
        if digitos[posicao] != esperado:
            return False
    return True


def _modulo10(bloco: str) -> int:
    soma = 0
    multiplicador = 2
    for caractere in reversed(bloco):
        produto = int(caractere) * multiplicador
        soma += produto if produto < 10 else produto - 9
        multiplicador = 1 if multiplicador == 2 else 2
    return (10 - (soma % 10)) % 10


def analisar_linha_digitavel(bruto: str) -> LinhaDigitavel | None:
    """Valida a linha digitável e extrai o valor nela embutido.

    Arrecadação (48 dígitos, começa com 8): o valor ocupa as posições 5 a 15.
    Boleto bancário (47 dígitos): o valor ocupa os 10 últimos dígitos.
    """
    digitos = "".join(c for c in bruto if c.isdigit())

    if len(digitos) == 48 and digitos.startswith("8"):
        blocos = [digitos[i : i + 12] for i in range(0, 48, 12)]
        confere = all(_modulo10(b[:11]) == int(b[11]) for b in blocos)
        valor = int(digitos[4:15])
        return LinhaDigitavel(
            valor_bruto=bruto.strip(),
            tipo="arrecadacao",
            digitos_conferem=confere,
            valor_embutido_centavos=valor,
        )

    if len(digitos) == 47:
        campos = [digitos[0:10], digitos[10:21], digitos[21:32]]
        confere = (
            _modulo10(campos[0][:9]) == int(campos[0][9])
            and _modulo10(campos[1][:10]) == int(campos[1][10])
            and _modulo10(campos[2][:10]) == int(campos[2][10])
        )
        valor = int(digitos[37:47])
        return LinhaDigitavel(
            valor_bruto=bruto.strip(),
            tipo="boleto",
            digitos_conferem=confere,
            valor_embutido_centavos=valor,
        )

    if len(digitos) >= 26:
        return LinhaDigitavel(
            valor_bruto=bruto.strip(),
            tipo="desconhecido",
            digitos_conferem=None,
            valor_embutido_centavos=None,
        )
    return None


# ---------------------------------------------------------------------------
# Reconciliação aritmética
# ---------------------------------------------------------------------------


def _reconciliar(linhas: list[tuple[int, str]]) -> tuple[
    tuple[DivergenciaAritmetica, ...], int | None
]:
    """Confronta a soma dos totais parciais com o total geral declarado.

    É o padrão que pega o caso da homologação: "Total NET VIRTUA 96,31",
    "Total NET Fone 5,80" e "Total Itens Eventuais 10,08" somam 112,19,
    enquanto o documento declara "Valor total 212,19".
    """
    parciais: list[tuple[int, int, str]] = []  # (pagina, centavos, rotulo)
    totais_gerais: list[tuple[int, int]] = []

    for pagina, linha in linhas:
        valores = _valores_da_linha(linha)
        if not valores:
            continue
        if _RE_TOTAL_GERAL.search(linha):
            totais_gerais.append((pagina, valores[-1]))
        elif _RE_TOTAL_PARCIAL.match(linha):
            rotulo = linha.strip()[:60]
            parciais.append((pagina, valores[-1], rotulo))

    if not parciais or not totais_gerais:
        total_declarado = totais_gerais[-1][1] if totais_gerais else None
        return (), total_declarado

    # Elimina subtotais que se repetem dentro do mesmo grupo (Sub-Total e
    # Total do mesmo bloco trazem o mesmo número) para não somar em dobro.
    vistos: set[tuple[int, str]] = set()
    unicos: list[tuple[int, int, str]] = []
    for pagina, centavos, rotulo in parciais:
        normalizado = rotulo.lower().replace("sub-total", "total").replace("sub total", "total")
        chave = (centavos, normalizado)
        if chave in vistos:
            continue
        vistos.add(chave)
        unicos.append((pagina, centavos, rotulo))

    soma = sum(c for _, c, _ in unicos)
    pagina_total, total_declarado = totais_gerais[-1]

    # Tolerância de um centavo por parcela cobre arredondamento legítimo.
    tolerancia = max(1, len(unicos))
    if abs(soma - total_declarado) <= tolerancia:
        return (), total_declarado

    descricao = (
        f"a soma dos totais parciais ({soma / 100:.2f}) não confere com o "
        f"total declarado ({total_declarado / 100:.2f}); "
        f"parcelas consideradas: "
        + ", ".join(f"{r} = {c / 100:.2f}" for _, c, r in unicos[:6])
    )
    divergencia = DivergenciaAritmetica(
        descricao=descricao,
        soma_parcelas_centavos=soma,
        total_declarado_centavos=total_declarado,
        diferenca_centavos=total_declarado - soma,
        pagina=pagina_total,
    )
    return (divergencia,), total_declarado


# ---------------------------------------------------------------------------
# Datas
# ---------------------------------------------------------------------------


def _anos_do_texto(texto: str) -> list[int]:
    anos: list[int] = []
    for m in _RE_ANO.finditer(texto):
        bruto = m.group(1) or m.group(2)
        if not bruto:
            continue
        ano = int(bruto)
        if ano < 100:
            ano += 2000
        if 1990 <= ano <= 2100:
            anos.append(ano)
    return anos


# ---------------------------------------------------------------------------
# Construção do domínio
# ---------------------------------------------------------------------------


def construir_conteudo(caminho: Path) -> Conteudo:
    """Monta o domínio `conteudo` do MND a partir do texto com coordenadas."""
    linhas: list[tuple[int, str]] = []
    valores: list[ValorMonetario] = []
    texto_completo: list[str] = []

    try:
        with pdfplumber.open(caminho) as pdf:
            for numero, pagina in enumerate(pdf.pages, start=1):
                texto = pagina.extract_text() or ""
                texto_completo.append(texto)
                for linha in texto.splitlines():
                    linhas.append((numero, linha))
                    for m in _RE_VALOR.finditer(linha):
                        valores.append(
                            ValorMonetario(
                                valor_centavos=_para_centavos(m.group(1), m.group(2)),
                                pagina=numero,
                                texto_original=m.group(0),
                                rotulo_proximo=linha.strip()[:60] or None,
                            )
                        )
    except Exception as exc:  # noqa: BLE001 -- pdfplumber levanta tipos variados
        return Conteudo(available=False, unavailable_reason=f"extração de texto falhou: {exc}")

    if not linhas:
        return Conteudo(
            available=False,
            unavailable_reason="documento sem texto extraível (possivelmente digitalizado sem OCR)",
        )

    todo_texto = "\n".join(texto_completo)

    divergencias, total_declarado = _reconciliar(linhas)

    identificadores: list[DocumentoIdentificador] = []
    for m in _RE_CPF.finditer(todo_texto):
        identificadores.append(
            DocumentoIdentificador(
                tipo="cpf", valor=m.group(1), digito_confere=validar_cpf(m.group(1))
            )
        )
    for m in _RE_CNPJ.finditer(todo_texto):
        identificadores.append(
            DocumentoIdentificador(
                tipo="cnpj", valor=m.group(1), digito_confere=validar_cnpj(m.group(1))
            )
        )

    linhas_digitaveis: list[LinhaDigitavel] = []
    for m in _RE_LINHA_DIGITAVEL.finditer(todo_texto):
        analisada = analisar_linha_digitavel(m.group(0))
        if analisada is not None and analisada.tipo != "desconhecido":
            linhas_digitaveis.append(analisada)

    anos_unicos = sorted(set(_anos_do_texto(todo_texto)))
    anos_incoerentes: tuple[int, ...] = ()
    if len(anos_unicos) > 1 and (anos_unicos[-1] - anos_unicos[0]) >= _DISTANCIA_MAXIMA_ANOS:
        # Reporta o conjunto inteiro, não um "ano culpado": a ferramenta não
        # tem como saber qual é o correto, e eleger um seria afirmar mais do
        # que a análise suporta. O achado é a própria distância entre eles --
        # padrão de modelo antigo reaproveitado com cabeçalho atualizado.
        anos_incoerentes = tuple(anos_unicos)

    return Conteudo(
        available=True,
        valores=tuple(valores),
        divergencias_aritmeticas=divergencias,
        anos_referenciados=tuple(anos_unicos),
        anos_incoerentes=anos_incoerentes,
        identificadores=tuple(identificadores),
        linhas_digitaveis=tuple(linhas_digitaveis),
        valor_total_declarado_centavos=total_declarado,
    )
