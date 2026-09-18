"""Cenarios de manipulacao do corpus sintetico (spec secao 20.3.1).

Cada funcao `cenario_*` fabrica um PDF com um defeito estrutural conhecido,
grava-o em disco e devolve um `Cenario` descrevendo o que foi feito e quais
regras do catalogo (spec secao 9) se espera que disparem. `gerar_corpus.py`
executa todos os cenarios desta lista e grava o gabarito correspondente em
JSON.

Nenhum documento real, nenhum dado de cliente -- tudo e fabricado a partir de
texto inventado (spec 20.3.1).
"""

from __future__ import annotations

import io
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from asn1crypto import keys as asn1_keys
from asn1crypto import x509 as asn1_x509
from cryptography.hazmat.primitives import serialization
from PIL import Image
from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
from pyhanko.sign import signers
from pyhanko_certvalidator.registry import SimpleCertificateStore

from . import minipdf as mp
from . import selfsigned

TZ_BRT = timezone(timedelta(hours=-3))
TZ_UTC = timezone.utc

_CREATION_PADRAO = datetime(2025, 3, 12, 9, 14, 0, tzinfo=TZ_BRT)


@dataclass(frozen=True)
class Cenario:
    """Um item do corpus sintetico: o arquivo fabricado e o gabarito esperado."""

    arquivo: str
    categoria: str
    descricao: str
    regras_esperadas: list[str]
    biblioteca: str = "minipdf (interno)"
    observacoes: str = ""


@dataclass
class _Documento:
    """Referencias de objeto de um documento base, para os cenarios manipularem."""

    state: mp.PdfRevisionState
    pages: list[int]
    contents: list[int]
    font: int
    info: int
    metadata: int | None


def _documento_base(
    out: Path,
    *,
    page_texts: list[str],
    creator: str | None = "Microsoft Word",
    producer: str | None = "Microsoft Word",
    creation_date: datetime | None = _CREATION_PADRAO,
    mod_date: datetime | None = None,
    with_xmp: bool = False,
    xmp_create_date: datetime | None = None,
    xmp_modify_date: datetime | None = None,
    id_pair: tuple[bytes, bytes] | None = None,
    empty_info: bool = False,
) -> _Documento:
    """Constroi um documento de N paginas com estrutura homogenea e simples.

    Objetos: 1=Catalog, 2=Pages, 3..(2+n)=Page, (3+n)..(2+2n)=Content,
    depois Font, Info e (se `with_xmp`) Metadata, nessa ordem.
    """
    n = len(page_texts)
    pages = list(range(3, 3 + n))
    contents = list(range(3 + n, 3 + 2 * n))
    font = 3 + 2 * n
    info = font + 1
    metadata = info + 1 if with_xmp else None

    mod_date = mod_date if mod_date is not None else creation_date
    xmp_create_date = xmp_create_date if xmp_create_date is not None else creation_date
    xmp_modify_date = xmp_modify_date if xmp_modify_date is not None else mod_date

    objects: dict[int, bytes] = {
        1: mp.dict_catalog(2, metadata_ref=metadata),
        2: mp.dict_pages(pages),
        font: mp.dict_font_named("Helvetica"),
    }
    objects[info] = (
        b"<< >>"
        if empty_info
        else mp.dict_info(
            creator=creator, producer=producer, creation_date=creation_date, mod_date=mod_date
        )
    )
    for page_num, content_num, text in zip(pages, contents, page_texts, strict=True):
        objects[page_num] = mp.dict_page(
            parent_ref=2, contents_ref=content_num, font_refs={"F1": font}
        )
        objects[content_num] = mp.stream_content([text])

    if metadata is not None:
        objects[metadata] = mp.stream_xmp(
            create_date=xmp_create_date,
            modify_date=xmp_modify_date,
            metadata_date=xmp_modify_date,
            creator_tool=creator or "",
            document_id="00000000-0000-0000-0000-000000000001",
            instance_id="00000000-0000-0000-0000-000000000001",
        )

    state = mp.write_pdf(out, objects, root=1, info=None if empty_info else info, id_pair=id_pair)
    return _Documento(
        state=state, pages=pages, contents=contents, font=font, info=info, metadata=metadata
    )


def _jpeg_solido(width: int, height: int, cor: tuple[int, int, int]) -> bytes:
    img = Image.new("RGB", (width, height), cor)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return buf.getvalue()


def _identidade_assinatura() -> selfsigned.SelfSignedIdentity:
    return selfsigned.generate()


def _assinar(base_path: Path, signed_path: Path, *, field_name: str = "Signature1") -> None:
    """Assina `base_path` com um certificado autoassinado descartavel e grava em `signed_path`.

    So exercita a integridade estrutural da assinatura (spec 9.5) -- nenhuma
    validacao de confianca e feita nem seria relevante aqui.
    """
    identity = _identidade_assinatura()
    cert_der = identity.certificate.public_bytes(serialization.Encoding.DER)
    key_der = identity.private_key.private_bytes(
        serialization.Encoding.DER,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    asn1_cert = asn1_x509.Certificate.load(cert_der)
    asn1_key = asn1_keys.PrivateKeyInfo.load(key_der)
    store = SimpleCertificateStore()  # type: ignore[no-untyped-call]  # pyhanko_certvalidator sem anotacoes aqui
    store.register(asn1_cert)
    signer = signers.SimpleSigner(signing_cert=asn1_cert, signing_key=asn1_key, cert_registry=store)

    with open(base_path, "rb") as inf:
        writer = IncrementalPdfFileWriter(inf)
        out = signers.sign_pdf(
            writer,
            signers.PdfSignatureMetadata(field_name=field_name),
            signer=signer,
        )
        signed_path.write_bytes(out.getvalue())


# ---------------------------------------------------------------------------
# Categoria 1 -- atualizacao incremental sobrescrevendo objeto de pagina
# (STRU-001, STRU-002, STRU-005)
# ---------------------------------------------------------------------------


def cenario_revisao_pagina_alterada(dest: Path) -> Cenario:
    nome = "stru_revisao_pagina2_alterada.pdf"
    doc = _documento_base(
        dest / nome, page_texts=["PAGINA 1", "PAGINA 2 ORIGINAL", "PAGINA 3"]
    )
    doc.state.append_revision(
        {doc.contents[1]: mp.stream_content(["PAGINA 2 ALTERADA APOS A CRIACAO"])},
        new_info=doc.info,
    )
    return Cenario(
        arquivo=nome,
        categoria="atualizacao_incremental_sobrescrevendo_objeto_pagina",
        descricao="Revisao unica (2 EOFs) sobrescreve o content stream da pagina 2.",
        regras_esperadas=["STRU-001", "STRU-002", "STRU-005"],
    )


def cenario_revisao_multipla(dest: Path) -> Cenario:
    nome = "stru_revisao_multipla_pagina3.pdf"
    doc = _documento_base(dest / nome, page_texts=["PAGINA 1", "PAGINA 2", "PAGINA 3 ORIGINAL"])
    doc.state.append_revision(
        {doc.contents[2]: mp.stream_content(["PAGINA 3 - SEGUNDA VERSAO"])}, new_info=doc.info
    )
    doc.state.append_revision(
        {doc.contents[2]: mp.stream_content(["PAGINA 3 - TERCEIRA VERSAO"])}, new_info=doc.info
    )
    return Cenario(
        arquivo=nome,
        categoria="atualizacao_incremental_sobrescrevendo_objeto_pagina",
        descricao="Tres revisoes (3 EOFs); a pagina 3 muda de conteudo a cada uma.",
        regras_esperadas=["STRU-001", "STRU-002", "STRU-005"],
    )


def cenario_revisao_sem_divergencia_de_conteudo(dest: Path) -> Cenario:
    nome = "stru_revisao_apenas_metadados.pdf"
    doc = _documento_base(dest / nome, page_texts=["PAGINA 1", "PAGINA 2", "PAGINA 3"])
    novo_mod = _CREATION_PADRAO + timedelta(days=120)
    doc.state.append_revision(
        {
            doc.info: mp.dict_info(
                creator="Microsoft Word", producer="Microsoft Word",
                creation_date=_CREATION_PADRAO, mod_date=novo_mod,
            )
        },
        new_info=doc.info,
    )
    return Cenario(
        arquivo=nome,
        categoria="atualizacao_incremental_sobrescrevendo_objeto_pagina",
        descricao=(
            "Revisao unica que so resalva o Info (ModDate), sem alterar conteudo de "
            "nenhuma pagina -- objeto sobrescrito existe, mas sem divergencia de pagina."
        ),
        regras_esperadas=["STRU-001", "STRU-005"],
        observacoes="Caso de controle: STRU-002 NAO deve disparar aqui (sem content_divergence).",
    )


# ---------------------------------------------------------------------------
# Categoria 2 -- pagina inserida / removida / substituida em revisao posterior
# (STRU-013)
# ---------------------------------------------------------------------------


def cenario_pagina_inserida(dest: Path) -> Cenario:
    nome = "stru_pagina_inserida_revisao2.pdf"
    doc = _documento_base(dest / nome, page_texts=["PAGINA 1", "PAGINA 2", "PAGINA 3"])
    nova_pagina, novo_conteudo = 100, 101
    doc.state.append_revision(
        {
            2: mp.dict_pages([*doc.pages, nova_pagina]),
            nova_pagina: mp.dict_page(
                parent_ref=2, contents_ref=novo_conteudo, font_refs={"F1": doc.font}
            ),
            novo_conteudo: mp.stream_content(["PAGINA 4 - ACRESCENTADA NA REVISAO 2"]),
        },
        new_info=doc.info,
    )
    return Cenario(
        arquivo=nome,
        categoria="pagina_inserida_removida_substituida",
        descricao="Pagina 4 acrescentada em atualizacao incremental posterior (Kids cresce).",
        regras_esperadas=["STRU-001", "STRU-013"],
    )


def cenario_pagina_removida(dest: Path) -> Cenario:
    nome = "stru_pagina_removida_revisao2.pdf"
    doc = _documento_base(
        dest / nome, page_texts=["PAGINA 1", "PAGINA 2", "PAGINA 3", "PAGINA 4"]
    )
    doc.state.append_revision({2: mp.dict_pages(doc.pages[:3])}, new_info=doc.info)
    return Cenario(
        arquivo=nome,
        categoria="pagina_inserida_removida_substituida",
        descricao="Pagina 4 removida de /Kids em atualizacao incremental posterior.",
        regras_esperadas=["STRU-001", "STRU-013"],
        observacoes=(
            "Remocao nao cria pagina com created_in_revision>1; mantido no corpus como "
            "cenario de referencia para a categoria da spec 20.3.1 -- ajustar gabarito "
            "no MVP5 se a regra tal como implementada nao disparar aqui."
        ),
    )


def cenario_pagina_substituida(dest: Path) -> Cenario:
    nome = "stru_pagina_substituida_revisao2.pdf"
    doc = _documento_base(dest / nome, page_texts=["PAGINA 1", "PAGINA 2", "PAGINA 3"])
    nova_pagina, novo_conteudo = 100, 101
    kids_novos = [doc.pages[0], nova_pagina, doc.pages[2]]
    doc.state.append_revision(
        {
            2: mp.dict_pages(kids_novos),
            nova_pagina: mp.dict_page(
                parent_ref=2, contents_ref=novo_conteudo, font_refs={"F1": doc.font}
            ),
            novo_conteudo: mp.stream_content(["PAGINA 2 - SUBSTITUIDA POR OBJETO NOVO"]),
        },
        new_info=doc.info,
    )
    return Cenario(
        arquivo=nome,
        categoria="pagina_inserida_removida_substituida",
        descricao=(
            "Pagina 2 substituida: /Kids passa a apontar para um objeto de pagina novo "
            "(o antigo fica orfao), criado somente na revisao 2."
        ),
        regras_esperadas=["STRU-001", "STRU-004", "STRU-013"],
    )


# ---------------------------------------------------------------------------
# Categoria 3 -- metadados removidos (total e seletivo)
# (META-007, META-008)
# ---------------------------------------------------------------------------


def cenario_metadados_ausentes_totalmente(dest: Path) -> Cenario:
    nome = "meta_sem_metadados.pdf"
    _documento_base(
        dest / nome,
        page_texts=["PAGINA 1", "PAGINA 2"],
        creator=None,
        producer=None,
        creation_date=None,
        mod_date=None,
        empty_info=True,
    )
    return Cenario(
        arquivo=nome,
        categoria="metadados_removidos",
        descricao="Nenhum campo DocInfo e nenhum XMP -- ausencia total de metadados.",
        regras_esperadas=["META-007"],
        observacoes="Nao deve penalizar o score (Informativa) -- caso de controle.",
    )


def cenario_metadados_removidos_seletivamente(dest: Path) -> Cenario:
    nome = "meta_limpeza_seletiva.pdf"
    _documento_base(
        dest / nome,
        page_texts=["PAGINA 1", "PAGINA 2"],
        creator="Microsoft Word",
        with_xmp=True,
        empty_info=True,
    )
    return Cenario(
        arquivo=nome,
        categoria="metadados_removidos",
        descricao="DocInfo vazio mas XMP presente -- limpeza seletiva (so um conjunto removido).",
        regras_esperadas=["META-008"],
    )


# ---------------------------------------------------------------------------
# Categoria 4 -- datas adulteradas e fusos horarios
# (META-002, META-003, META-004, META-011, META-012)
# ---------------------------------------------------------------------------


def cenario_moddate_anterior_a_creation(dest: Path) -> Cenario:
    nome = "meta_moddate_anterior_creation.pdf"
    _documento_base(
        dest / nome,
        page_texts=["PAGINA 1"],
        creation_date=_CREATION_PADRAO,
        mod_date=_CREATION_PADRAO - timedelta(days=10),
    )
    return Cenario(
        arquivo="meta_moddate_anterior_creation.pdf",
        categoria="datas_adulteradas",
        descricao="ModDate 10 dias anterior a CreationDate.",
        regras_esperadas=["META-002"],
    )


def cenario_data_criacao_futura(dest: Path) -> Cenario:
    nome = "meta_data_criacao_futura.pdf"
    futuro = datetime.now(TZ_BRT) + timedelta(days=365)
    _documento_base(dest / nome, page_texts=["PAGINA 1"], creation_date=futuro, mod_date=futuro)
    return Cenario(
        arquivo=nome,
        categoria="datas_adulteradas",
        descricao="CreationDate um ano no futuro em relacao a data de geracao do corpus.",
        regras_esperadas=["META-012"],
    )


def cenario_xmp_modifydate_diverge(dest: Path) -> Cenario:
    nome = "meta_xmp_modifydate_diverge.pdf"
    _documento_base(
        dest / nome,
        page_texts=["PAGINA 1"],
        with_xmp=True,
        mod_date=_CREATION_PADRAO + timedelta(days=1),
        xmp_modify_date=_CREATION_PADRAO + timedelta(days=30),
    )
    return Cenario(
        arquivo=nome,
        categoria="datas_adulteradas",
        descricao="XMP ModifyDate diverge de DocInfo ModDate em mais de 60s (29 dias).",
        regras_esperadas=["META-003"],
    )


def cenario_xmp_createdate_diverge(dest: Path) -> Cenario:
    nome = "meta_xmp_createdate_diverge.pdf"
    _documento_base(
        dest / nome,
        page_texts=["PAGINA 1"],
        with_xmp=True,
        creation_date=_CREATION_PADRAO,
        xmp_create_date=_CREATION_PADRAO - timedelta(days=7),
    )
    return Cenario(
        arquivo=nome,
        categoria="datas_adulteradas",
        descricao="XMP CreateDate diverge de DocInfo CreationDate em mais de 60s (7 dias).",
        regras_esperadas=["META-004"],
    )


def cenario_fusos_horarios_inconsistentes(dest: Path) -> Cenario:
    nome = "meta_fusos_inconsistentes.pdf"
    criacao_brt = _CREATION_PADRAO
    xmp_utc = datetime(
        criacao_brt.year, criacao_brt.month, criacao_brt.day,
        criacao_brt.hour, criacao_brt.minute, criacao_brt.second, tzinfo=TZ_UTC,
    )
    _documento_base(
        dest / nome,
        page_texts=["PAGINA 1"],
        with_xmp=True,
        creation_date=criacao_brt,
        xmp_create_date=xmp_utc,
        xmp_modify_date=xmp_utc,
    )
    return Cenario(
        arquivo=nome,
        categoria="datas_adulteradas",
        descricao="DocInfo em -03:00 e XMP com os mesmos digitos de hora, mas em UTC.",
        regras_esperadas=["META-011"],
    )


# ---------------------------------------------------------------------------
# Categoria 5 -- par /ID do trailer divergente (META-013)
# ---------------------------------------------------------------------------


def cenario_par_id_divergente(dest: Path) -> Cenario:
    nome = "meta_par_id_divergente.pdf"
    _documento_base(
        dest / nome,
        page_texts=["PAGINA 1"],
        id_pair=(b"\x11" * 16, b"\x22" * 16),
    )
    return Cenario(
        arquivo=nome,
        categoria="par_id_divergente",
        descricao="Trailer com /ID[0] != /ID[1] logo na unica revisao do arquivo.",
        regras_esperadas=["META-013"],
    )


# ---------------------------------------------------------------------------
# Categoria 6 -- imagem sobreposta a regiao de texto (IMG-005, IMG-008)
# ---------------------------------------------------------------------------


def cenario_imagem_sobre_texto_desde_criacao(dest: Path) -> Cenario:
    nome = "img_sobreposta_desde_criacao.pdf"
    out = dest / nome
    jpeg = _jpeg_solido(200, 60, (255, 255, 0))
    objects: dict[int, bytes] = {
        1: mp.dict_catalog(2),
        2: mp.dict_pages([3]),
        3: mp.dict_page(
            parent_ref=2, contents_ref=5, font_refs={"F1": 6}, xobject_refs={"Im1": 7}
        ),
        5: mp.stream_content_with_image(
            ["CLAUSULA 4 - VALOR DO CONTRATO: R$ 10.000,00"],
            image_name="Im1",
            image_bbox=(72, 660, 200, 60),
        ),
        6: mp.dict_font_named("Helvetica"),
        7: mp.dict_image_jpeg(jpeg, width=200, height=60),
        8: mp.dict_info(creator="Microsoft Word", producer="Microsoft Word"),
    }
    mp.write_pdf(out, objects, root=1, info=8)
    return Cenario(
        arquivo=nome,
        categoria="imagem_sobreposta_a_texto",
        descricao="Imagem cobrindo uma linha de texto, presente desde a criacao (1 revisao).",
        regras_esperadas=["IMG-005"],
    )


def cenario_imagem_inserida_apos_criacao(dest: Path) -> Cenario:
    nome = "img_inserida_revisao2_sobre_texto.pdf"
    out = dest / nome
    doc = _documento_base(
        out, page_texts=["CLAUSULA 4 - VALOR DO CONTRATO: R$ 10.000,00", "PAGINA 2"]
    )
    jpeg = _jpeg_solido(200, 60, (255, 255, 0))
    imagem_obj = 100
    doc.state.append_revision(
        {
            doc.pages[0]: mp.dict_page(
                parent_ref=2,
                contents_ref=doc.contents[0],
                font_refs={"F1": doc.font},
                xobject_refs={"Im1": imagem_obj},
            ),
            doc.contents[0]: mp.stream_content_with_image(
                ["CLAUSULA 4 - VALOR DO CONTRATO: R$ 10.000,00"],
                image_name="Im1",
                image_bbox=(72, 660, 200, 60),
            ),
            imagem_obj: mp.dict_image_jpeg(jpeg, width=200, height=60),
        },
        new_info=doc.info,
    )
    return Cenario(
        arquivo=nome,
        categoria="imagem_sobreposta_a_texto",
        descricao="Imagem cobrindo texto so aparece na revisao 2 (nao existia na revisao 1).",
        regras_esperadas=["STRU-001", "IMG-005", "IMG-008"],
    )


def cenario_imagem_repetida_rodape_mitigada(dest: Path) -> Cenario:
    nome = "img_rodape_repetido_todas_paginas.pdf"
    out = dest / nome
    jpeg = _jpeg_solido(150, 40, (200, 200, 200))
    n_paginas = 3
    pages = list(range(3, 3 + n_paginas))
    contents = list(range(3 + n_paginas, 3 + 2 * n_paginas))
    font = 3 + 2 * n_paginas
    info = font + 1
    imagem_obj = info + 1

    objects: dict[int, bytes] = {
        1: mp.dict_catalog(2),
        2: mp.dict_pages(pages),
        font: mp.dict_font_named("Helvetica"),
        info: mp.dict_info(creator="Microsoft Word", producer="Microsoft Word"),
        imagem_obj: mp.dict_image_jpeg(jpeg, width=150, height=40),
    }
    for i, (page_num, content_num) in enumerate(zip(pages, contents, strict=True), start=1):
        objects[page_num] = mp.dict_page(
            parent_ref=2, contents_ref=content_num, font_refs={"F1": font},
            xobject_refs={"Im1": imagem_obj},
        )
        objects[content_num] = mp.stream_content_with_image(
            [f"PAGINA {i} DE {n_paginas}"], image_name="Im1", image_bbox=(72, 40, 150, 40)
        )
    mp.write_pdf(out, objects, root=1, info=info)
    return Cenario(
        arquivo=nome,
        categoria="imagem_sobreposta_a_texto",
        descricao=(
            "Mesma imagem, mesma posicao, em todas as paginas -- padrao de marca d'agua/rodape."
        ),
        regras_esperadas=["IMG-005"],
        observacoes="Candidato ao mitigador MIT-03 (rebaixa de Alta para Baixa).",
    )


# ---------------------------------------------------------------------------
# Categoria 7 -- segundo subset da mesma fonte base (FONT-003)
# ---------------------------------------------------------------------------


def cenario_subset_duplicado_mesma_fonte(dest: Path) -> Cenario:
    nome = "font_subset_duplicado.pdf"
    out = dest / nome
    n = 7
    pages = list(range(3, 3 + n))
    contents = list(range(3 + n, 3 + 2 * n))
    font_principal, font_subset_b, info = 3 + 2 * n, 3 + 2 * n + 1, 3 + 2 * n + 2

    objects: dict[int, bytes] = {
        1: mp.dict_catalog(2),
        2: mp.dict_pages(pages),
        font_principal: mp.dict_font_named("ABCDEF+Helvetica"),
        font_subset_b: mp.dict_font_named("GHIJKL+Helvetica"),
        info: mp.dict_info(creator="Microsoft Word", producer="Microsoft Word"),
    }
    for i, (page_num, content_num) in enumerate(zip(pages, contents, strict=True), start=1):
        usa_subset_b = i == n  # so a ultima pagina usa o segundo subset
        font_ref = font_subset_b if usa_subset_b else font_principal
        objects[page_num] = mp.dict_page(
            parent_ref=2, contents_ref=content_num, font_refs={"F1": font_ref}
        )
        objects[content_num] = mp.stream_content([f"PAGINA {i} DE {n}"])
    mp.write_pdf(out, objects, root=1, info=info)
    return Cenario(
        arquivo=nome,
        categoria="subset_duplicado_mesma_fonte",
        descricao=(
            "Helvetica incorporada com dois subset tags distintos (ABCDEF/GHIJKL); "
            "o segundo so aparece na ultima pagina de 7."
        ),
        regras_esperadas=["FONT-001", "FONT-003"],
    )


# ---------------------------------------------------------------------------
# Categoria 8 -- merge de dois documentos distintos (FONT-003, PROC-003)
# ---------------------------------------------------------------------------


def cenario_merge_dois_documentos(dest: Path) -> Cenario:
    nome = "merge_dois_documentos.pdf"
    out = dest / nome
    pages = [3, 4, 5, 6]
    contents = [7, 8, 9, 10]
    font_a, font_b, info = 11, 12, 13

    objects: dict[int, bytes] = {
        1: mp.dict_catalog(2),
        2: mp.dict_pages(pages),
        font_a: mp.dict_font_named("AAAAAA+Calibri"),
        font_b: mp.dict_font_named("BBBBBB+Calibri"),
        # Producer de editor de PDF, Creator de suite de escritorio: par incompativel
        # (META-005/META-006/PROC-003), tipico de um "combinar arquivos" no Acrobat.
        info: mp.dict_info(creator="Microsoft Word", producer="Adobe Acrobat"),
    }
    textos = [
        "DOCUMENTO A - PAGINA 1", "DOCUMENTO A - PAGINA 2",
        "DOCUMENTO B - PAGINA 1", "DOCUMENTO B - PAGINA 2",
    ]
    for i, (page_num, content_num, texto) in enumerate(zip(pages, contents, textos, strict=True)):
        font_ref = font_a if i < 2 else font_b
        objects[page_num] = mp.dict_page(
            parent_ref=2, contents_ref=content_num, font_refs={"F1": font_ref}
        )
        objects[content_num] = mp.stream_content([texto])
    mp.write_pdf(out, objects, root=1, info=info)
    return Cenario(
        arquivo=nome,
        categoria="merge_dois_documentos",
        descricao=(
            "Duas metades de origem distinta (fontes AAAAAA+/BBBBBB+Calibri diferentes) "
            "combinadas num unico arquivo, com Producer de editor sobre Creator de suite."
        ),
        regras_esperadas=["META-005", "META-006", "FONT-003", "PROC-003"],
    )


# ---------------------------------------------------------------------------
# Categoria 9 -- xref corrompido exigindo reconstrucao (STRU-003)
# ---------------------------------------------------------------------------


def cenario_xref_palavra_chave_corrompida(dest: Path) -> Cenario:
    nome = "stru_xref_palavra_chave_corrompida.pdf"
    out = dest / nome
    doc = _documento_base(out, page_texts=["PAGINA 1", "PAGINA 2"])
    data = bytearray(doc.state.buffer)
    idx = data.find(b"xref\n0 ")
    if idx == -1:
        raise AssertionError("marcador xref nao encontrado no buffer gerado")
    data[idx : idx + 4] = b"xrof"
    out.write_bytes(data)
    return Cenario(
        arquivo=nome,
        categoria="xref_corrompido",
        descricao="Palavra-chave 'xref' corrompida para 'xrof' -- qpdf precisa reconstruir.",
        regras_esperadas=["STRU-003", "STRU-011"],
    )


def cenario_xref_ausente_truncado(dest: Path) -> Cenario:
    nome = "stru_xref_ausente_truncado.pdf"
    out = dest / nome
    doc = _documento_base(out, page_texts=["PAGINA 1", "PAGINA 2"])
    truncado = bytes(doc.state.buffer)[: doc.state.xref_offset]
    out.write_bytes(truncado)
    return Cenario(
        arquivo=nome,
        categoria="xref_corrompido",
        descricao="Arquivo truncado antes do xref -- sem xref, trailer, startxref nem %%EOF.",
        regras_esperadas=["STRU-003", "STRU-011"],
    )


# ---------------------------------------------------------------------------
# Categoria 10 -- assinar e depois alterar (SIG-003, SIG-004, SIG-005)
# ---------------------------------------------------------------------------


def cenario_assinado_alterado_depois(dest: Path) -> Cenario:
    nome = "sig_assinado_alterado_depois.pdf"
    base = dest / f"_tmp_base_{nome}"
    out = dest / nome
    doc = _documento_base(base, page_texts=["PAGINA 1", "PAGINA 2 ORIGINAL"])
    _assinar(base, out)
    base.unlink(missing_ok=True)

    state = mp.state_from_existing_pdf(out, root=doc.state.root, info=doc.info)
    state.append_revision(
        {doc.contents[1]: mp.stream_content(["PAGINA 2 - REESCRITA APOS A ASSINATURA"])}
    )
    return Cenario(
        arquivo=nome,
        categoria="assinar_e_alterar",
        descricao=(
            "Documento assinado e, em revisao posterior, o conteudo da pagina 2 e "
            "reescrito -- alteracao nao benigna apos a assinatura."
        ),
        regras_esperadas=["SIG-004", "SIG-005"],
        observacoes="benign:false esperado em changes_after; docmdp padrao (FILL_FORMS).",
    )


def cenario_assinado_alteracao_benigna(dest: Path) -> Cenario:
    nome = "sig_assinado_alteracao_benigna.pdf"
    base = dest / f"_tmp_base_{nome}"
    out = dest / nome
    doc = _documento_base(base, page_texts=["PAGINA 1", "PAGINA 2"])
    _assinar(base, out)
    base.unlink(missing_ok=True)

    novo_mod = _CREATION_PADRAO + timedelta(days=1)
    state = mp.state_from_existing_pdf(out, root=doc.state.root, info=doc.info)
    state.append_revision(
        {
            doc.info: mp.dict_info(
                creator="Microsoft Word", producer="Microsoft Word",
                creation_date=_CREATION_PADRAO, mod_date=novo_mod,
            )
        }
    )
    return Cenario(
        arquivo=nome,
        categoria="assinar_e_alterar",
        descricao=(
            "Documento assinado e, em revisao posterior, so o Info (ModDate) e "
            "resalvo -- nenhuma pagina muda de conteudo."
        ),
        regras_esperadas=["SIG-005"],
        observacoes=(
            "Caso de controle para SIG-004: mudanca apos assinatura sem alterar "
            "conteudo de pagina deveria classificar como benign:true (Alta, nao Critica)."
        ),
    )


def cenario_assinado_conteudo_corrompido(dest: Path) -> Cenario:
    nome = "sig_assinado_conteudo_corrompido.pdf"
    base = dest / f"_tmp_base_{nome}"
    out = dest / nome
    _documento_base(base, page_texts=["PAGINA 1 - TEXTO ORIGINAL", "PAGINA 2"])
    _assinar(base, out)
    base.unlink(missing_ok=True)

    data = bytearray(out.read_bytes())
    alvo = b"PAGINA 1 - TEXTO ORIGINAL"
    idx = data.find(alvo)
    if idx == -1:
        raise AssertionError("texto alvo nao encontrado no PDF assinado")
    substituto = b"PAGINA 1 - TEXTO ALTERADO"  # mesmo tamanho em bytes, ByteRange nao muda
    assert len(substituto) == len(alvo)
    data[idx : idx + len(alvo)] = substituto
    out.write_bytes(data)

    return Cenario(
        arquivo=nome,
        categoria="assinar_e_alterar",
        descricao=(
            "Byte a byte, dentro da faixa ja assinada, o texto da pagina 1 e trocado "
            "sem alterar o tamanho do arquivo -- rompe o hash sem mudar o ByteRange."
        ),
        regras_esperadas=["SIG-003"],
        observacoes="covers_whole_file permanece verdadeiro; so o digest deixa de conferir.",
    )


# ---------------------------------------------------------------------------
# Registro de todos os cenarios
# ---------------------------------------------------------------------------

TODOS_OS_CENARIOS = [
    cenario_revisao_pagina_alterada,
    cenario_revisao_multipla,
    cenario_revisao_sem_divergencia_de_conteudo,
    cenario_pagina_inserida,
    cenario_pagina_removida,
    cenario_pagina_substituida,
    cenario_metadados_ausentes_totalmente,
    cenario_metadados_removidos_seletivamente,
    cenario_moddate_anterior_a_creation,
    cenario_data_criacao_futura,
    cenario_xmp_modifydate_diverge,
    cenario_xmp_createdate_diverge,
    cenario_fusos_horarios_inconsistentes,
    cenario_par_id_divergente,
    cenario_imagem_sobre_texto_desde_criacao,
    cenario_imagem_inserida_apos_criacao,
    cenario_imagem_repetida_rodape_mitigada,
    cenario_subset_duplicado_mesma_fonte,
    cenario_merge_dois_documentos,
    cenario_xref_palavra_chave_corrompida,
    cenario_xref_ausente_truncado,
    cenario_assinado_alterado_depois,
    cenario_assinado_alteracao_benigna,
    cenario_assinado_conteudo_corrompido,
]
