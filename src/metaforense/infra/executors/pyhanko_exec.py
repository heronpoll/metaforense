"""Leitura de assinaturas via pyHanko (spec 9.5, 11.1).

So verifica integridade do arquivo assinado -- nunca valida certificado,
cadeia de confianca, revogacao ou carimbo de tempo (invariante 9). Por isso
nao usa `pyhanko.sign.validation.validate_pdf_signature` (que exige um
`ValidationContext` de confianca) nem o motor de analise diferencial
(`compute_integrity_info`), que pode levantar excecao quando encontra uma
alteracao que nao reconhece como segura -- preferimos classificar
"benigna"/"nao benigna" com o proprio extrator interno de revisoes, ja
testado, comparando divergencia de conteudo de pagina antes/depois da
assinatura.

`digest_matches` compara o digest computado sobre os bytes atualmente
cobertos pelo ByteRange contra o `messageDigest` assinado dentro do CMS --
uma comparacao criptografica pura, sem nenhuma nocao de confianca.
"""

from __future__ import annotations

from pathlib import Path

from pyhanko.pdf_utils.reader import PdfFileReader
from pyhanko.sign.validation.status import SignatureCoverageLevel

from metaforense.domain.model.mnd import MudancaAposAssinatura, SignatureItem, Signatures
from metaforense.infra.revisions.extract import RevisaoProcessada, calcular_divergencias


def _digest_confere(sig: object) -> bool:
    """Compara o digest computado sobre o ByteRange atual com o messageDigest assinado."""
    try:
        computado = sig.compute_digest()  # type: ignore[attr-defined]
        signed_attrs = sig.signer_info["signed_attrs"]  # type: ignore[attr-defined]
        for attr in signed_attrs:
            if attr["type"].native == "message_digest":
                embutido = attr["values"][0].native
                return bool(computado == embutido)
        return False
    except Exception:  # noqa: BLE001 -- falha de leitura vira "nao confere", nunca crash
        return False


_TOLERANCIA_BYTE_RANGE = 4
"""O fim do ByteRange as vezes fica 1-2 bytes antes do %%EOF literal da sua
propria revisao (quebra de linha final nao incluida no range assinado)."""


def _revisao_da_assinatura(
    byte_range_fim: int, revisoes: tuple[RevisaoProcessada, ...]
) -> int | None:
    for revisao in revisoes:
        if revisao.eof_offset >= byte_range_fim - _TOLERANCIA_BYTE_RANGE:
            return revisao.index
    return revisoes[-1].index if revisoes else None


def _mudancas_apos(
    indice_assinatura: int, revisoes: tuple[RevisaoProcessada, ...]
) -> tuple[MudancaAposAssinatura, ...]:
    divergencias = calcular_divergencias(revisoes)
    mudancas: list[MudancaAposAssinatura] = []
    for revisao in revisoes:
        if revisao.index <= indice_assinatura:
            continue
        divergiu = next(
            (d for d in divergencias if d[1] == revisao.index and d[0] == revisao.index - 1),
            None,
        )
        if divergiu is not None:
            paginas = ", ".join(str(p) for p in divergiu[2])
            mudancas.append(
                MudancaAposAssinatura(
                    revision=revisao.index, benign=False,
                    description=f"conteúdo da(s) página(s) {paginas} reescrito",
                )
            )
        else:
            mudancas.append(
                MudancaAposAssinatura(
                    revision=revisao.index, benign=True,
                    description="revisão posterior sem divergência de conteúdo de página",
                )
            )
    return tuple(mudancas)


def ler_assinaturas(
    caminho: Path, revisoes: tuple[RevisaoProcessada, ...]
) -> Signatures:
    """Le as assinaturas embutidas no PDF e monta o dominio `signatures` do MND."""
    with open(caminho, "rb") as f:
        reader = PdfFileReader(f)
        embutidas = list(reader.embedded_signatures)

        itens: list[SignatureItem] = []
        for i, sig in enumerate(embutidas, start=1):
            byte_range = tuple(sig.byte_range) if sig.byte_range else None
            cobertura = sig.evaluate_signature_coverage()
            covers_whole_file = cobertura == SignatureCoverageLevel.ENTIRE_FILE
            digest_matches = _digest_confere(sig)

            byte_range_fim = (byte_range[2] + byte_range[3]) if byte_range else 0
            indice_assinatura = _revisao_da_assinatura(byte_range_fim, revisoes)
            revisions_after = 0
            changes_after: tuple[MudancaAposAssinatura, ...] = ()
            if indice_assinatura is not None and revisoes:
                revisions_after = max(0, revisoes[-1].index - indice_assinatura)
                changes_after = _mudancas_apos(indice_assinatura, revisoes)

            signer_cn = None
            if sig.signer_cert is not None:
                try:
                    signer_cn = sig.signer_cert.subject.human_friendly
                except Exception:  # noqa: BLE001
                    signer_cn = None

            docmdp = sig.docmdp_level
            docmdp_nivel = int(docmdp.value) if docmdp is not None else None
            docmdp_violado = bool(
                docmdp_nivel == 1 and any(not m.benign for m in changes_after)
            )

            itens.append(
                SignatureItem(
                    index=i,
                    field_name=sig.field_name,
                    byte_range=byte_range,
                    covers_whole_file=covers_whole_file,
                    digest_matches=digest_matches,
                    signer_common_name=signer_cn,
                    signing_time_claimed=None,
                    revisions_after=revisions_after,
                    changes_after=changes_after,
                    docmdp_level=docmdp_nivel,
                    docmdp_violated=docmdp_violado,
                )
            )

    return Signatures(available=True, count=len(itens), items=tuple(itens))
