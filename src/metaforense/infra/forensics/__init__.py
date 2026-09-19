"""Análises forenses que alimentam os domínios novos do MND (DEC-10, DEC-11).

Cada módulo aqui constrói um domínio: procedência, coerência interna,
geometria/oclusão e tipografia. Tudo com pikepdf, pdfplumber, Pillow e
fontTools -- bibliotecas que já estavam no ambiente, sem dependência nova e
sem acesso à rede.
"""
