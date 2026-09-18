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

## DEC-04 — Escopo do processo mudou: solução completa de uma vez, sem gating por MVP

**Data:** 18/09/2026

**Contexto:** os MVPs 0–8 da spec (§21) previam construção incremental com corpus de calibração completo, aprovação explícita entre etapas e testes por regra contra gabaritos. O responsável decidiu, por limitação técnica na produção do corpus completo (faltam os documentos assinados ICP-Brasil/Gov.br e o PDF de sistema interno), pular o processo faseado e construir a solução inteira de uma vez, para ser homologada com testes reais e só então empacotada em executável.

**Decisão:** construir todas as camadas (domínio completo com as 54 regras e motor de score, infraestrutura — executores/parsers/normalizador/revisões/renderização —, orquestrador e interface) numa única passagem, sem esperar corpus de calibração completo. A calibração fina dos pesos/limiares (spec 20.3.3) fica para depois da homologação, quando houver mais documentos reais para comparar. Testes automatizados cobrem a mecânica dos motores (regras, score) e casos representativos, não as 54 regras exaustivamente uma a uma como prescrito no MVP 5.

**Por quê:** decisão expressa do responsável pelo projeto.

**Impacto:** o `Structure.pages` (necessário para STRU-013) e o `Images` com campos pré-computados (`size_outliers`, `pages_com_contagem_anomala` etc.) são extensões ao MND descrito na spec — necessárias porque as condições de algumas regras (9.2, 9.4) referenciam dados que a spec não modela explicitamente na estrutura JSON de exemplo (§7.3.2, §7.3.5). Documentado nos próprios arquivos do MND.

---

## DEC-05 — META-008 restrita a uma direção da fórmula original (evita falso positivo massivo)

**Data:** 18/09/2026

**Contexto:** a spec define META-008 como `docinfo_empty != (not xmp_present)` — um XOR entre "DocInfo vazio" e "XMP ausente". Testando essa fórmula literal contra um MND de documento comum (DocInfo presente com Creator/Producer, sem XMP — o caso mais frequente de PDF gerado por Word, sistemas internos, etc.), a condição dispara, porque `docinfo_empty=False` e `not xmp_present=True` são diferentes. Isso classificaria como "limpeza seletiva de metadados" praticamente todo PDF que nunca teve XMP, o que não é o que a regra pretende (mensagem: "Parte dos metadados foi removida, parte permaneceu"; falso positivo esperado: "ferramentas de anonimização removem apenas um dos conjuntos" — pressupõe que os dois conjuntos existiram e um foi removido, não que um nunca existiu).

**Decisão:** a condição implementada é `docinfo_empty and xmp_present` — dispara apenas quando o DocInfo foi esvaziado **mas o XMP permanece presente**. É o sinal mais específico de remoção seletiva: se uma ferramenta se deu ao trabalho de escrever XMP, normalmente também escreve DocInfo coerente; um DocInfo vazio ao lado de um XMP presente indica limpeza deliberada, não ausência original. O sentido inverso (XMP ausente, DocInfo presente) não dispara mais — é a configuração mais comum entre PDFs legítimos e não é evidência de limpeza seletiva por si só.

**Por quê:** correção de defeito de lógica encontrado por teste automatizado (`test_documento_limpo_nao_dispara_regras_de_alteracao`) antes da homologação; não houve escolha alternativa razoável a pesar — a fórmula literal contradiz a própria descrição e o falso-positivo documentados pela regra.

**Reversível:** se a calibração com documentos reais (pós-homologação) mostrar que a direção inversa também é útil como sinal de baixa severidade, pode ser reintroduzida como uma regra separada ou com penalidade menor.

---
