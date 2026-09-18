# DECISOES.md — Divergências e decisões de implementação

Registro de pontos em que a especificação (`DOCUMENT_FORENSICS_SPEC.md`) foi ambígua, contraditória ou exigiu uma escolha não coberta explicitamente, decididos pelo responsável do projeto durante o desenvolvimento. Não confundir com a seção 23.1 da especificação, que registra as decisões tomadas **antes** da implementação.

---

## DEC-01 — Fluxo de PDF com senha de usuário (FA-01) simplificado, sem prompt de senha

**Data:** 18/09/2026

**Contexto:** a especificação (§5.2, FA-01) descreve que, ao encontrar um PDF protegido por senha de usuário, a tela T2 deveria pausar e solicitar a senha ao analista, prosseguindo com cobertura reduzida caso a senha não seja informada.

**Decisão:** a solução não implementa prompt interativo de usuário/senha. Um PDF protegido por senha de usuário é detectado e a análise segue diretamente pelo caminho "sem senha": domínios que dependem de conteúdo criptografado ficam `NAO_AVALIADA`, a cobertura é reduzida de acordo, e a interface informa o motivo — sem pausar a etapa T2 nem abrir campo de entrada de senha.

**Por quê:** decisão expressa do responsável pelo projeto ("essa solução não deve precisar de usuário e senha"), tomada em resposta ao risco levantado de que o mecanismo de pausa/retomada do worker thread para coleta de senha não estava especificado e adicionaria complexidade de sincronização UI↔worker sem necessidade clara para o caso de uso primário (triagem por analista de prevenção a fraudes).

**Impacto:**
- `infra/intake` e `infra/executors` tratam PDF com senha de usuário como uma causa de indisponibilidade de domínio (mesma família de FA-02/FA-03: ferramenta/domínio indisponível), não como um estado que pausa o pipeline.
- T2 (Processamento) não precisa de um estado "aguardando senha" nem de campo de entrada de senha.
- Não afeta PDFs protegidos apenas por senha de proprietário (owner password) — esses continuam com suporte completo, conforme §1.6.

---

## DEC-02 — Ambiente de desenvolvimento em Python 3.13, não 3.12

**Data:** 18/09/2026

**Contexto:** a especificação (§6.5, §17.1) fixa `python = "3.12.*"` como stack aprovado, justificado como "ponto ótimo de disponibilidade de wheels". A máquina de desenvolvimento usada para este projeto tem apenas Python 3.13.2 instalado (`py -0p` não lista nenhum 3.12), e o `.venv/` já existente no repositório foi criado com 3.13.2.

**Decisão:** o projeto usa Python 3.13 no ambiente de desenvolvimento local, em vez de 3.12. `pyproject.toml` foi ajustado para `requires-python = ">=3.12,<3.14"` (em vez de `==3.12.*`) e `[tool.mypy] python_version = "3.13"`, para refletir o interpretador real usado.

**Por quê:** decisão expressa do responsável pelo projeto, ao ser consultado sobre instalar Python 3.12 separadamente versus seguir com o 3.13 já disponível — optou por não instalar 3.12 e prosseguir com 3.13.

**Impacto / risco assumido:** as dependências runtime (PySide6, pikepdf, pyHanko, pypdfium2, pdfplumber, Pillow, reportlab) e de build (PyInstaller) precisam ter wheels publicados para Python 3.13 no momento da instalação — serão verificadas na prática pelo `pip install -e ".[dev]"` do MVP 0. Se algum pacote ainda não publicar wheel para 3.13, essa etapa bloqueia até: (a) o pacote publicar suporte, (b) instalar Python 3.12 nesta máquina, ou (c) fixar uma versão mais antiga do pacote em questão — a decidir se o caso ocorrer. O build final para distribuição (§19) também passará a gerar o executável a partir do interpretador 3.13, não 3.12 como descrito na spec.

---

## DEC-03 — Comandos de `qpdf` e `pdffonts` divergem do texto da spec (versões reais instaladas)

**Data:** 18/09/2026

**Contexto:** a tabela de comandos da spec (§11.2) especifica `qpdf --json --json-key=objects --json-key=pages <cópia>` e `pdffonts -loc <cópia>`. Rodando `scripts/harvest_corpus.py` (MVP 0) contra o corpus real:

- `qpdf --json` na versão instalada (12.4.1) usa por padrão o formato JSON v2; as chaves `objects`/`objectinfo` citadas pela spec só existem no formato v1, e o comando falhava com `returncode=2` ("json keys 'objects' and 'objectinfo' are only valid for json version 1").
- `pdffonts` na versão instalada (Poppler 26.09.0) **não tem** a opção `-loc` — `pdffonts -h` não lista essa flag; o comando falhava com `returncode=99` (erro de sintaxe de linha de comando).

**Decisão (correção mecânica, sem alternativa de trade-off real):**
- `qpdf --json` passou a ser chamado como `qpdf --json=1 --json-key=objects --json-key=pages <cópia>`, forçando explicitamente o formato v1 que a spec pressupõe.
- `pdffonts -loc <cópia>` passou a ser `pdffonts <cópia>` (sem a flag). A saída padrão do `pdffonts` nesta versão traz nome, tipo, encoding, embedding e **object ID** de cada fonte, mas **não traz página de uso** — não existe, nesta versão do Poppler, uma flag que produza isso diretamente.

**Por quê:** ambas são correções técnicas de sintaxe de comando, não decisões de produto — não havia leitura alternativa razoável a pesar, por isso apliquei diretamente em vez de parar para consulta, registrando aqui por transparência.

**Ponto em aberto para o MVP 2/3 (normalizador):** como `pdffonts` não devolve página de uso por fonte, o campo `fonts.items[].pages` do MND (spec §7.3.4) — do qual dependem as regras FONT-001 (fonte em página única) e FONT-003's contexto de página — vai precisar de outra fonte de dado. Caminho mais provável: cruzar, via pikepdf, o dicionário `/Resources/Font` de cada página com o Object ID que o `pdffonts` reporta. Fica registrado aqui para não ser esquecido quando o normalizador for escrito.

---
