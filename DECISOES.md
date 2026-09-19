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

## DEC-07 — Extrator de revisões deduplica por conteúdo (xref híbrido não é revisão)

**Data:** 18/09/2026

**Contexto:** testando o extrator interno de revisões (spec 11.7.2) contra `corpus/limpos/01_word_salvar.pdf` — um PDF real exportado pelo Word/Acrobat, sem qualquer edição posterior — a varredura literal de `%%EOF` encontrou **2** marcadores. Investigando, o segundo `%%EOF` fecha uma seção de trailer com `xref 0 0` (tabela clássica vazia) e `/Prev` + `/XRefStm` apontando para a mesma tabela/objetos da primeira seção — é um **arquivo de referência híbrida** (xref clássico + stream de xref, ISO 32000-1 §7.5.8.4), recurso comum em exportações do Word/Acrobat para compatibilidade com leitores antigos. As duas truncagens abrem com **exatamente o mesmo conteúdo de página** (mesmo hash). Seguindo a spec ao pé da letra, isso contaria como `structure.eof_count = 2`, disparando STRU-001 ("o arquivo guarda mais de uma versão de si mesmo") em praticamente todo PDF gerado por Word/Acrobat — falso positivo massivo, não um caso raro.

**Decisão:** `infra/revisions/extract.py` ganhou `revisoes_logicas()`, que processa as revisões brutas e **colapsa revisões consecutivas cujo conjunto de hashes de página é idêntico** ao da anterior. Essa lista deduplicada é a fonte de verdade tanto para `revisions.count`/`content_divergence` quanto para `structure.eof_count` — não a contagem bruta de `%%EOF`.

**Por quê:** encontrado por teste de integração rodando o extrator contra um documento real (não fizera diferença nos PDFs sintéticos, que não têm essa característica de xref híbrido). Sem essa correção, o eixo "Cobertura"/"Score" ficaria sistematicamente injusto com o tipo de PDF mais comum do mundo corporativo.

**Impacto:** o normalizador (build_mnd.py) deve sempre usar `revisoes_logicas()`, nunca `enumerar_revisoes()` bruto, como fonte de `eof_count`.

---

## DEC-08 — Atribuição da assinatura à revisão usa a lista bruta, não a deduplicada

**Data:** 18/09/2026

**Contexto:** testando `infra/executors/pyhanko_exec.py` contra o corpus sintético de assinatura, `revisions_after` sempre saía 0, mesmo em arquivos com edição comprovada após a assinatura. Causa: a própria assinatura não muda o conteúdo de nenhuma página (só acrescenta o dicionário de assinatura), então a revisão que a contém tem o mesmo hash de página da revisão anterior e é removida pela deduplicação do DEC-07 — quebrando o cálculo de "quantas revisões vieram depois da assinatura", que precisa da fronteira exata de bytes onde a assinatura termina.

**Decisão:** a atribuição da assinatura à sua revisão, e a contagem de `revisions_after`/`changes_after`, usam a lista de revisões **brutas processadas** (uma por `%%EOF` real, sem deduplicar), não `revisoes_logicas()`. A deduplicação por conteúdo continua sendo a fonte correta para `structure.eof_count`/`revisions.count` (STRU-001/002/013), mas não se aplica à análise de assinatura, que depende da posição literal de byte.

**Por quê:** encontrado testando contra os 3 cenários sintéticos de assinatura (corrompido / alterado depois / alteração benigna) e corrigido antes de prosseguir — sem essa correção, SIG-004 nunca dispararia.

---

## DEC-10 — Metodologia reformulada: três eixos, com procedência e coerência interna

**Data:** 18/09/2026

**Contexto:** homologação com uma conta de telefone visivelmente forjada (recriada no Canva, com valores editados por cima do original). A ferramenta classificou como **"Integridade elevada com observações", score 82**. Analisando o caso:

- O arquivo tem **uma única revisão**, nenhuma atualização incremental, nenhuma assinatura. Nenhuma regra de Classe A podia disparar, porque não existe "estado anterior" dentro do arquivo — o documento não foi adulterado, foi **fabricado do zero**.
- O `Producer`/`Creator` era **Canva**, e nenhuma ferramenta de design constava de `EDITORES_PDF` (a lista só tinha editores de PDF: Acrobat, Foxit, Nitro, Sejda…). O sinal mais forte do documento não tinha onde ser registrado.
- O documento continha evidência farta e verificável por máquina que o modelo não olhava: soma do detalhamento (112,19) divergente do total impresso (212,19); texto sobreposto a texto com o original ainda legível embaixo ("Cliente" sob "Identificação para debito"); itens datados de 2019 numa fatura de 2026; valor órfão no fluxo de conteúdo.

**Diagnóstico:** a metodologia respondia a uma pergunta só — *"este arquivo foi alterado depois de criado?"* —, que só tem resposta quando o falsificador edita um PDF existente. Contra a falsificação mais comum (recriar o documento do zero) o modelo é estruturalmente cego. A spec §1.5 registrava isso como limitação aceita; a homologação mostrou que não é aceitável.

**Decisão do responsável pelo projeto:** a análise passa a ter **três eixos independentes**, e a classificação é governada pelo **pior eixo**, não por uma média ou por um número único:

| Eixo | Pergunta |
|---|---|
| 1. Integridade estrutural | Foi alterado após a criação? (o que existe hoje) |
| 2. Procedência da produção | A origem é compatível com o que o documento afirma ser? |
| 3. Coerência interna | Os fatos que o documento afirma concordam entre si? |

Com isso, torna-se impossível um documento sair como "Integridade elevada" tendo procedência implausível: a tela passa a dizer "Procedência incompatível", reportando o eixo estrutural à parte — porque ele está correto, o arquivo de fato não foi adulterado após criado. São afirmações diferentes e devem ser ditas separadamente.

**Também aprovado:** declaração do tipo de documento na T1 (o analista informa o que o documento *deveria* ser), com "Não declarado" degradando o eixo de procedência de forma graciosa, nunca produzindo aprovação por ausência de dado (invariante 6).

---

## DEC-11 — Catálogo de indicadores forenses da literatura incorporado

**Data:** 18/09/2026

**Contexto:** o responsável forneceu um "Catálogo Consolidado de Indicadores Forenses em PDF" com 11 indicadores reconhecidos na literatura, para subsidiar as regras.

**Mapeamento contra o motor existente e a modelagem nova:**

| Indicador | Situação |
|---|---|
| META_001 (ModDate < CreationDate) | já coberto por META-002 |
| META_002 (Info × XMP) | já coberto por META-003/META-004 |
| INC_001 (múltiplos trailers) | já coberto por STRU-001 |
| SIG_001 (violabilidade do ByteRange) | já coberto por SIG-005 |
| IMG_001 (tabelas de quantização JPEG) | previsto na família de imagem |
| STR_001 (objetos órfãos) | regra STRU-004 existe; o normalizador não populava `orphan_objects` — lacuna a fechar |
| **XVAL_001** (produtor declarado × sintaxe interna) | **novo** — âncora do eixo de procedência |
| **ORIGIN_001** (discrepância de perfil base) | **novo** — fundamenta os perfis por tipo de documento, em JSON configurável |
| **TEXT_001** (oclusão visual de texto) | **novo** — é exatamente o caso do documento de homologação |
| **PROCESS_001** (lavagem via impressora virtual) | **novo** — refina PROC-002: impressora virtual isolada é benigna; combinada com perda de `/StructTreeRoot`, é indício forte |
| **META_003** (supressão de histórico XMP) | **novo** — inverso de META-009 |

**Decisão de ferramenta:** o catálogo cita PyMuPDF em vários indicadores. PyMuPDF permanece **descartado** (AGPL, spec D-13). Todas as capacidades atribuídas a ele no catálogo são obtidas com pdfplumber, pikepdf e fontTools, já presentes no ambiente — sem dependência nova, sem acesso à rede e sem impacto na distribuição.

---

## DEC-12 — Corpus sai do repositório, com reescrita de histórico

**Data:** 18/09/2026

**Contexto:** o corpus versionado incomodava na distribuição, e `corpus/limpos/10_extrato.pdf` é um extrato bancário pessoal do responsável, que ficou registrado no histórico do git.

**Decisão (autorizada pelo responsável):** remover `corpus/` do repositório por completo e **reescrever o histórico do git** para expurgar o documento pessoal. Como ainda não existe remoto configurado, a reescrita é segura e sem efeito colateral para terceiros.

**No lugar:** as fixtures de teste passam a ser geradas programaticamente em diretório temporário durante a execução dos testes (reaproveitando `scripts/corpus_lib`), nunca versionadas. Documentos reais de teste ficam fora do repositório, em pasta coberta pelo `.gitignore`.

---

## DEC-09 — `metadata.ids` usa o par /ID do trailer (pikepdf), não xmpMM:DocumentID/InstanceID

**Data:** 18/09/2026

**Contexto:** na primeira versão do normalizador, `metadata.ids` (usado por META-013, "par /ID do trailer divergente") foi construído a partir de `xmpMM:DocumentID`/`xmpMM:InstanceID` do XMP -- por engano: são dois conceitos de PDF diferentes. O par `/ID` do trailer são dois valores hexadecimais no próprio dicionário trailer (o que META-013 pede); `xmpMM:DocumentID`/`InstanceID` são campos de metadados XMP usados por META-010, uma regra diferente. O ExifTool, além disso, não expõe o `/ID` do trailer em `-j` por padrão.

**Decisão:** `metadata.ids` agora é lido diretamente do trailer via pikepdf (`pdf.trailer["/ID"]`), numa função separada (`_ler_trailer_id`). META-010 continua usando `metadata.xmp["xmpMM:DocumentID"]`/`["xmpMM:InstanceID"]` do dicionário XMP, sem relação com `metadata.ids`.

**Por quê:** bug encontrado inspecionando a saída do normalizador contra um documento real antes da homologação.

---

## DEC-13 — Teste de fumaça do build exercita os motores, não só as versões

**Data:** 19/09/2026

**Contexto:** a spec §19.1 define o passo 7 como "executa o binário com `--health-check` e confere retorno 0". Na primeira execução do build, esse passo falhou porque o PyInstaller não copia `.dist-info` por conta própria e `importlib.metadata.version()` não encontrava `pikepdf`, `pyHanko` e `pypdfium2`. Corrigido com `--copy-metadata`. Mas a investigação expôs um problema maior: o health check original lia apenas a **versão declarada** das bibliotecas. Uma biblioteca pode ir para o pacote sem os arquivos de dado de que depende — falha clássica do PyInstaller — e passar nessa verificação. O defeito só apareceria quando o analista pedisse o relatório.

**Decisão:** `infra/diagnostics/selftest.py` executa os quatro motores in-process de ponta a ponta (pikepdf abre um PDF, ReportLab emite um PDF com Helvetica e acentuação, pypdfium2 rasteriza uma página, pyHanko lê o documento) sobre um PDF mínimo fabricado em memória. `--health-check` passa a retornar 0 apenas se as 6 ferramentas **e** os 4 motores responderem.

**Por quê:** o passo 7 da spec existe para provar que a distribuição funciona. Verificar número de versão não prova isso. O escopo do passo não mudou — mudou o que ele consegue detectar.

**Custo:** nenhum documento do usuário é tocado e nada vai para disco; o PDF de teste nasce e morre em `io.BytesIO`. O caminho de análise homologado não foi alterado — a mudança está só no diagnóstico.

---

## DEC-14 — A pilha HTTP do pyHanko vai para o pacote; invariantes seguem íntegras

**Data:** 19/09/2026

**Contexto:** ao gerar o `THIRD_PARTY_LICENSES.txt`, o fecho de dependências de runtime revelou `aiohttp`, `certifi`, `yarl`, `multidict`, `propcache`, `frozenlist`, `aiosignal` e `aiohappyeyeballs` — um cliente HTTP completo, puxado pelo pyHanko para validação de CRL/OCSP, que as invariantes 1 e 9 proíbem usar.

**Verificação feita:** `pyhanko.pdf_utils.reader` sozinho **não** importa `aiohttp`. Quem importa é `sig.evaluate_signature_coverage()`, que devolve um `SignatureCoverageLevel` definido em `pyhanko.sign.validation.status`. Bloquear o import quebra a aplicação; remover só o import de topo não adianta, porque a chamada de método carrega o módulo de qualquer forma.

**Decisão:** manter como está por ora. As invariantes não são violadas — nenhum caminho de execução do MetaForense abre socket, e `test_no_network` continua verde. O que existe é máquina de rede presente no pacote e nunca acionada.

**Saída disponível, se o responsável quiser endurecer isso:** `covers_whole_file` é, na prática, "o ByteRange termina no fim do arquivo" — cerca de 5 linhas que já temos os insumos para calcular (`byte_range[2] + byte_range[3]` contra o tamanho do arquivo, com a tolerância de 4 bytes já usada em `_TOLERANCIA_BYTE_RANGE`). Substituir a chamada ao pyHanko por esse cálculo removeria 8 pacotes do pacote distribuído e tornaria a invariante 9 **estrutural**, não apenas comportamental. Não foi feito porque altera o comportamento de uma análise já homologada, e isso é decisão do responsável, não do implementador.

---

## DEC-15 — Eixo cego não pontua; tipo declarado passa a ser obrigatório

**Data:** 19/09/2026

**Contexto:** o relatório de homologação do `CONTA DE TELEFONE.pdf`, emitido pela aplicação, trouxe "Tipo declarado: Não declarado" e, no eixo de Procedência, **score 100 com a leitura "Procedência coerente, com observações"** — sobre um documento cuja seção de metadados, na página seguinte do mesmo relatório, informa "Criado por Canva". Três defeitos distintos convergiram:

1. **Bug de UI (causa imediata).** `TipoDocumento` herda de `str`. O Qt guarda o dado do item do `QComboBox` como QVariant e `currentData()` devolve a string `"fatura_consumo"`, não o membro do enum. A propriedade `tipo_declarado` fazia `isinstance(dados, TipoDocumento)` e caía no fallback `NAO_DECLARADO`. **A escolha do analista era descartada em silêncio** — nenhuma análise feita pela interface jamais usou o tipo declarado.
2. **Eixo cego reportando aprovação.** Sem o tipo, 6 das 8 regras de procedência ficam `NAO_AVALIADA`. As duas restantes não dispararam, a aritmética do score leu isso como 100 e o cap de faixa da DEC-10 apenas ajustou o texto. Invariante 6 violada na prática: dado ausente virou aprovação.
3. **Fato conhecido e silenciado.** A classe do produtor é legível do metadado com ou sem tipo declarado. A aplicação sabia que o documento veio do Canva e não dizia nada na lista de achados.

**Decisão (autorizada pelo responsável, com as duas recomendações aceitas):**

- **PROV-009**, nova regra sem dependência de tipo: dispara quando o produtor é de design gráfico e o perfil do tipo declarado não permite chamar isso de incompatível — exatamente "Não declarado" e "Outro". **Severidade Informativa, penalidade 0**: peça gráfica e material de divulgação são legitimamente feitos nessas ferramentas, e afirmar incompatibilidade sem saber o que o documento deveria ser seria afirmar mais do que a análise sustenta. A condição é escrita contra o perfil, não contra uma lista de tipos, para continuar correta se os perfis mudarem.
- **Regra de eixo:** regra de severidade CRÍTICA em `NAO_AVALIADA` cega o eixo. Se nada mais penalizou, o eixo sai como `NAO_AVALIADO`, sem score, com o motivo dizendo o que falta. Se algo penalizou, o eixo continua pontuando — esconder achado real atrás de "não avaliado" seria trocar um erro por outro — mas a faixa fica limitada a "moderada", nunca às duas faixas de tranquilidade. Achado informativo (penalidade 0) **não** resgata um eixo cego: contá-lo traria o 100 de volta com outra roupa.
- **T1:** `NAO_DECLARADO` sai do seletor, que passa a abrir num placeholder. O botão de seleção **e** o arrastar-e-soltar ficam bloqueados até o analista declarar — bloquear só o botão deixaria o drop como rota de fuga.

**Consequência sobre a homologação:** o teste feito pela interface rodou, por causa do defeito 1, sempre com "Não declarado" — ou seja, **sem o eixo de Procedência**. A validação que confirmou PROV-001 sobre o documento real foi a de console, com `--tipo fatura_consumo`. A homologação pela interface precisa ser refeita.

---
