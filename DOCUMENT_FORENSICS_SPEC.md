# DOCUMENT_FORENSICS_SPEC.md

**MetaForense — Análise forense de metadados e integridade de documentos**

| | |
|---|---|
| **Produto** | MetaForense |
| **Versão da especificação** | 1.0 |
| **Data** | 18/09/2026 |
| **Responsável pelo projeto** | Jânio Heron Neves — Banco da Amazônia S.A. |
| **Status** | Aprovado para implementação |
| **Documento** | Especificação funcional e técnica oficial |

Este documento é a fonte única de verdade do projeto. Qualquer implementador — humano ou IA — deve seguir integralmente o que está aqui. Requisitos não podem ser alterados sem autorização expressa do responsável pelo projeto.

---

## SUMÁRIO

1. Visão do produto
2. Escopo
3. Princípios de projeto
4. Experiência do usuário
5. Fluxos
6. Arquitetura
7. Modelo Normalizado do Documento (MND)
8. Motor de regras
9. Catálogo de regras
10. Metodologia do Score de Integridade
11. Ferramentas forenses
12. Segurança, privacidade e ciclo de vida do dado
13. Relatório
14. Logs e modo diagnóstico
15. Tratamento de erros
16. Estrutura de pastas
17. Dependências
18. Instalação
19. Build e distribuição
20. Testes e corpus de calibração
21. Roadmap do MVP
22. Critérios de aceite
23. Anexos

---

# 1. VISÃO DO PRODUTO

## 1.1 Objetivo

Fornecer ao analista não técnico um panorama estruturado e legível sobre os metadados e a integridade estrutural de um documento PDF, reunindo em uma interface única a saída de ferramentas forenses de linha de comando que hoje exigem conhecimento especializado.

## 1.2 Problema que resolve

Quando um documento suspeito chega a uma área de análise (crédito, cadastro, prevenção a fraudes, auditoria, controles internos, jurídico), existem três caminhos ruins:

| Caminho atual | Limitação |
|---|---|
| Inspeção visual do PDF | Detecta apenas falsificações grosseiras; edição digital competente é invisível |
| Envio a serviço online de análise | Vazamento de documento com dados pessoais e sigilo bancário — inviável sob LGPD e sigilo bancário |
| Uso direto de ExifTool/qpdf via terminal | Exige especialista; saída não padronizada; não escala |

O MetaForense ataca o terceiro caminho: transforma capacidade técnica existente em procedimento padronizado e operável por qualquer analista.

## 1.3 Público usuário

| Persona | Perfil técnico | Necessidade dominante |
|---|---|---|
| **Analista de prevenção a fraudes** (primária) | Baixo/médio | Triagem rápida: "este documento merece investigação?" |
| **Analista de cadastro / KYC** | Baixo | Verificação de documentos de onboarding |
| **Auditor / controle interno** | Médio | Anexo técnico para papel de trabalho |
| **Perito / especialista** (secundária) | Alto | Acesso aos dados brutos sem sair da interface |

O design prioriza a persona primária. A persona secundária é atendida pela aba de Detalhes Técnicos, que as demais podem ignorar.

## 1.4 Casos de uso

| ID | Caso de uso |
|---|---|
| UC-01 | **Triagem** — documento chega, analista decide em até 2 minutos se escala |
| UC-02 | **Instrução de processo** — anexar o relatório PDF a um parecer de análise |
| UC-03 | **Comparação de revisões** — recuperar e exibir a versão anterior do documento ao lado da atual |
| UC-04 | **Verificação de integridade de documento assinado** — confirmar se o conteúdo confere com o que foi assinado |
| UC-05 | **Leitura de metadados** — consultar datas, produtor, criador e histórico de forma legível |

## 1.5 Limites da solução

O MetaForense **não**:

- declara documento verdadeiro ou falso;
- calcula probabilidade estatística de fraude;
- compara o documento com um original externo que não lhe foi fornecido;
- valida se o conteúdo é verídico (um contrato pode ser estruturalmente impecável e materialmente falso);
- **valida assinaturas digitais** — não verifica cadeia de confiança, ICP-Brasil, revogação, validade de certificado ou carimbo de tempo;
- detecta manipulação feita antes da geração do PDF;
- substitui perícia formal.

**Limitação de destaque, obrigatória na interface e no relatório:** a técnica mais eficaz de falsificação — editar a origem e gerar um PDF novo e único — produz um arquivo com integridade estrutural alta. A aplicação deve comunicar isso ao usuário.

## 1.6 Tipos de documento suportados

| Fase | Formato | Escopo |
|---|---|---|
| MVP | PDF 1.0–2.0, incluindo PDF/A | Completo |
| MVP | PDF com senha de permissões (owner password) | Completo |
| MVP | PDF com senha de usuário | Detecção + solicitação de senha ao analista |
| Evolução 1 | JPEG/PNG/TIFF | Metadados EXIF, quantização JPEG |
| Evolução 2 | DOCX/XLSX | OOXML: docProps, revision, RSIDs |
| Evolução 3 | Comparação A/B de dois documentos | Diferencial estrutural |

## 1.7 Evoluções futuras (fora do MVP)

- Análise em lote com relatório consolidado
- Base local de assinaturas de fluxo legítimo institucional
- Comparação contra gabarito de documento institucional
- Detecção de conteúdo gerado por IA em imagens embutidas (pesquisa, não compromisso)

---

# 2. ESCOPO

## 2.1 Dentro do escopo (MVP)

- Aplicação desktop Windows 10/11, 64 bits
- Execução 100% local e offline
- Análise de arquivos PDF
- Leitura e normalização de metadados (DocInfo, XMP)
- Análise estrutural (objetos, xref, trailers, EOF, atualizações incrementais)
- Recuperação e renderização de revisões anteriores
- Análise de fontes e imagens
- Verificação de integridade criptográfica de documentos assinados (sem validação de certificado)
- Detecção de sinais de processamento documental (OCR, impressão virtual, conversão, edição)
- Motor de regras com 54 regras
- Score de Integridade (0–100) com eixo independente de Cobertura da Análise (0–100%)
- Interface gráfica visual, orientada ao documento
- Relatório PDF autossuficiente com evidências embutidas
- Purga total dos dados da análise após a emissão do relatório
- Empacotamento em executável Windows com ferramentas embarcadas

## 2.2 Fora do escopo (MVP)

- Qualquer comunicação de rede, em qualquer momento
- Banco de dados, servidor ou serviço em nuvem
- Histórico ou persistência de análises
- Validação de assinatura digital (cadeia, ICP-Brasil, revogação, timestamp)
- Análise de formatos que não sejam PDF
- Multiusuário, perfis, autenticação
- Instalação via MSI corporativo (avaliar pós-MVP)
- macOS e Linux

## 2.3 Restrições

| Restrição | Origem |
|---|---|
| Sem rede, em nenhum momento | Sigilo bancário e LGPD |
| Sem persistência de dados de análise | Decisão do responsável pelo projeto |
| Uso interno ao BASA, grupos restritos | Define o tratamento de licenciamento GPL |
| Somente software gratuito e open source | Baixo custo |
| O arquivo original nunca é alterado | Preservação de evidência |

---

# 3. PRINCÍPIOS DE PROJETO

Em caso de conflito entre requisitos, a ordem de precedência é:

1. **Preservação do original** — nenhuma operação pode alterar o arquivo analisado
2. **Privacidade** — nada é armazenado, nada sai da máquina
3. **Explicabilidade** — todo resultado apresentado tem origem rastreável até o dado bruto
4. **Honestidade do indicador** — não afirmar mais do que a análise suporta
5. **Simplicidade de uso** — o analista não técnico é o usuário-alvo
6. **Modularidade** — trocar uma ferramenta não pode quebrar regras
7. **Facilidade de distribuição** — executável único, sem instalação de dependências

**A decisão sobre autenticidade, falsidade ou fraude permanece sempre sob responsabilidade humana.**

---

# 4. EXPERIÊNCIA DO USUÁRIO

## 4.1 Princípio de organização

A tela principal é organizada **por página do documento**, não por ferramenta. O analista pensa "onde está o problema neste documento", não "o que o ExifTool disse".

Três níveis de profundidade. O analista comum nunca passa do primeiro.

## 4.2 Mapa de telas

| ID | Tela | Quando aparece |
|---|---|---|
| T1 | Tela inicial | Sempre |
| T2 | Processamento | Durante a análise |
| T3 | Painel do documento | Resultado — tela principal |
| T4 | Detalhe do achado | Ao clicar num achado ou página marcada |
| T5 | Linha do tempo | Apenas se houver revisões incrementais |
| T6 | Detalhes técnicos | Aba recolhida, sob demanda |
| T7 | Geração de relatório | Diálogo modal |

## 4.3 T1 — Tela inicial

**Elementos:**
- Barra de título com marca MetaForense
- Área de drop central (720×296), com botão "Selecionar arquivo"
- Três cartões de garantia: "Análise 100% local", "Original preservado", "Nada é armazenado"
- Rodapé com estado das ferramentas ("Ferramentas de análise: 6 de 6 disponíveis") e versão

**Regras:**
- **Não existe lista de análises recentes** — não há histórico
- Se alguma ferramenta estiver ausente, o rodapé muda para estado de atenção e um clique abre o diagnóstico. Nunca bloqueia o uso
- Aceita drop e seleção de arquivo. Recusa formatos não suportados com mensagem clara

## 4.4 T2 — Processamento

**Elementos:**
- Nome do arquivo, tamanho e SHA-256 já calculado e visível
- Lista de etapas com estado individual: Aguardando / Executando / Concluída / Falhou / Indisponível
- Tempo decorrido
- Botão Cancelar

**Regras:**
- Progresso por etapa concluída, nunca barra percentual estimada
- Cancelar interrompe os subprocessos e dispara a purga
- A interface não congela: toda execução ocorre em worker thread

## 4.5 T3 — Painel do documento

Layout 1280×860, quatro faixas verticais:

**(a) Barra de título** (44px) — marca e controles de janela.

**(b) Faixa de classificação** (~96px):
- Barra colorida de severidade
- Classificação em caixa alta (ex.: ANOMALIAS RELEVANTES)
- Frase de uma linha dizendo onde estão os achados
- Linha de identificação: arquivo, tamanho, SHA-256 abreviado, data/hora
- Dois indicadores à direita: **Score** (número + faixa) e **Cobertura** (percentual + barra + motivo da lacuna)

**(c) Corpo** — duas colunas:

*Coluna esquerda:*
- **Tira de páginas** — miniaturas reais renderizadas, uma por página, com marcador colorido nas que concentram achados. Clique abre T4. É o elemento central da tela: responde "onde olhar" em segundos
- **Cartões de achado** — no máximo 5, ordenados por severidade, em grade 2 colunas. Cada cartão: título em linguagem corrente, uma frase de explicação, botão de ação e etiqueta de classe de evidência
- Linha de rodapé indicando quantos achados de baixa severidade ficaram nos detalhes técnicos

*Coluna direita (372px):*
- **Painel de metadados** — campos essenciais visíveis: Criado em, Modificado em, Criado por, Processado por, Revisões, Páginas, Versão do PDF, Assinatura digital
- Divergências marcadas com etiqueta colorida na própria linha
- Link "Ver todos os N campos"

**(d) Rodapé** (70px):
- Aviso permanente de limitação
- Botão "Detalhes técnicos" (secundário)
- Botão "Gerar relatório" (primário)

## 4.6 T4 — Detalhe do achado

**Elementos:**
- Link "Voltar ao documento"
- Título do achado em linguagem corrente + etiqueta de classe de evidência + código da regra e impacto no score
- **Comparação antes/depois** quando há revisão recuperável: duas renderizações lado a lado, com a região divergente destacada em ambas e rótulo de revisão e data
- Quando não há revisão: renderização única com a região destacada
- Caixa "O QUE ISSO SIGNIFICA"
- Caixa "QUANDO ISSO É NORMAL" — contenção de falso positivo
- Lista de objetos alterados, quando aplicável
- Link "Ver dado técnico bruto"
- Botões "Marcar como falso positivo" e "Incluir no relatório"

## 4.7 T5 — Linha do tempo

Aparece somente se `structure.eof_count > 1`.

- Linha horizontal com um nó por revisão, colorido pela severidade do que mudou
- Cartão por revisão: número, data/hora, gerador, páginas, resumo das mudanças, botão "Ver esta versão"
- Rodapé educativo: versões novas não são, por si, sinal de manipulação

## 4.8 T6 — Detalhes técnicos

Aba recolhida com acordeões internos: Metadados completos, Estrutura, Revisões, Fontes, Imagens, Assinaturas, Todas as regras, Saída bruta por ferramenta.

**Nenhuma tabela técnica aparece por padrão em qualquer outra tela.**

## 4.9 T7 — Geração de relatório

Diálogo modal:
- Formato: PDF (padrão) / HTML / JSON
- Nível: Executivo / Completo / Completo com anexo técnico
- Campo livre "Observações do analista"
- Destino do arquivo
- Aviso: "Após a geração, os dados desta análise serão apagados."

## 4.10 Regras de linguagem

| Nunca aparece em T3/T4 | Sempre em vez disso |
|---|---|
| `STRU-002` | "Página 3 alterada após a criação" |
| `ModDate > CreationDate` | "O arquivo foi salvo novamente depois de criado" |
| "Subset duplicado de fonte" | "A fonte da página 7 foi incorporada separadamente das demais" |
| "Assinatura válida" / "inválida" | "O conteúdo confere com o que foi assinado" / "O arquivo foi alterado após a assinatura" |
| Score isolado | Classificação em palavras, com o número ao lado |

Códigos de regra aparecem apenas em T4 (como referência secundária), T6 e no relatório.

**Termos proibidos em qualquer texto gerado automaticamente:** falso, verdadeiro, fraudulento, autêntico, adulterado. Disponíveis apenas no campo livre de anotação do analista, identificado no relatório como manifestação humana.

## 4.11 Identidade visual

Paleta oficial do BASA:

| Uso | Cor |
|---|---|
| Barra de título, botão primário, links | Verde escuro `#003C2D` |
| Marca / acento sobre fundo escuro | Verde claro `#00E12D` |
| Fundo da aplicação | `#F4F5F1` |
| Superfície de cartão | `#FFFFFF` |
| Borda | `#DDE2D8` |
| Texto primário | `#1A1F1B` |
| Texto secundário | `#4F5A4D` |
| Texto terciário | `#6B7569` |

Severidade — escala própria, independente da marca:

| Severidade | Cor | Fundo de etiqueta |
|---|---|---|
| Crítica / Alta | `#A3261C` | `#F8E3E0` |
| Média | `#B26A00` (texto `#8A5200`) | `#FBEFD9` |
| Baixa / Informativa / OK | `#1F6B4A` | `#E6F1EA` |

**Regras visuais obrigatórias:**
- Tipografia: `'Segoe UI', system-ui, sans-serif` — aparência nativa do Windows corporativo
- Cor nunca é o único canal de informação: toda severidade tem também rótulo textual e/ou forma. O relatório impresso em preto e branco permanece legível
- Contraste mínimo 4.5:1 para texto corrido, 3:1 acima de 24px
- Conformidade com tema claro/escuro do Windows
- Alvos de clique com no mínimo 38px de altura
- Zero animação decorativa

---

# 5. FLUXOS

## 5.1 Fluxo principal

```
T1  Abrir aplicação
     │
     ├─ verificação silenciosa das ferramentas (health check)
     │
     ▼
    Selecionar ou arrastar PDF
     │
     ▼
    INGESTÃO
     ├─ registrar identificação
     ├─ calcular SHA-256 e SHA-1 do original
     ├─ criar cópia de trabalho isolada
     ├─ conferir hash da cópia = hash do original
     └─ FECHAR o original
     │
     ▼
T2  PROCESSAMENTO  (executores em paralelo sobre a CÓPIA)
     ├─ ExifTool ──┐
     ├─ qpdf ──────┤
     ├─ Poppler ───┼──► Parsers ──► Normalizador ──► MND
     ├─ pikepdf ───┤
     ├─ pyHanko ───┤
     └─ D. Stevens ┘
     │
     ▼
    MOTOR DE REGRAS  (54 regras sobre o MND)
     ├─ resolve requires → status por regra
     └─ calcula Cobertura
     │
     ▼
    MOTOR DE SCORE
     ├─ clusters → mitigadores → tetos → faixa → sobreposições
     └─ trilha rastreável
     │
     ▼
T3  PAINEL DO DOCUMENTO
     ├─► T4 Detalhe do achado
     ├─► T5 Linha do tempo
     └─► T6 Detalhes técnicos
     │
     ▼
T7  GERAR RELATÓRIO
     │
     ▼
    PURGA TOTAL  (memória + disco)
     │
     ▼
T1  Tela inicial
```

## 5.2 Fluxos alternativos

| ID | Situação | Comportamento |
|---|---|---|
| FA-01 | PDF com senha de usuário | T2 pausa e solicita a senha. Sem senha: análise segue com cobertura reduzida, domínios criptografados marcados NÃO AVALIADA |
| FA-02 | Ferramenta ausente | Regras dependentes marcadas NÃO AVALIADA. Cobertura reduzida. Nunca marca como aprovada |
| FA-03 | Ferramenta expira (timeout) | Idêntico a FA-02, com motivo distinto registrado |
| FA-04 | Arquivo não é PDF válido | Análise encerra. Classificação: Análise inconclusiva, sem score |
| FA-05 | Cancelamento pelo usuário | Subprocessos encerrados, purga imediata, retorno a T1 |
| FA-06 | Encerramento abrupto da aplicação | Varredura de órfãos na próxima inicialização remove temporários remanescentes |
| FA-07 | Cobertura < 60% | Classificação forçada: Análise inconclusiva, independentemente do score |
| FA-08 | Usuário fecha a análise sem gerar relatório | Purga imediata, com confirmação |

---

# 6. ARQUITETURA

## 6.1 Princípio central

**Regras nunca falam com ferramentas.** Existe uma camada intermediária — o **Modelo Normalizado do Documento (MND)** — que é o único insumo do motor de regras.

Consequências:
- Atualizar o ExifTool não quebra nenhuma regra
- Regras são testáveis com fixtures JSON, sem executar ferramenta alguma
- Trocar Poppler por pypdfium2 afeta um executor, não 54 regras
- Suportar DOCX no futuro significa escrever executores novos que produzem o mesmo MND

## 6.2 Camadas

```
┌──────────────────────────────────────────────────────────┐
│  APRESENTAÇÃO                                            │
│  ui/            telas, widgets, temas                    │
│  ui/viewmodels  estado da UI, sem lógica de domínio      │
└────────────────────────┬─────────────────────────────────┘
                         │  sinais Qt (assíncrono)
┌────────────────────────▼─────────────────────────────────┐
│  APLICAÇÃO                                               │
│  orchestrator   pipeline, paralelismo, cancelamento      │
│  reporting      geração de relatórios                    │
│  config         configurações e perfis de análise        │
└────────────────────────┬─────────────────────────────────┘
┌────────────────────────▼─────────────────────────────────┐
│  DOMÍNIO  (sem I/O, 100% testável)                       │
│  model          MND — dataclasses imutáveis              │
│  rules          motor + 54 regras declarativas           │
│  scoring        clusters, tetos, mitigadores, faixas     │
│  evidence       vínculo regra → dado bruto               │
└────────────────────────┬─────────────────────────────────┘
┌────────────────────────▼─────────────────────────────────┐
│  INFRAESTRUTURA                                          │
│  intake         ingestão, cópia, hash, purga             │
│  executors      um adaptador por ferramenta              │
│  parsers        saída bruta → estruturas tipadas         │
│  normalizer     estruturas tipadas → MND                 │
│  toolchain      descoberta, versão, health check         │
│  rendering      renderização de páginas e revisões       │
│  diagnostics    log opcional de diagnóstico              │
└──────────────────────────────────────────────────────────┘
```

**Regra de dependência:** uma camada só conhece a camada imediatamente abaixo. A camada de domínio não importa nada de infraestrutura nem de Qt.

## 6.3 Contratos entre módulos

### 6.3.1 Executor → Parser

```python
@dataclass(frozen=True)
class ToolResult:
    tool: str                 # "exiftool"
    version: str              # "13.59"
    argv: list[str]
    status: ToolStatus        # OK | FAILED | TIMEOUT | NOT_AVAILABLE | UNSUPPORTED
    stdout: str
    stderr: str
    returncode: int
    duration_ms: int
```

Um executor **nunca levanta exceção para cima**. Toda falha vira `status`.

### 6.3.2 Tipos de caminho — imposição por tipo

```python
class OriginalPath(str): ...   # caminho do arquivo do usuário
class WorkingPath(str): ...    # caminho da cópia de trabalho
```

**Regra arquitetural rígida:** a assinatura de todo executor aceita **apenas** `WorkingPath`. O caminho do original nunca é passado a nenhuma ferramenta. Isso é imposto por tipo e verificado por `mypy --strict`, não por disciplina do desenvolvedor.

### 6.3.3 Motor de regras

```python
@dataclass(frozen=True)
class RuleSpec:
    id: str                   # "STRU-002"
    name: str
    category: Category
    severity: Severity
    penalty: int              # negativo
    evidence_class: EvidenceClass   # A | B | C
    cluster: str | None
    requires: list[str]       # caminhos no MND
    condition: Callable[[MND], bool]
    evidence: Callable[[MND], Evidence]
    message_user: str
    message_technical: str
    false_positives: str
```

Se qualquer item de `requires` estiver ausente ou marcado indisponível no MND, a regra retorna `NAO_AVALIADA` **sem executar `condition`**. É isso que alimenta o eixo de cobertura sem código especial por regra.

### 6.3.4 Motor de score

Recebe `list[Finding]` + `Coverage`. Aplica, **nesta ordem**:

1. Agrupamento por cluster
2. Mitigadores
3. Tetos por categoria
4. Soma e faixa
5. Regras de sobreposição

Devolve `ScoreResult` com a trilha completa, cada transformação registrada. A tela T3/T6 renderiza a trilha — não há reconstrução posterior.

### 6.3.5 UI ← Orquestrador

Exclusivamente por sinais Qt emitidos de worker thread:

```
analysis_started(document_identity)
step_changed(step_id, status)
draft_ready(partial_result)
analysis_finished(analysis_result)
analysis_failed(reason)
purge_completed()
```

**Nenhuma operação de I/O na thread de interface.**

## 6.4 Paralelismo

- Executores são independentes: `ThreadPoolExecutor` com `max_workers=4` (são processos externos; o GIL não é gargalo)
- Timeout individual: 60s por ferramenta (configurável)
- Timeout global: 300s por análise
- Cancelamento propaga `terminate()` aos subprocessos, com `kill()` após 3s

## 6.5 Stack

| Camada | Escolha | Justificativa |
|---|---|---|
| Linguagem | Python 3.12 | Ponto ótimo de disponibilidade de wheels |
| UI | PySide6 6.8+ | LGPL, sem custo de licença |
| Empacotamento | PyInstaller 6.21+, modo `--onedir` | Exceção GPL permite; `--onedir` atende LGPL do Qt |
| Relatório PDF | ReportLab 4.x (BSD) | Controle fino sobre evidências embutidas |
| Testes | pytest + pytest-qt | — |
| Qualidade | ruff + mypy (`--strict` na camada de domínio) | — |

---

# 7. MODELO NORMALIZADO DO DOCUMENTO (MND)

O MND é o contrato central do sistema. Alterá-lo depois é caro.

## 7.1 Estrutura raiz

```python
@dataclass(frozen=True)
class AnalysisResult:
    document: DocumentIdentity
    mnd: NormalizedDocumentModel
    coverage: Coverage
    findings: list[Finding]
    score: ScoreResult
    tools: list[ToolRun]
    annotations: list[Annotation]
    generated_at: datetime
    app_version: str
```

## 7.2 DocumentIdentity

```json
{
  "file_name": "contrato_prestacao_servicos.pdf",
  "size_bytes": 1468291,
  "sha256": "3f9a...c21b",
  "sha1": "a71c...9e40",
  "ntfs_created": "2025-09-02T21:47:11-03:00",
  "ntfs_modified": "2025-09-02T21:47:11-03:00",
  "analyzed_at": "2026-09-18T13:42:07-03:00",
  "integrity_confirmed": true
}
```

`integrity_confirmed` é preenchido ao final: SHA-256 do original recalculado e comparado.

## 7.3 NormalizedDocumentModel

Cada domínio carrega `available: bool` e `unavailable_reason: str | None`.

### 7.3.1 metadata

```json
{
  "available": true,
  "docinfo": { "Title": "...", "Author": "...", "Creator": "Microsoft Word",
               "Producer": "Adobe Acrobat 24.2", "CreationDate": "...", "ModDate": "..." },
  "xmp": { "xmp:CreateDate": "...", "xmp:ModifyDate": "...", "xmp:MetadataDate": "...",
           "xmp:CreatorTool": "...", "xmpMM:DocumentID": "...", "xmpMM:InstanceID": "..." },
  "dates": {
    "creation": "2025-03-12T09:14:00-03:00",
    "modification": "2025-07-18T16:02:00-03:00",
    "xmp_create": "2025-03-12T09:14:00-03:00",
    "xmp_modify": "2025-07-18T16:02:00-03:00",
    "metadata_date": "2025-07-18T16:02:00-03:00",
    "timezones_consistent": true
  },
  "producers": { "creator": "Microsoft Word", "producer": "Adobe Acrobat 24.2",
                 "creator_tool": "Microsoft Word", "chain": ["Microsoft Word", "Adobe Acrobat 24.2"] },
  "ids": { "trailer_id_0": "8f3a...", "trailer_id_1": "b204...", "id_pair_matches": false },
  "xmp_history": [ { "action": "saved", "when": "...", "software": "...", "instance_id": "..." } ],
  "field_count": 38,
  "docinfo_empty": false,
  "xmp_present": true
}
```

### 7.3.2 structure

```json
{
  "available": true,
  "pdf_version_header": "1.7",
  "pdf_version_catalog": "1.7",
  "object_count": 412,
  "stream_count": 96,
  "eof_count": 3,
  "xref_ok": true,
  "xref_reconstructed": false,
  "linearized": false,
  "linearization_valid": null,
  "trailer_size": 412,
  "trailer_size_consistent": true,
  "orphan_objects": [],
  "overwritten_objects": [ { "obj": 41, "gen": 0, "first_revision": 1, "last_revision": 3 } ],
  "active_content": { "javascript": false, "open_action": false, "launch": false, "embedded_files": 0 },
  "unusual_filters": [],
  "qpdf_check": { "returncode": 0, "errors": [], "warnings": [] },
  "page_count": 7,
  "page_structure_outliers": [ 3 ],
  "flattened_annotations": []
}
```

### 7.3.3 revisions

```json
{
  "available": true,
  "count": 3,
  "items": [
    {
      "index": 1,
      "eof_offset": 284113,
      "recovered": true,
      "objects_changed": [],
      "pages_affected": [],
      "producer": "Microsoft Word",
      "date": "2025-03-12T09:14:00-03:00",
      "page_count": 7,
      "render_paths": { "3": "<work>/rev1_p3.png" },
      "page_content_hashes": { "1": "a1...", "3": "c7...", "7": "f2..." }
    }
  ],
  "content_divergence": [ { "from_revision": 2, "to_revision": 3, "pages": [3] } ]
}
```

`page_content_hashes` é o hash do content stream normalizado de cada página. A divergência de conteúdo — não a mera existência de revisão — é o que dispara as regras Classe A.

### 7.3.4 fonts

```json
{
  "available": true,
  "items": [
    { "name": "ABCDEF+Arial", "base_name": "Arial", "subset_tag": "ABCDEF",
      "type": "TrueType", "embedded": true, "pages": [1,2,4,5,6] },
    { "name": "GHIJKL+Arial", "base_name": "Arial", "subset_tag": "GHIJKL",
      "type": "TrueType", "embedded": true, "pages": [7] }
  ],
  "embedded_ratio": 1.0,
  "duplicate_subsets": [ { "base_name": "Arial", "tags": ["ABCDEF","GHIJKL"], "minority_pages": [7] } ],
  "single_page_fonts": [ { "name": "GHIJKL+Arial", "page": 7 } ],
  "type_mix": ["TrueType"]
}
```

### 7.3.5 images

```json
{
  "available": false,
  "unavailable_reason": "TIMEOUT: pdfimages excedeu 60s",
  "items": [],
  "dpi_median": null,
  "dpi_outliers": [],
  "color_space_mix": [],
  "overlaps_text": [],
  "introduced_after_first_revision": [],
  "double_quantized": []
}
```

Quando disponível, cada item:

```json
{ "obj": 58, "page": 3, "width": 820, "height": 190, "dpi_x": 150, "dpi_y": 150,
  "color_space": "DeviceRGB", "filter": "DCTDecode",
  "bbox": [72.0, 520.4, 468.0, 612.0], "introduced_in_revision": 3,
  "repeats_across_pages": false, "double_quantized": true }
```

### 7.3.6 text

```json
{
  "available": true,
  "pages": [ { "page": 3,
               "blocks": [ { "bbox": [72.0, 520.4, 468.0, 612.0], "text_hash": "9a2f...", "char_count": 34 } ],
               "has_invisible_text": false } ]
}
```

Armazena **hash e geometria**, nunca o texto em claro — coerente com a regra de privacidade dos logs. O texto em claro só existe em memória durante a análise e só é exibido quando é a própria evidência (ex.: texto sob imagem sobreposta).

### 7.3.7 signatures

```json
{
  "available": true,
  "count": 1,
  "items": [
    {
      "index": 1,
      "field_name": "Signature1",
      "byte_range": [0, 284113, 296441, 4122],
      "covers_whole_file": true,
      "digest_matches": true,
      "signer_common_name": "FULANO DE TAL:00000000000",
      "signing_time_claimed": "2025-07-18T16:02:00-03:00",
      "revisions_after": 1,
      "changes_after": [ { "revision": 3, "benign": false,
                           "description": "conteúdo da página 3 reescrito" } ],
      "docmdp_level": 2,
      "docmdp_violated": true
    }
  ]
}
```

**Campos deliberadamente ausentes:** validade do certificado, cadeia de confiança, estado de revogação, carimbo de tempo verificado. A aplicação não valida assinaturas.

`signer_common_name` e `signing_time_claimed` são exibidos apenas como **informação declarada no arquivo**, sempre rotulados como tal, nunca como fato verificado.

### 7.3.8 processing

```json
{
  "available": true,
  "ocr_detected": false,
  "ocr_evidence": null,
  "virtual_printer": false,
  "producer_chain": ["Microsoft Word", "Adobe Acrobat 24.2"],
  "editor_over_generator": true,
  "flattened": false,
  "reexport_without_history": false,
  "conversion_declared": "Microsoft Word"
}
```

## 7.4 Coverage

```json
{
  "percent": 92,
  "domains": {
    "metadata":   { "weight": 20, "covered": true },
    "structure":  { "weight": 25, "covered": true },
    "revisions":  { "weight": 15, "covered": true },
    "fonts":      { "weight": 15, "covered": true },
    "images":     { "weight": 15, "covered": false, "reason": "TIMEOUT: pdfimages excedeu 60s" },
    "signatures": { "weight": 10, "covered": true }
  },
  "inconclusive_threshold": 60,
  "is_inconclusive": false
}
```

**Critério de cobertura por domínio:**

| Domínio | Peso | Coberto quando |
|---|---|---|
| Metadados | 20% | ExifTool executou e retornou DocInfo ou XMP |
| Estrutura | 25% | qpdf executou `--check` e `--json` com sucesso |
| Revisões | 15% | Contagem de EOF obtida; havendo revisões, extração tentada |
| Fontes | 15% | pdffonts executou |
| Imagens | 15% | pdfimages `-list` executou |
| Assinaturas | 10% | Verificação executada, incluindo o resultado "não há assinatura" |

## 7.5 Finding

```json
{
  "rule_id": "STRU-002",
  "name": "Revisão anterior recuperável e divergente",
  "category": "structure",
  "severity": "alta",
  "evidence_class": "A",
  "status": "DISPARADA",
  "penalty_raw": -25,
  "penalty_applied": -25,
  "cluster": null,
  "pages": [3],
  "message_user": "Página 3 alterada após a criação",
  "message_detail": "A versão anterior do arquivo foi recuperada e mostra um valor diferente nesta página.",
  "false_positives": "Assinatura digital, preenchimento de formulário e anotações também criam revisões — mas sem alterar o conteúdo já existente da página.",
  "evidence_ref": "ev-004"
}
```

`status` ∈ `DISPARADA` | `NAO_DISPARADA` | `NAO_AVALIADA`.

## 7.6 Evidence

```json
{
  "id": "ev-004",
  "kind": "revision_comparison",
  "pages": [3],
  "renders": { "before": "<work>/rev2_p3.png", "after": "<work>/rev3_p3.png" },
  "highlight_regions": [ [72.0, 520.4, 468.0, 612.0] ],
  "raw": { "tool": "revisions", "fragment": "..." }
}
```

`kind` ∈ `revision_comparison` | `page_highlight` | `metadata_diff` | `font_table` | `image_overlay` | `signature_report` | `raw_text`.

---

# 8. MOTOR DE REGRAS

## 8.1 Contrato de execução

```
para cada RuleSpec:
    se algum caminho de `requires` está ausente ou indisponível no MND:
        status = NAO_AVALIADA
        continua
    se condition(mnd) é verdadeira:
        status = DISPARADA
        evidence = evidence(mnd)
    senão:
        status = NAO_DISPARADA
```

**Nunca** uma regra marca NÃO AVALIADA como aprovada. Ausência de dado reduz cobertura, não score.

## 8.2 Classes de evidência

Toda regra é classificada. Esta classificação é o que separa anomalia técnica de evidência efetiva de alteração.

| Classe | Definição | Poder |
|---|---|---|
| **A — Alteração verificável** | O próprio arquivo carrega a prova: revisão anterior recuperável e divergente, hash de assinatura rompido, objeto sobrescrito | Única classe que pode, sozinha, levar o score abaixo de 50 |
| **B — Inconsistência interna** | Contradição interna sem estado anterior recuperável: datas fora de ordem, fonte de página única | Penaliza, com teto |
| **C — Característica técnica** | Produzida por fluxo conhecido: scanner, impressora virtual, exportação do Word | Informativa por padrão, impacto 0 |

**Critério objetivo:** a diferença entre A e B é se o próprio arquivo carrega o estado anterior. Se carrega, é prova. Se não carrega, é indício.

## 8.3 Clusters

Regras correlacionadas formam cluster. Dentro do cluster aplica-se **a maior penalidade, não a soma**.

| Cluster | Regras | Evento único que descrevem |
|---|---|---|
| `save-unico` | META-001, META-003, META-013 | Um salvamento do arquivo |
| `edicao-pdf` | META-005, META-006, PROC-003 | Passagem por editor de PDF |
| `revisao` | STRU-001, STRU-002, STRU-005, STRU-013 | Uma atualização incremental |
| `insercao-texto` | FONT-001, FONT-003 | Inserção de texto por editor |
| `ocultacao` | IMG-005, IMG-008 | Colagem de elemento sobre conteúdo |

As regras absorvidas aparecem no relatório com `penalty_applied = 0` e nota "absorvida pelo cluster X".

## 8.4 Severidades

| Severidade | Faixa de penalidade | Significado |
|---|---|---|
| Informativa | 0 | Registrada, exibida, nunca pontua |
| Baixa | −2 a −5 | Anomalia técnica comum |
| Média | −8 a −15 | Inconsistência que pede verificação |
| Alta | −20 a −30 | Indício consistente de alteração |
| Crítica | −40 a −60 | Alteração verificável no próprio arquivo |

---

# 9. CATÁLOGO DE REGRAS

**54 regras em 6 categorias.**

## 9.1 METADADOS (META) — 13 regras

| Código | Nome | Condição sobre o MND | Sev. | Imp. | Cl. | Cluster |
|---|---|---|---|---|---|---|
| META-001 | Modificação posterior à criação | `dates.modification > dates.creation + 60s` | Baixa | −3 | B | save-unico |
| META-002 | Data de modificação anterior à criação | `dates.modification < dates.creation` | Média | −10 | B | — |
| META-003 | XMP ModifyDate divergente de DocInfo | `abs(dates.xmp_modify − dates.modification) > 60s` | Média | −8 | B | save-unico |
| META-004 | XMP CreateDate divergente de DocInfo | `abs(dates.xmp_create − dates.creation) > 60s` | Média | −8 | B | — |
| META-005 | Par Creator/Producer incompatível | `producers.creator ∈ SUITES_OFFICE and producers.producer ∈ EDITORES_PDF` | Média | −12 | B | edicao-pdf |
| META-006 | Producer de editor, não de gerador | `producers.producer ∈ EDITORES_PDF` | Baixa | −5 | B | edicao-pdf |
| META-007 | Ausência total de metadados | `not docinfo and not xmp_present` | Inform. | 0 | C | — |
| META-008 | Limpeza seletiva de metadados | `docinfo_empty != (not xmp_present)` | Média | −10 | B | — |
| META-009 | Histórico xmpMM revela edições | `len([e for e in xmp_history if e.action == "saved"]) >= 2` | Média | −10 | A | — |
| META-010 | DocumentID ≠ InstanceID sem revisão | `xmp.DocumentID != xmp.InstanceID and structure.eof_count == 1` | Baixa | −4 | B | — |
| META-011 | Fusos horários inconsistentes | `not dates.timezones_consistent` | Baixa | −3 | B | — |
| META-012 | Data de criação futura | `dates.creation > document.analyzed_at` | Média | −12 | B | — |
| META-013 | Par /ID do trailer divergente | `not ids.id_pair_matches` | Média | −10 | B | save-unico |

**Mensagens e falsos positivos**

| Código | Mensagem ao usuário | Falso positivo conhecido |
|---|---|---|
| META-001 | O arquivo foi salvo novamente depois de criado | Praticamente universal. Ocorre em assinatura digital, anotações, otimização, OCR e conversão para PDF/A. Penalidade mínima e participa de cluster |
| META-002 | A data de modificação é anterior à data de criação | Relógio do computador desajustado; fusos mal gravados por ferramentas antigas |
| META-003 | As duas fontes de data do arquivo discordam entre si | Ferramentas que atualizam DocInfo sem atualizar XMP. Comum em processamento em lote |
| META-004 | As duas fontes de data de criação discordam entre si | Idem META-003 |
| META-005 | O programa que criou e o que processou o arquivo são de famílias diferentes | Fluxo corporativo legítimo: gerar no Word e otimizar no Acrobat é padrão em muitas organizações |
| META-006 | O arquivo passou por um editor de PDF | Editores também são usados para juntar, comprimir e proteger arquivos legítimos |
| META-007 | O arquivo não tem metadados | Documentos digitalizados e PDFs gerados por sistemas frequentemente não gravam metadados. **Não penaliza** |
| META-008 | Parte dos metadados foi removida, parte permaneceu | Ferramentas de anonimização removem apenas um dos conjuntos |
| META-009 | O histórico interno do arquivo registra duas ou mais edições | O próprio Adobe grava histórico em fluxos legítimos de revisão editorial |
| META-010 | O identificador interno mudou sem que houvesse nova versão | Merge de documentos; regeneração por ferramenta de otimização |
| META-011 | As datas do arquivo usam fusos horários diferentes entre si | Documento processado em máquinas de fusos distintos |
| META-012 | A data de criação está no futuro | Relógio do computador de origem desajustado |
| META-013 | O par de identificadores do arquivo está diferente | Presente em praticamente todo PDF salvo novamente. Participa de cluster |

## 9.2 ESTRUTURA (STRU) — 14 regras

| Código | Nome | Condição sobre o MND | Sev. | Imp. | Cl. | Cluster |
|---|---|---|---|---|---|---|
| STRU-001 | Atualização incremental presente | `structure.eof_count > 1` | Média | −12 | B | revisao |
| STRU-002 | Revisão anterior recuperável e divergente | `revisions.count > 1 and any(r.recovered) and revisions.content_divergence != []` | Alta | −25 | **A** | revisao |
| STRU-003 | xref danificado / reconstruído | `structure.xref_reconstructed` | Média | −12 | B | — |
| STRU-004 | Objetos órfãos | `len(structure.orphan_objects) > 0` | Baixa | −5 | B | — |
| STRU-005 | Objeto sobrescrito em revisão posterior | `structure.overwritten_objects != []` | Alta | −20 | **A** | revisao |
| STRU-006 | /Size do trailer inconsistente | `not structure.trailer_size_consistent` | Média | −10 | B | — |
| STRU-007 | Versão do header ≠ /Version do catálogo | `pdf_version_header != pdf_version_catalog` | Baixa | −5 | B | — |
| STRU-008 | Linearização inconsistente | `structure.linearized and not structure.linearization_valid` | Média | −8 | B | — |
| STRU-009 | Conteúdo ativo presente | `any(structure.active_content.values())` | Inform. | 0 | C | — |
| STRU-010 | Filtros de stream incomuns | `structure.unusual_filters != []` | Baixa | −4 | B | — |
| STRU-011 | Erros em qpdf --check | `qpdf_check.returncode != 0 and qpdf_check.errors != []` | Média | −10 | B | — |
| STRU-012 | Página estruturalmente divergente | `structure.page_structure_outliers != []` | Alta | −20 | B | — |
| STRU-013 | Página adicionada em revisão posterior | `any(p.created_in_revision > 1 for p in pages)` | Alta | −25 | **A** | revisao |
| STRU-014 | Anotação achatada sobre conteúdo | `structure.flattened_annotations overlapping text bbox` | Média | −10 | B | — |

**Mensagens e falsos positivos**

| Código | Mensagem ao usuário | Falso positivo conhecido |
|---|---|---|
| STRU-001 | O arquivo guarda mais de uma versão de si mesmo | Assinatura digital, preenchimento de formulário e anotações usam esse mecanismo por definição |
| STRU-002 | Página N alterada após a criação | Exige divergência **de conteúdo de página**, não mera presença de revisão — isso já exclui assinatura, formulário e anotação |
| STRU-003 | A tabela interna de referências estava danificada e foi reconstruída | Arquivos truncados em transferência; PDFs gerados por ferramentas mal-comportadas |
| STRU-004 | Há objetos internos que nenhuma página utiliza | Editores deixam objetos residuais rotineiramente |
| STRU-005 | Um elemento interno foi substituído em versão posterior | Atualização de metadados por ferramenta de otimização também sobrescreve objetos |
| STRU-006 | A contagem interna de objetos não confere | Arquivos gerados por bibliotecas que não atualizam o trailer |
| STRU-007 | A versão declarada no início e no corpo do arquivo é diferente | Comum após conversão entre versões de PDF |
| STRU-008 | O arquivo declara otimização para leitura em rede, mas os dados não conferem | Edição posterior de arquivo linearizado invalida a estrutura sem intenção |
| STRU-009 | O arquivo contém conteúdo executável ou ação automática | Formulários interativos e PDFs de sistemas usam JavaScript legitimamente. **Não penaliza** |
| STRU-010 | O arquivo usa codificações internas fora do comum | Compressores agressivos e geradores antigos |
| STRU-011 | A verificação estrutural apontou erros no arquivo | Arquivos grandes ou gerados por ferramentas antigas acumulam avisos benignos |
| STRU-012 | A página N tem estrutura muito diferente das demais | Páginas de capa, anexos e páginas rotacionadas diferem legitimamente |
| STRU-013 | Uma página foi acrescentada depois da criação | Anexação legítima de documentos complementares |
| STRU-014 | Há uma anotação incorporada sobre uma área de texto | Carimbos institucionais e assinaturas visuais achatadas |

## 9.3 FONTES (FONT) — 7 regras

| Código | Nome | Condição sobre o MND | Sev. | Imp. | Cl. | Cluster |
|---|---|---|---|---|---|---|
| FONT-001 | Fonte em página única | `fonts.single_page_fonts != [] and structure.page_count > 2` | Média | −12 | B | insercao-texto |
| FONT-002 | Fonte não incorporada isolada | `fonts.embedded_ratio >= 0.9 and any(not f.embedded)` | Média | −10 | B | — |
| FONT-003 | Subset duplicado da mesma fonte | `fonts.duplicate_subsets != []` | Média | −12 | B | insercao-texto |
| FONT-004 | Mistura de tipos de fonte | `len(fonts.type_mix) >= 3` | Baixa | −5 | B | — |
| FONT-005 | Fonte Type3 presente | `"Type3" in fonts.type_mix` | Baixa | −5 | B | — |
| FONT-006 | Nome de fonte não padrão | `regex de nomenclatura atípica` | Baixa | −3 | B | — |
| FONT-007 | Documento sem fontes | `fonts.items == []` | Inform. | 0 | C | — |

**Mensagens e falsos positivos**

| Código | Mensagem ao usuário | Falso positivo conhecido |
|---|---|---|
| FONT-001 | A página N usa uma fonte que não aparece em nenhuma outra | Páginas de capa e anexos de origem distinta |
| FONT-002 | Uma das fontes não está incorporada, ao contrário das demais | Fontes padrão do sistema (Helvetica, Times) dispensam incorporação por especificação |
| FONT-003 | A fonte da página N foi incorporada separadamente das demais | Merge de PDFs produz o mesmo padrão legitimamente. **Rebaixada para Baixa** quando há evidência de merge no histórico XMP |
| FONT-004 | O arquivo mistura três ou mais tecnologias de fonte | Documentos montados a partir de várias origens |
| FONT-005 | O arquivo usa um tipo de fonte pouco comum | Geradores científicos (TeX) e de engenharia usam Type3 rotineiramente |
| FONT-006 | Há fonte com nomenclatura fora do padrão | Fontes corporativas customizadas |
| FONT-007 | O arquivo não contém texto, apenas imagem | Documento digitalizado sem OCR. **Não penaliza** |

## 9.4 IMAGENS (IMG) — 8 regras

| Código | Nome | Condição sobre o MND | Sev. | Imp. | Cl. | Cluster |
|---|---|---|---|---|---|---|
| IMG-001 | DPI divergente entre páginas | `images.dpi_outliers != []` (desvio > 20% da mediana) | Média | −12 | B | — |
| IMG-002 | Imagem incompatível com a página | `bbox fora do padrão das demais páginas` | Média | −10 | B | — |
| IMG-003 | Espaços de cor mistos | `len(images.color_space_mix) >= 3` | Baixa | −5 | B | — |
| IMG-004 | Recompressão detectada | `images.double_quantized != []` | Média | −10 | B | — |
| IMG-005 | Imagem sobreposta a área de texto | `overlap >= 60% and imagem desenhada depois no content stream` | Alta | −20 | B | ocultacao |
| IMG-006 | Contagem de imagens anômala | `página com N imagens >> mediana` | Média | −10 | B | — |
| IMG-007 | Documento digitalizado uniforme | `1 imagem por página e DPI consistente` | Inform. | 0 | C | — |
| IMG-008 | Imagem inserida em revisão posterior | `images.introduced_after_first_revision != []` | Alta | −25 | **A** | ocultacao |

**Mensagens e falsos positivos**

| Código | Mensagem ao usuário | Falso positivo conhecido |
|---|---|---|
| IMG-001 | A resolução das imagens varia muito entre as páginas | Documento montado a partir de digitalizações de equipamentos diferentes |
| IMG-002 | Uma imagem tem dimensões incompatíveis com o restante do documento | Anexos e ilustrações legítimas |
| IMG-003 | O arquivo mistura três ou mais perfis de cor | Merge de documentos de origens distintas |
| IMG-004 | Uma das imagens foi comprimida mais de uma vez | Otimização de tamanho por ferramenta de compressão |
| IMG-005 | Há uma imagem cobrindo uma área de texto na página N | Marcas d'água, logotipos de rodapé, carimbos e assinaturas visuais. **Rebaixada** quando a imagem se repete em todas as páginas na mesma posição; **elevada** quando ocorre em página única |
| IMG-006 | A página N tem muito mais imagens que as demais | Páginas de anexo fotográfico |
| IMG-007 | O documento é uma digitalização uniforme | **Não penaliza.** É a assinatura de um fluxo de scanner legítimo |
| IMG-008 | Uma imagem foi inserida depois da criação do documento | Adição legítima de carimbo, logotipo ou assinatura visual |

## 9.5 ASSINATURAS DIGITAIS (SIG) — 6 regras

> **Escopo desta categoria:** verificação de **integridade do arquivo assinado**, não validação de assinatura. A aplicação não verifica certificado, cadeia de confiança, ICP-Brasil, revogação nem carimbo de tempo. As regras aqui usam apenas o que está dentro do próprio arquivo.

| Código | Nome | Condição sobre o MND | Sev. | Imp. | Cl. |
|---|---|---|---|---|---|
| SIG-001 | Sem assinatura digital | `signatures.count == 0` | Inform. | 0 | C |
| SIG-002 | Conteúdo confere com o assinado | `digest_matches and covers_whole_file and revisions_after == 0` | **Mitigador** | — | — |
| SIG-003 | Conteúdo não confere com o assinado | `not digest_matches` | **Crítica** | −60 | **A** |
| SIG-004 | Arquivo modificado após a assinatura | `revisions_after > 0` | Alta / Crítica | −30 / −50 | **A** |
| SIG-005 | Assinatura não cobre o arquivo inteiro | `not covers_whole_file` | **Crítica** | −50 | **A** |
| SIG-006 | Violação de política DocMDP | `docmdp_violated` | **Crítica** | −60 | **A** |

**Mensagens e falsos positivos**

| Código | Mensagem ao usuário | Falso positivo conhecido |
|---|---|---|
| SIG-001 | O documento não possui assinatura digital | Maioria dos documentos. **Não penaliza** |
| SIG-002 | O conteúdo confere com o que foi assinado | — |
| SIG-003 | O conteúdo do arquivo não confere com o que foi assinado | Arquivo corrompido em transferência produz o mesmo resultado — a evidência não distingue corrupção de alteração deliberada, e o relatório deve dizer isso |
| SIG-004 | O arquivo foi alterado depois de assinado | Assinaturas múltiplas em sequência, carimbo de tempo LTV e preenchimento de campo permitido por DocMDP nível 2 ou 3 são legítimos. A análise diferencial do pyHanko classifica essas alterações como benignas e a regra respeita essa classificação (`changes_after[].benign`) |
| SIG-005 | A assinatura não cobre todo o arquivo | Alguns geradores antigos produzem ByteRange incompleto sem intenção maliciosa |
| SIG-006 | Foi feita uma alteração que a própria assinatura proibia | Interpretação divergente de DocMDP entre ferramentas |

**Regra de severidade de SIG-004:** Alta (−30) quando todas as alterações posteriores estão marcadas `benign: true`; Crítica (−50) quando qualquer alteração está marcada `benign: false`.

## 9.6 PROCESSAMENTO DOCUMENTAL (PROC) — 6 regras

| Código | Nome | Condição sobre o MND | Sev. | Imp. | Cl. | Cluster |
|---|---|---|---|---|---|---|
| PROC-001 | Indícios de OCR | `processing.ocr_detected` | Inform. | 0 | C | — |
| PROC-002 | Impressão virtual | `processing.virtual_printer` | Inform. | 0 | C | — |
| PROC-003 | Cadeia editor → editor | `processing.editor_over_generator` | Média | −12 | B | edicao-pdf |
| PROC-004 | Reexportação com perda de histórico | `processing.reexport_without_history` | Média | −10 | B | — |
| PROC-005 | Conversão de formato declarada | `processing.conversion_declared is not None` | Inform. | 0 | C | — |
| PROC-006 | Documento achatado | `processing.flattened` | Baixa | −5 | B | — |

**Mensagens e falsos positivos**

| Código | Mensagem ao usuário | Falso positivo conhecido |
|---|---|---|
| PROC-001 | O texto do documento foi obtido por reconhecimento óptico | Fluxo padrão de digitalização com OCR. **Não penaliza** |
| PROC-002 | O arquivo foi gerado por uma impressora virtual | "Imprimir em PDF" é fluxo legítimo e muito comum. **Não penaliza** |
| PROC-003 | O arquivo passou por editor de PDF depois de ter sido gerado por outro programa | Otimização, compressão e proteção corporativas produzem a mesma cadeia. **Convertida para Informativa** quando o Producer é compatível com fluxo institucional conhecido |
| PROC-004 | O arquivo foi reexportado e o histórico anterior foi perdido | Conversão para PDF/A remove histórico por especificação |
| PROC-005 | O arquivo foi convertido a partir de outro formato | Universal em documentos de escritório. **Não penaliza** |
| PROC-006 | Campos ou camadas do documento foram incorporados ao conteúdo | Achatamento é prática padrão antes de distribuir formulários preenchidos |

## 9.7 Listas de referência

Mantidas em `metaforense/rules/reference_lists.py`, versionadas com o código:

```python
SUITES_OFFICE = {"Microsoft Word", "Microsoft Excel", "Microsoft PowerPoint",
                 "LibreOffice", "OpenOffice", "Google Docs", "WPS Office", "Pages"}

EDITORES_PDF = {"Adobe Acrobat", "Foxit PhantomPDF", "Foxit PDF Editor", "Nitro Pro",
                "PDF-XChange Editor", "Sejda", "iLovePDF", "Smallpdf", "PDFelement",
                "Master PDF Editor", "LibreOffice Draw"}

IMPRESSORAS_VIRTUAIS = {"Microsoft Print to PDF", "PDFCreator", "CutePDF", "doPDF",
                        "Bullzip PDF Printer", "novaPDF", "Adobe PDF"}

GERADORES_OCR = {"ABBYY FineReader", "Tesseract", "Adobe Acrobat OCR", "OmniPage",
                 "Readiris", "ocrmypdf"}

# Preenchida por configuração local, sem recompilar a aplicação
PRODUTORES_INSTITUCIONAIS: set[str] = set()
```

`PRODUTORES_INSTITUCIONAIS` é lida de `config/produtores_institucionais.txt`. Quando o Producer do documento consta nessa lista, PROC-003 é convertida de Média para Informativa. É o mecanismo de calibração ao ambiente do banco sem tocar no código.

---

# 10. METODOLOGIA DO SCORE DE INTEGRIDADE

## 10.1 Dois eixos

Um score isolado tem falha estrutural: 85 num documento onde 100% das verificações rodaram não significa o mesmo que 85 onde apenas 40% rodaram.

| Eixo | O que mede | Escala |
|---|---|---|
| **Score de Integridade** | Achados sobre o que foi possível verificar | 0–100 |
| **Cobertura da Análise** | Quanto do escopo pretendido foi executado | 0–100% |

Os dois são sempre exibidos juntos e ambos entram no relatório. Cobertura abaixo do limiar força "Análise inconclusiva", independentemente do score. É isso que impede que ausência de metadados seja lida como fraude — a ausência não penaliza o score, reduz a cobertura.

## 10.2 Algoritmo

```
ENTRADA: findings (54), coverage

score = 100
trail = []

# ETAPA 1 — clusters
para cada cluster C:
    disparadas = [f para f em findings se f.cluster == C and f.status == DISPARADA]
    se len(disparadas) > 1:
        vencedora = max(disparadas, key=|penalty_raw|)
        vencedora.penalty_applied = vencedora.penalty_raw
        para as demais: penalty_applied = 0, nota = "absorvida pelo cluster C"

# ETAPA 2 — mitigadores
para cada mitigador M ativo:
    aplica redução sobre penalty_applied das regras-alvo

# ETAPA 3 — tetos por categoria
para cada categoria K:
    soma_K = soma(|penalty_applied| das regras de K)
    se soma_K > TETO[K]:
        fator = TETO[K] / soma_K
        aplica fator proporcional; registra em trail

# ETAPA 4 — soma
score = 100 − soma(|penalty_applied| de todas)
score = max(0, min(100, score))

# ETAPA 5 — faixa
classificacao = faixa(score)

# ETAPA 6 — sobreposições
se coverage.percent < 60:            classificacao = INCONCLUSIVA
se existe Classe A de severidade Crítica DISPARADA:  classificacao = CRITICA
se documento não pôde ser aberto:    classificacao = INCONCLUSIVA, score = None

SAÍDA: ScoreResult(score, coverage, classificacao, trail)
```

## 10.3 Tetos por categoria

Múltiplos achados na mesma categoria quase sempre decorrem de **um único evento de edição**. Sem teto, um "salvar como" no Acrobat dispara 6 regras de metadados e derruba o score em 50 pontos indevidamente.

| Categoria | Teto |
|---|---|
| Metadados | 30 |
| Estrutura | 40 |
| Revisões (conta dentro de Estrutura) | 45 |
| Fontes | 25 |
| Imagens | 30 |
| Processamento | 15 |
| **Assinaturas** | **sem teto** — ruptura de integridade criptográfica é decisiva |

## 10.4 Mitigadores

Não existem pontos positivos somando acima de 100. Fatores favoráveis **reduzem penalidades específicas**.

| Mitigador | Condição | Efeito |
|---|---|---|
| MIT-01 | SIG-002 ativa (conteúdo confere e nada mudou depois) | Neutraliza penalidades estruturais de revisões anteriores à assinatura |
| MIT-02 | Producer ∈ `PRODUTORES_INSTITUCIONAIS` | Converte PROC-003 de Média para Informativa |
| MIT-03 | IMG-005 com imagem repetida em todas as páginas na mesma posição | Rebaixa IMG-005 de Alta para Baixa (padrão de marca d'água) |
| MIT-04 | FONT-003 com múltiplos Producers no histórico XMP | Rebaixa FONT-003 de Média para Baixa (padrão de merge) |

## 10.5 Faixas de classificação

| Faixa | Classificação |
|---|---|
| 85–100 | Integridade elevada |
| 70–84 | Integridade elevada com observações |
| 45–69 | Integridade moderada — atenção |
| 20–44 | Integridade reduzida — anomalias relevantes |
| 0–19 | Integridade crítica |
| — | Análise inconclusiva (por sobreposição) |

**Justificativa da faixa superior em 85:** `ModDate > CreationDate` ocorre em praticamente todo PDF salvo mais de uma vez, inclusive legítimo. Com a faixa superior em 90, quase nenhum documento real alcançaria "integridade elevada" e o analista aprenderia a ignorar o score. A faixa em 85 absorve o ruído de base e preserva a credibilidade do indicador.

## 10.6 Regras de sobreposição

Têm precedência sobre a faixa numérica:

1. `coverage.percent < 60` → **Análise inconclusiva**
2. Qualquer regra Classe A de severidade Crítica disparada → **Integridade crítica**
3. Documento que não pôde ser aberto ou parseado → **Análise inconclusiva**, sem score

## 10.7 Trilha rastreável

Cada alteração do score é clicável e abre a evidência que a originou.

```
Documento: contrato_prestacao_servicos.pdf     SHA-256: 3f9a…c21b
Score inicial                                                    100
Cobertura da análise: 92%  (imagens não avaliadas — pdfimages expirou)

   0    META-007  Adobe Acrobat identificado como Producer
                  Classe C — neutro isoladamente
  −3    META-001  Arquivo salvo novamente 4 meses após a criação
                  Classe B — cluster "save-unico", maior penalidade do grupo
  −0    META-013  Par de identificadores divergente
                  absorvida pelo cluster "save-unico"
  −0    META-003  XMP e DocInfo discordam
                  absorvida pelo cluster "save-unico"
 −25    STRU-002  Revisão anterior recuperável e divergente (página 3)
                  Classe A — evidência verificável
  −0    STRU-001  Atualização incremental presente
                  absorvida pelo cluster "revisao"
 −20    IMG-005   Imagem sobreposta a texto (página 3)
                  Classe B — cluster "ocultacao", maior penalidade do grupo
  −0    IMG-008   Imagem inserida em revisão posterior
                  absorvida pelo cluster "ocultacao"
    —   IMG-001…  NÃO AVALIADA — pdfimages expirou

Teto de metadados: não atingido (3 de 30)
Teto de estrutura: não atingido (25 de 40)
Score final                                                       52
Classificação: Integridade moderada — atenção
```

## 10.8 O que o score nunca é

- Não é probabilidade de fraude
- Não é comparável entre documentos de tipos diferentes
- Não substitui a leitura dos achados
- Não é calibrado contra base estatística de fraudes reais — é calibrado contra corpus de manipulações conhecidas (seção 20)

Esta seção deve estar reproduzida no relatório, seção Limitações.

---

# 11. FERRAMENTAS FORENSES

## 11.1 Núcleo

| Ferramenta | Finalidade | Licença | Versão | Instalação | Distribuição junto |
|---|---|---|---|---|---|
| **ExifTool** | Metadados DocInfo, XMP, ICC, datas | Perl Artistic **ou** GPL v1+ | 13.59 | Não requer | Permitida |
| **qpdf** | Estrutura, xref, objetos, revisões, `--json` | Apache 2.0 | 12.4.0 | Não requer | Permitida, sem restrição |
| **Poppler utils** | `pdfinfo`, `pdffonts`, `pdfimages`, `pdftotext`, `pdftoppm` | **GPL-2.0** | 26.07 | Não requer | Permitida — ver 11.4 |
| **pikepdf** | Manipulação estrutural em Python sobre qpdf | MPL-2.0 | 10.13+ | pip | Permitida |
| **pyHanko** | Integridade de assinatura, análise diferencial de revisões | MIT | 0.36.1 | pip | Permitida |
| **pypdfium2** | Renderização de páginas para as evidências visuais | BSD-3 / Apache 2.0 | 4.30+ | pip | Permitida |

Bibliotecas de apoio: **pdfplumber** (MIT, extração de texto com coordenadas), **Pillow** (MIT-CMU, análise de imagens), **cryptography**/**asn1crypto** (dependências do pyHanko).

## 11.2 Comandos por ferramenta

| Ferramenta | Comando | Produz |
|---|---|---|
| ExifTool | `exiftool -j -a -G1 -struct -api largefilesupport=1 <cópia>` | JSON com todos os grupos de metadados |
| qpdf | `qpdf --check <cópia>` | Diagnóstico estrutural |
| qpdf | `qpdf --json --json-key=objects --json-key=pages <cópia>` | Árvore de objetos e páginas |
| qpdf | `qpdf --show-xref <cópia>` | Tabela de referências cruzadas |
| pdfinfo | `pdfinfo -meta -struct <cópia>` | Metadados e estrutura resumida |
| pdffonts | `pdffonts -loc <cópia>` | Tabela de fontes com localização |
| pdfimages | `pdfimages -list <cópia>` | Inventário de imagens com DPI |
| pdftotext | `pdftotext -bbox-layout <cópia> -` | Texto com coordenadas |
| pdftoppm | `pdftoppm -r 150 -png -f N -l N <cópia> <saída>` | Renderização de página |
| Extrator interno | `revisions.enumerate(<cópia>)` | Lista de revisões com offsets |
| Extrator interno | `revisions.extract(<cópia>, N)` | Bytes da revisão N |
| pikepdf | API Python | Objetos, streams, ObjStm, conteúdo ativo do catálogo |

## 11.3 Limitações conhecidas

| Ferramenta | Limitação | Mitigação |
|---|---|---|
| ExifTool | Cold start ~0,3s por invocação | Modo `-stay_open` quando houver lote |
| ExifTool | Caminhos Windows longos (corrigido na 13.07 com WindowsLongPath) | Exigir versão ≥ 13.07 no health check |
| qpdf | `--json` não expõe offsets de revisão | O extrator interno de revisões complementa |
| Poppler | Falha em PDFs severamente corrompidos | Status FAILED, cobertura reduzida |
| pyHanko | Requer Python ≥ 3.10 | Atendido por 3.12 |
| Extrator de revisões | Não recupera revisão quando o xref está destruído ou o PDF foi salvo com *Save As* | Status FAILED, STRU-002 fica NÃO AVALIADA |

## 11.4 Licenciamento — análise e decisão

**Cenário confirmado:** uso interno ao Banco da Amazônia, restrito a grupos específicos de empregados, sem distribuição a terceiros.

| Componente | Licença | Exposição no cenário confirmado |
|---|---|---|
| Poppler | GPL-2.0 | **Nenhuma.** O copyleft é acionado por distribuição a terceiros. Uso interno dentro da mesma pessoa jurídica não é distribuição |
| PySide6 | LGPL v3 | Requer incluir cópia da licença, indicar o que ela cobre e permitir substituição da biblioteca. **Atendido pelo build `--onedir`**, que mantém os DLLs do Qt como arquivos separados |
| PyInstaller | GPL 2.0 com exceção | Sem problema: a exceção permite empacotar aplicações comerciais e os bundles gerados podem ter qualquer licença |
| ExifTool | Artistic/GPL v1+ (escolha do usuário) | Sem obrigação relevante |
| qpdf, pikepdf, pyHanko, pypdfium2, pdfplumber, Pillow | Apache 2.0 / MPL-2.0 / MIT / BSD | Permissivas |

**Mitigação arquitetural obrigatória, independentemente do cenário:** o Poppler é invocado **exclusivamente via subprocesso**, nunca linkando contra `libpoppler`. A chamada de um executável separado é mera agregação, não obra derivada. Isso preserva a opção de, futuramente, distribuir a ferramenta a uma controlada ou parceiro sem refazer a arquitetura.

**Obrigação de build:** gerar `THIRD_PARTY_LICENSES.txt` com o texto integral de todas as licenças de terceiros, incluído no diretório de distribuição.

## 11.5 Ferramentas avaliadas e descartadas

| Ferramenta | Motivo |
|---|---|
| **PyMuPDF** | AGPL com licenciamento comercial pela Artifex. Tecnicamente excelente, mas AGPL em ambiente corporativo cria exposição desnecessária. Substituída por pikepdf + pypdfium2 |
| **Ghostscript** | AGPL, mesma razão. Não é necessário |
| **veraPDF** | Valida conformidade PDF/A, não integridade forense. Escopo diferente |
| **Origami** | Ruby — adiciona um runtime inteiro por ganho marginal |

## 11.6 Descoberta e health check

Ordem de resolução de cada ferramenta:

1. `tools/<ferramenta>/` dentro do diretório da aplicação (modo empacotado)
2. Caminho definido em `config/tools.json`
3. `PATH` do sistema

O health check executa o comando de versão de cada ferramenta na inicialização, com timeout de 5s, e registra versão e caminho. Nenhuma ausência bloqueia o uso da aplicação.

## 11.7 Extrator interno de revisões

Substitui o `pdftool.py` e absorve também o que `pdfid.py` e `pdf-parser.py` faziam. É um módulo da própria aplicação, em `infra/revisions/`, não uma ferramenta externa.

### 11.7.1 Por que interno

A recuperação de revisões anteriores de um PDF com atualizações incrementais é, em essência, uma truncagem: o arquivo cortado logo após um `%%EOF` anterior é um PDF válido daquela revisão, porque atualizações incrementais acrescentam ao fim sem alterar o que já existe. Não é preciso ferramenta externa para isso.

Fazer internamente é melhor que depender de um script de terceiro:

| Critério | Módulo interno | Script externo |
|---|---|---|
| Distribuição | Já vai no executável | Mais um artefato para baixar e embarcar |
| Testabilidade | Testes unitários diretos | Só por subprocesso |
| Controle de erro | Exceções tipadas | Parsing de texto de saída |
| Auditabilidade | Código sob revisão do projeto | Caixa-preta versionada por terceiro |
| Desempenho | Em processo | Novo interpretador Python por chamada |

### 11.7.2 Enumeração de revisões

```
1. Ler o arquivo em memória (bytes)
2. Localizar todas as ocorrências de b"%%EOF"
3. Para cada ocorrência, do fim para o começo:
   a. Truncar os bytes logo após a ocorrência
   b. Tentar abrir o buffer com pikepdf
   c. Se abrir e tiver contagem de páginas coerente: é revisão válida
   d. Se não abrir: era um %%EOF falso, dentro de um stream — descartar
4. Ordenar as revisões válidas por offset crescente
```

O passo 3c é o que resolve o problema dos marcadores falsos. `%%EOF` pode aparecer dentro de um stream — por exemplo num PDF embutido em outro. A validação por construção elimina esses candidatos sem heurística frágil: se o buffer truncado não abre como PDF, não era fronteira de revisão.

### 11.7.3 Comparação de conteúdo entre revisões

```
1. Para cada revisão, abrir o buffer truncado com pikepdf
2. Para cada página, normalizar o content stream:
   - descomprimir
   - remover operadores de espaçamento irrelevantes
   - ordenar recursos por nome
3. Calcular SHA-256 do content stream normalizado
4. Divergência = páginas cujo hash difere entre revisões consecutivas
```

O hash normalizado é o que alimenta `revisions.page_content_hashes` no MND e o que dispara STRU-002. A normalização evita falso positivo por recompressão sem mudança de conteúdo.

### 11.7.4 Conteúdo ativo — o que substitui o PDFiD

O PDFiD contava palavras-chave por varredura de texto, tratando ofuscação de nomes por heurística. O pikepdf resolve os nomes de verdade, lendo o catálogo:

| Elemento | Onde ler com pikepdf |
|---|---|
| JavaScript | `pdf.Root.Names.JavaScript` |
| Ação automática de abertura | `pdf.Root.OpenAction` |
| Ações adicionais | `pdf.Root.AA`, `page.AA` |
| Launch | varredura de `/S /Launch` nas ações |
| Arquivos embutidos | `pdf.Root.Names.EmbeddedFiles` |

É mais confiável que contagem de palavras-chave, porque a ofuscação de nomes (`/J#61vaScript`) é desfeita pelo próprio parser em vez de por regra de texto.

### 11.7.5 Objetos e streams — o que substitui o pdf-parser

O pikepdf dá acesso nativo a todos os objetos indiretos, inclusive os que estão dentro de object streams (`/ObjStm`), que era a razão principal de usar o `pdf-parser.py` com a opção `-O`. Objetos sobrescritos, órfãos e a árvore de páginas são lidos diretamente da API.

### 11.7.6 Limitações herdadas

Nenhuma dessas limitações é do módulo interno — são da própria técnica, e valeriam igualmente para qualquer ferramenta:

- Documento salvo com **Save As** não tem revisões anteriores para recuperar. O histórico é destruído na origem
- xref completamente destruído impede a validação por abertura; a revisão fica NÃO AVALIADA
- PDF linearizado e depois editado pode ter offsets inconsistentes; a validação por abertura descarta os candidatos inválidos

---

# 12. SEGURANÇA, PRIVACIDADE E CICLO DE VIDA DO DADO

## 12.1 Protocolo de ingestão

```
1.  Abrir o original em modo somente leitura (O_RDONLY)
2.  Calcular SHA-256 e SHA-1 do original
3.  Registrar nome, caminho, tamanho e timestamps NTFS
4.  Criar cópia de trabalho em diretório temporário isolado
5.  Calcular SHA-256 da cópia e confirmar igualdade com o original
6.  FECHAR o original
7.  Executar todas as ferramentas exclusivamente sobre a cópia
8.  Ao final, recalcular SHA-256 do original e confirmar inalteração
9.  Purgar o diretório temporário
```

O passo 6 é obrigatório: nenhum handle do arquivo original permanece aberto durante a análise.

## 12.2 Área temporária

- `%LOCALAPPDATA%\MetaForense\tmp\<uuid-da-analise>\`
- ACL restrita ao usuário corrente
- Configurável para disco criptografado ou RAM disk
- Limpeza garantida por bloco `finally` **e** varredura de órfãos na inicialização
- Sobrescrita antes da exclusão quando `config.secure_delete = true`

## 12.3 Ciclo de vida do dado

```
Documento selecionado
     ↓
Análise inteiramente em memória
     ↓
Artefatos temporários em %LOCALAPPDATA%\MetaForense\tmp\<uuid>\
(cópia de trabalho, renderizações, saídas das ferramentas)
     ↓
Relatório gerado → gravado onde o usuário escolher
     ↓
PURGA IMEDIATA de tudo: memória e disco
```

**Gatilhos de purga:**

| Gatilho | Comportamento |
|---|---|
| Relatório gerado | Purga imediata, sem confirmação |
| Usuário fecha a análise | Confirmação, depois purga |
| Usuário fecha a aplicação | Purga imediata |
| Cancelamento | Purga imediata |
| Encerramento abrupto | Varredura de órfãos na próxima inicialização |

## 12.4 Não existe persistência

Removidos do escopo, por decisão do responsável pelo projeto:

- Lista de análises recentes
- Histórico de análises
- Reabertura de análise anterior
- Comparação entre análises distintas
- Selo de integridade com hash encadeado
- Registro de comandos executados
- Política de retenção

**O relatório PDF é o único artefato que sobrevive à análise.**

## 12.5 Privacidade

Dois requisitos de implementação, não negociáveis:

1. **Logs jamais contêm conteúdo do documento.** Registram códigos de regra, offsets, hashes e contagens — nunca texto extraído, nomes ou valores.
2. **O MND armazena hash e geometria de texto, nunca texto em claro.** O texto em claro existe apenas em memória durante a análise e só é materializado quando é a própria evidência (ex.: texto legível sob imagem sobreposta), e nesse caso apenas no relatório, se o analista o incluir.

## 12.6 Rede

A aplicação **não abre socket em nenhuma circunstância**. Requisito verificável: o teste `test_no_network` executa uma análise completa com `socket.socket` monkeypatched para levantar exceção. Qualquer tentativa de conexão faz o teste falhar.

---

# 13. RELATÓRIO

## 13.1 Formatos

| Formato | Uso |
|---|---|
| **PDF** (padrão) | Anexo ao parecer de análise |
| **HTML** | Navegação com evidências expandíveis, envio interno |
| **JSON** | Integração e reprocessamento |

## 13.2 Autossuficiência

Como o relatório é o único artefato que sobrevive, ele **não pode referenciar imagens externas nem depender da aplicação para ser interpretado**.

**Requisito:** todas as evidências visuais são embutidas no próprio PDF — recortes de página, comparações antes/depois, destaques. Tamanho estimado: 2 a 6 MB.

## 13.3 Estrutura

```
CAPA           documento, SHA-256, data/hora, classificação, score, cobertura
1  RESUMO             o que foi encontrado, em linguagem corrente
2  METADADOS          painel completo e legível
3  ACHADOS            um por página do relatório, com a evidência visual embutida
4  PÁGINAS AFETADAS   renderizações com destaque; comparações antes/depois
5  LIMITAÇÕES         o que não foi verificado e por quê
6  OBSERVAÇÕES DO ANALISTA   campo livre, identificado como manifestação humana
ANEXO  Dados técnicos   (opcional, marcado na geração)
```

## 13.4 O que permanece no relatório

Com a rastreabilidade formal cancelada, permanecem apenas quatro itens de identificação — meia página, o mínimo para o anexo ser interpretável isoladamente:

| Item | Motivo |
|---|---|
| **SHA-256 do documento** | Amarra o anexo ao arquivo específico |
| **Data e hora da análise** | Contextualiza o anexo |
| **Versão da aplicação** | Permite saber com qual versão o resultado foi produzido |
| **Lista de verificações não realizadas** | Evita que o parecer afirme mais do que a análise suportou |

## 13.5 Conclusões — formulações padronizadas

Texto gerado por template vinculado à classificação, nunca livre:

| Classificação | Texto |
|---|---|
| Integridade elevada | "Não foram identificadas anomalias técnicas relevantes nas verificações realizadas. Registra-se que a análise se limita a características estruturais e de metadados do arquivo e não avalia a veracidade material de seu conteúdo." |
| Elevada com observações | "Foram identificadas ocorrências técnicas de baixa severidade, compatíveis com fluxos legítimos de produção documental. Não foram identificados indícios de alteração do conteúdo." |
| Moderada — atenção | "Foram identificadas anomalias técnicas que, embora não constituam evidência de alteração, recomendam verificação documental complementar." |
| Reduzida | "Foram identificadas anomalias técnicas relevantes, incluindo [N] indícios consistentes de modificação posterior à criação do documento. Recomenda-se análise documental complementar." |
| Crítica | "Foi identificada evidência técnica verificável de modificação do documento após sua criação ou assinatura, detalhada na seção [X]. Recomenda-se análise pericial." |
| Inconclusiva | "A análise não alcançou cobertura suficiente para conclusão técnica ([N]% do escopo). As verificações indisponíveis estão listadas na seção 5. Recomenda-se nova análise com [condições]." |

**Proibido em texto gerado automaticamente:** "documento falso", "documento verdadeiro", "fraudulento", "autêntico", "adulterado". Esses termos só podem aparecer no campo livre de observações do analista, e o relatório identifica esse campo como manifestação humana.

---

# 14. LOGS E MODO DIAGNÓSTICO

**Decisão:** nenhum log por padrão.

| Aspecto | Definição |
|---|---|
| Padrão | Desligado. Nada é gravado em disco |
| Ativação | Pelo usuário, em Configurações → "Modo diagnóstico" |
| Conteúdo permitido | Códigos de erro, exceções, versões de ferramentas, códigos de retorno, durações, contagens |
| Conteúdo proibido | Texto do documento, nomes, valores, metadados em claro, caminho completo do arquivo analisado |
| Local | `%LOCALAPPDATA%\MetaForense\diagnostico\metaforense-YYYYMMDD.log` |
| Rotação | Máximo 5 arquivos, 5 MB cada |
| Desativação | Ao desligar o modo, os logs existentes são apagados mediante confirmação |

Formato de linha: `2026-09-18T13:42:07-03:00 | ERROR | executors.poppler | TIMEOUT pdfimages after 60000ms | rc=None`

O nome do arquivo analisado aparece no log apenas como hash abreviado, nunca em claro.

---

# 15. TRATAMENTO DE ERROS

## 15.1 Taxonomia

| Classe | Exemplo | Comportamento |
|---|---|---|
| **Recuperável — ferramenta** | Timeout, retorno ≠ 0, ausência | `ToolStatus` correspondente. Análise continua. Cobertura reduzida |
| **Recuperável — parsing** | JSON malformado, campo inesperado | Domínio marcado indisponível com motivo. Análise continua |
| **Recuperável — arquivo** | PDF com senha de usuário | Solicita senha; sem senha, cobertura reduzida |
| **Fatal — arquivo** | Não é PDF, arquivo vazio, ilegível | Análise encerra. Classificação: Inconclusiva, sem score |
| **Fatal — ambiente** | Sem espaço em disco, sem permissão de escrita no temporário | Mensagem clara, purga, retorno a T1 |
| **Inesperado** | Exceção não prevista | Captura no orquestrador, purga garantida, mensagem genérica, registro apenas em modo diagnóstico |

## 15.2 Princípios

1. **Nenhum erro deixa resíduo em disco.** Toda saída do pipeline passa pela purga
2. **Nenhum erro é silencioso para o usuário.** Se algo não foi verificado, o painel e o relatório dizem o quê e por quê
3. **Nenhum erro vira aprovação.** Falha nunca se traduz em "sem anomalias"
4. **A interface nunca trava.** Toda exceção em worker thread é capturada e emitida como sinal

## 15.3 Mensagens ao usuário

| Situação | Mensagem |
|---|---|
| Arquivo não é PDF | "Este arquivo não é um PDF válido. A análise não pôde ser realizada." |
| PDF protegido por senha | "Este PDF exige senha para ser lido. Informe a senha ou prossiga com análise parcial." |
| Ferramenta ausente | "A verificação de [domínio] não pôde ser realizada: [ferramenta] não está disponível. O resultado indica cobertura reduzida." |
| Timeout | "A verificação de [domínio] excedeu o tempo limite e não foi concluída." |
| Sem espaço em disco | "Não há espaço suficiente para criar a cópia de trabalho. Libere espaço e tente novamente." |
| Erro inesperado | "Ocorreu um erro durante a análise. Os dados temporários foram removidos. Ative o modo diagnóstico em Configurações para registrar detalhes." |

---

# 16. ESTRUTURA DE PASTAS

## 16.1 Repositório

```
metaforense/
├── pyproject.toml
├── README.md
├── DOCUMENT_FORENSICS_SPEC.md
├── DEVELOPMENT_PROMPT.md
├── SETUP_GUIDE.md
├── THIRD_PARTY_LICENSES.txt
│
├── src/metaforense/
│   ├── __init__.py
│   ├── __main__.py
│   │
│   ├── domain/                      # sem I/O, sem Qt
│   │   ├── model/
│   │   │   ├── identity.py          # DocumentIdentity, OriginalPath, WorkingPath
│   │   │   ├── mnd.py               # NormalizedDocumentModel e subestruturas
│   │   │   ├── finding.py           # Finding, Evidence, Severity, EvidenceClass
│   │   │   ├── coverage.py          # Coverage
│   │   │   └── score.py             # ScoreResult, ScoreStep
│   │   ├── rules/
│   │   │   ├── engine.py            # avaliação, resolução de requires
│   │   │   ├── spec.py              # RuleSpec
│   │   │   ├── reference_lists.py
│   │   │   ├── meta.py              # META-001..013
│   │   │   ├── structure.py         # STRU-001..014
│   │   │   ├── fonts.py             # FONT-001..007
│   │   │   ├── images.py            # IMG-001..008
│   │   │   ├── signatures.py        # SIG-001..006
│   │   │   ├── processing.py        # PROC-001..006
│   │   │   └── catalog.py           # registro das 54
│   │   ├── scoring/
│   │   │   ├── engine.py
│   │   │   ├── clusters.py
│   │   │   ├── caps.py
│   │   │   ├── mitigators.py
│   │   │   └── bands.py
│   │   └── evidence/
│   │       └── manager.py
│   │
│   ├── infra/
│   │   ├── intake/
│   │   │   ├── ingest.py
│   │   │   ├── hashing.py
│   │   │   └── purge.py
│   │   ├── toolchain/
│   │   │   ├── discovery.py
│   │   │   └── health.py
│   │   ├── executors/
│   │   │   ├── base.py              # ToolResult, ToolStatus, runner
│   │   │   ├── exiftool.py
│   │   │   ├── qpdf.py
│   │   │   ├── poppler.py
│   │   │   ├── pikepdf_exec.py
│   │   │   └── pyhanko_exec.py
│   │   ├── parsers/
│   │   │   ├── exiftool_parser.py
│   │   │   ├── qpdf_parser.py
│   │   │   └── poppler_parser.py
│   │   ├── normalizer/
│   │   │   └── build_mnd.py
│   │   ├── revisions/               # extrator interno de revisões
│   │   │   ├── enumerate.py         # varre %%EOF e valida candidatos
│   │   │   └── extract.py           # materializa a revisão N
│   │   ├── rendering/
│   │   │   ├── pages.py             # pypdfium2
│   │   │   └── revisions.py
│   │   └── diagnostics/
│   │       └── logger.py
│   │
│   ├── app/
│   │   ├── orchestrator.py
│   │   ├── config.py
│   │   └── reporting/
│   │       ├── pdf_report.py
│   │       ├── html_report.py
│   │       ├── json_report.py
│   │       └── templates/
│   │
│   └── ui/
│       ├── main_window.py
│       ├── screens/
│       │   ├── t1_inicio.py
│       │   ├── t2_processamento.py
│       │   ├── t3_painel.py
│       │   ├── t4_achado.py
│       │   ├── t5_linha_tempo.py
│       │   ├── t6_tecnico.py
│       │   └── t7_relatorio.py
│       ├── widgets/
│       │   ├── tira_paginas.py
│       │   ├── cartao_achado.py
│       │   ├── painel_metadados.py
│       │   ├── faixa_classificacao.py
│       │   └── comparador_revisoes.py
│       ├── viewmodels/
│       └── theme/
│           ├── colors.py            # paleta BASA
│           └── typography.py
│
├── tools/                           # ferramentas embarcadas
│   ├── exiftool/
│   ├── qpdf/
│   └── poppler/
│
├── config/
│   ├── tools.json
│   ├── settings.json
│   └── produtores_institucionais.txt
│
├── scripts/
│   ├── health_check.py
│   ├── gerar_corpus.py              # gerador sintético
│   ├── harvest_corpus.py
│   ├── calibrar.py
│   └── build_windows.py
│
├── corpus/
│   ├── limpos/                      # produzidos pelo responsável
│   ├── alterados/                   # gerados por script
│   └── gabaritos/                   # JSON de verdade-fundamental
│
└── tests/
    ├── unit/
    ├── fixtures/                    # MND congelados em JSON
    ├── integration/
    └── regression/
```

## 16.2 Runtime em disco

```
%LOCALAPPDATA%\MetaForense\
├── tmp\<uuid-da-analise>\           # purgado ao fim de cada análise
└── diagnostico\                     # só existe em modo diagnóstico
```

Nenhum outro diretório é criado. Não há pasta de histórico, de cache de análise ou de banco de dados.

---

# 17. DEPENDÊNCIAS

## 17.1 Python

```
python = "3.12.*"

# runtime
PySide6         >= 6.8, < 7
pikepdf         >= 10.13
pyHanko[image-support,opentype] >= 0.36
pypdfium2       >= 4.30
pdfplumber      >= 0.11
Pillow          >= 10.4
reportlab       >= 4.2

# desenvolvimento
pytest          >= 8.3
pytest-qt       >= 4.4
ruff            >= 0.6
mypy            >= 1.11
pyinstaller     >= 6.21
```

## 17.2 Binários externos

| Binário | Versão mínima | Origem |
|---|---|---|
| exiftool.exe | 13.07 (recomendada 13.59) | exiftool.org |
| qpdf.exe | 12.0 (recomendada 12.4.0) | github.com/qpdf/qpdf/releases |
| Poppler utils | 24.08 (recomendada 26.07) | github.com/oschwartz10612/poppler-windows |

---

# 18. INSTALAÇÃO

Procedimento completo no `SETUP_GUIDE.md`. Resumo normativo:

```
C:\metaforense\
├── tools\exiftool\exiftool.exe          # renomeado de exiftool(-k).exe
├── tools\exiftool\exiftool_files\       # NÃO separar do executável
├── tools\qpdf\qpdf-12.4.0\bin\qpdf.exe
└── tools\poppler\poppler-26.07.0\Library\bin\
```

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
python scripts\health_check.py      # deve reportar 6/6
```

**Armadilha conhecida:** o ExifTool para Windows é distribuído como `exiftool(-k).exe`. Sem a renomeação para `exiftool.exe`, o programa abre janela interativa e trava a automação.

---

# 19. BUILD E DISTRIBUIÇÃO

## 19.1 Build

```powershell
python scripts\build_windows.py
```

O script executa:

1. Limpeza de `build/` e `dist/`
2. `pyinstaller --onedir --windowed --name MetaForense --icon assets/metaforense.ico src/metaforense/__main__.py`
3. Cópia de `tools/` para `dist/MetaForense/tools/`
4. Cópia de `config/` para `dist/MetaForense/config/`
5. Geração e cópia de `THIRD_PARTY_LICENSES.txt`
6. Assinatura de código, se o certificado estiver configurado
7. Teste de fumaça: executa o binário com `--health-check` e confere retorno 0

## 19.2 Modo --onedir é obrigatório

Não usar `--onefile`. Razões:

1. **LGPL do Qt** — o usuário deve poder substituir os DLLs do Qt por versões próprias. `--onedir` mantém os DLLs como arquivos separados e atende a obrigação na prática
2. Ferramentas embarcadas precisam ser executáveis a partir do disco
3. Tempo de inicialização muito menor

## 19.3 Assinatura de código

```powershell
signtool sign /fd SHA256 /a /tr http://timestamp.digicert.com /td SHA256 dist\MetaForense\MetaForense.exe
```

Sem certificado, o Windows SmartScreen exibe aviso em cada máquina. Para distribuição interna sem certificado, orientar: botão direito → Propriedades → Desbloquear.

## 19.4 Distribuição

- Pasta `dist/MetaForense/` compactada em ZIP
- Distribuição por canal interno do banco, a grupos autorizados
- Sem instalador MSI no MVP
- Nenhuma atualização automática — a aplicação não acessa a rede

---

# 20. TESTES E CORPUS DE CALIBRAÇÃO

## 20.1 Pirâmide de testes

| Nível | Escopo | Ferramenta |
|---|---|---|
| Unitário | Regras contra fixtures JSON de MND; motor de score; clusters, tetos, mitigadores | pytest |
| Integração | Executores contra PDFs reais; construção do MND ponta a ponta | pytest |
| Regressão | Corpus completo, comparado a gabaritos congelados | pytest |
| Interface | Fluxos de tela, cancelamento, purga | pytest-qt |
| Segurança | `test_no_network`, `test_original_unchanged`, `test_no_residue` | pytest |

## 20.2 Testes obrigatórios de segurança

```python
def test_no_network():
    """Nenhuma análise abre socket."""
    # socket.socket monkeypatched para levantar exceção
    # análise completa do corpus deve concluir sem erro

def test_original_unchanged():
    """SHA-256 do original idêntico antes e depois, para 100% do corpus."""

def test_no_residue():
    """Zero arquivos temporários após: conclusão, cancelamento e kill -9."""

def test_original_never_passed_to_tools():
    """Nenhum executor recebe OriginalPath. Verificado por mypy --strict
       e por inspeção dos argv registrados."""
```

## 20.3 Corpus de calibração

Sem documentos de referência com manipulação conhecida é impossível calibrar os pesos do score. O corpus tem duas metades, de origens diferentes.

### 20.3.1 Metade sintética — gerada por script, custo zero

`scripts/gerar_corpus.py` produz ~25 documentos alterados a partir de arquivos-base inventados, cada um com gabarito JSON declarando a manipulação e as regras que deveriam disparar.

| Manipulação gerada | Biblioteca | Regras validadas |
|---|---|---|
| Atualização incremental sobrescrevendo objeto de página | pikepdf | STRU-001, STRU-002, STRU-005 |
| Página inserida / removida / substituída em revisão posterior | pikepdf | STRU-013 |
| Metadados removidos (total e seletivo) | pikepdf | META-007, META-008 |
| Datas adulteradas (ModDate < CreationDate, data futura) | pikepdf | META-002, META-012 |
| Par /ID divergente | pikepdf | META-013 |
| Imagem sobreposta a região de texto | pikepdf + Pillow | IMG-005, IMG-008 |
| Segundo subset da mesma fonte base | pikepdf | FONT-003 |
| Merge de dois documentos distintos | pikepdf | FONT-003, PROC-003 |
| xref corrompido exigindo reconstrução | manipulação de bytes | STRU-003 |
| Assinar e depois alterar | pyHanko (certificado autoassinado gerado pelo script) | SIG-003, SIG-004, SIG-005 |

**Nenhum documento real, nenhum dado de cliente, nenhum caso do banco.** O gerador fabrica o defeito para verificar se o detector o encontra. Esses arquivos tornam-se também a suíte de regressão permanente.

### 20.3.2 Metade legítima — produzida pelo responsável

O gerador não consegue produzir documentos **legítimos realistas**. Scanner real, Print to PDF, assinatura Gov.br, camada de OCR e PDF de sistema têm particularidades estruturais que nenhum script reproduz fielmente — e são justamente eles que definem a linha de base do que é normal, ou seja, o que evita falso positivo.

**Ação do responsável — 30 a 45 minutos, a partir de UM documento sem qualquer informação sensível** (norma pública, texto digitado, comunicado já divulgado):

| # | Como produzir | Tempo |
|---|---|---|
| 1 | Word → Salvar como PDF | 1 min |
| 2 | Word → Imprimir → Microsoft Print to PDF | 1 min |
| 3 | Imprimir em papel → digitalizar na multifuncional a 300 dpi | 5 min |
| 4 | Mesma digitalização, com OCR ativado | 3 min |
| 5 | Navegador → imprimir página web em PDF | 1 min |
| 6 | Excel → exportar PDF | 2 min |
| 7 | Assinar o item 1 com certificado ICP-Brasil | 3 min |
| 8 | Assinar o item 1 pelo Gov.br | 5 min |
| 9 | PDF gerado por sistema interno do banco, sem dados de cliente (relatório em branco, formulário vazio) | 5 min |
| 10 | Boleto ou extrato de conta pessoal do próprio responsável — opcional | 2 min |

Destino: `corpus/limpos/`.

### 20.3.3 Critério de calibração

| Métrica | Alvo |
|---|---|
| Falso positivo em `corpus/limpos/` para regras de severidade Média ou superior | < 15% |
| Score de todos os `corpus/limpos/` | ≥ 70 |
| Score dos `corpus/alterados/` estruturalmente detectáveis | ≤ 60 |
| Documentos limpos classificados como "Integridade crítica" | 0 |
| Regra Classe A disparada em cada arquivo de `alterados/` cuja manipulação seja estruturalmente detectável | 100% |

**Caso de controle obrigatório:** um documento editado na origem e reexportado uma única vez deve resultar em score alto, e o relatório deve registrar explicitamente essa limitação. Esse caso não é falha do sistema — é o limite declarado do método.

---

# 21. ROADMAP DO MVP

## MVP 0 — Fundação e calibração

**Objetivo:** ambiente operacional e base de referência.
**Funcionalidades:** scripts de validação de cada ferramenta; `gerar_corpus.py`; corpus legítimo do responsável; `harvest_corpus.py` que roda todas as ferramentas sobre todo o corpus e salva as saídas brutas.
**Dependências:** nenhuma.
**Ação do responsável:** instalar as ferramentas (SETUP_GUIDE); produzir os 10 PDFs legítimos (20.3.2).
**Critério de aceite:** `python scripts/health_check.py` reporta 6/6 com versões; `harvest_corpus.py` produz saída bruta para 100% dos arquivos do corpus sem exceção não tratada.

## MVP 1 — Ingestão e custódia

**Objetivo:** preservação de evidência funcionando, sem interface.
**Funcionalidades:** ingestão, SHA-256/SHA-1, cópia isolada, verificação de inalteração, purga garantida, varredura de órfãos.
**Dependências:** MVP 0.
**Ação do responsável:** testar com arquivo em rede e com nome contendo acentos e caminho longo.
**Critério de aceite:** hash do original idêntico antes e depois em 100% do corpus; zero arquivos temporários remanescentes, inclusive após encerramento forçado do processo durante a análise.

## MVP 2 — Executores e Modelo Normalizado

**Objetivo:** traduzir saída de ferramenta em estrutura de domínio.
**Funcionalidades:** adaptador por ferramenta com timeout e status; parsers; normalizador; MND completo para metadados, estrutura e revisões.
**Dependências:** MVP 1.
**Ação do responsável:** revisar o MND — é o contrato central e alterá-lo depois é caro.
**Critério de aceite:** MND populado para 100% do corpus; ferramenta ausente ou expirada produz `NOT_AVAILABLE`/`TIMEOUT` sem interromper as demais; fixtures JSON congeladas para regressão.

## MVP 3 — Fontes, imagens e processamento

**Objetivo:** completar o MND.
**Funcionalidades:** pdffonts, pdfimages, pdfplumber com bounding boxes, análise de imagem com Pillow, detecção de OCR e impressão virtual.
**Dependências:** MVP 2.
**Ação do responsável:** validar os achados de fonte contra 3 documentos do corpus manualmente.
**Critério de aceite:** MND completo em todos os domínios; tabelas fonte×página e imagem×página corretas em amostra verificada manualmente.

## MVP 4 — Integridade de assinatura e recuperação de revisões

**Objetivo:** habilitar as evidências de Classe A.
**Funcionalidades:** pyHanko com análise diferencial (sem validação de certificado); extrator interno de revisões (seção 11.7); renderização comparativa com pypdfium2.
**Dependências:** MVP 2.
**Ação do responsável:** fornecer ao menos 2 PDFs assinados de fluxos distintos (itens 7 e 8 do corpus legítimo).
**Critério de aceite:** documento assinado-e-depois-editado do corpus sintético detectado como tal; revisões anteriores extraídas e renderizadas para todos os arquivos do corpus com múltiplos EOF; nenhuma chamada a truststore, CRL ou OCSP em qualquer caminho de código.

## MVP 5 — Motor de regras

**Objetivo:** regras funcionando, **sem score ainda**.
**Funcionalidades:** motor declarativo; as 54 regras; resolução de `requires`; status NÃO AVALIADA; cálculo de cobertura.
**Dependências:** MVPs 2–4.
**Ação do responsável:** revisar cada regra contra os gabaritos do corpus. Aqui aparecem regras que faltam e regras que sobram — é o propósito da etapa.
**Critério de aceite:** falso positivo em `limpos/` abaixo de 15% para severidade Média ou superior; ao menos uma regra Classe A dispara em cada arquivo de `alterados/` estruturalmente detectável.

## MVP 6 — Score de Integridade

**Objetivo:** score calibrado com trilha rastreável.
**Funcionalidades:** clusters, tetos, mitigadores, faixas, sobreposições, trilha completa.
**Dependências:** MVP 5.
**Ação do responsável:** sessão de calibração conjunta — rodar o corpus, comparar score obtido com a expectativa por arquivo, ajustar pesos, repetir. Reservar 3 a 4 horas.
**Critério de aceite:** os alvos da seção 20.3.3, integralmente.

## MVP 7 — Interface completa

**Objetivo:** aplicação utilizável por analista não técnico.
**Funcionalidades:** T1 a T6, tira de páginas com miniaturas reais, comparador de revisões, painel de metadados, anotações do analista.
**Dependências:** MVP 6.
**Ação do responsável:** teste com 2 analistas reais que não participaram do projeto, sem treinamento prévio, observando onde travam.
**Critério de aceite:** analista sem treinamento conclui uma análise e localiza a evidência de um achado específico em menos de 5 minutos; interface responsiva durante o processamento; cancelamento funciona e purga os temporários.

## MVP 8 — Relatório e empacotamento

**Objetivo:** executável distribuível.
**Funcionalidades:** relatórios PDF/HTML/JSON com evidências embutidas; build PyInstaller `--onedir`; ferramentas embarcadas; `THIRD_PARTY_LICENSES.txt`; assinatura de código; teste em máquina limpa.
**Dependências:** MVP 7.
**Ação do responsável:** obter certificado de code signing; disponibilizar máquina Windows limpa para teste.
**Critério de aceite:** executável roda em Windows 10 e 11 recém-instalados, sem Python e sem nenhuma ferramenta pré-instalada; relatório PDF abre corretamente em Acrobat e no Edge; arquivo de licenças de terceiros presente e completo; `test_no_network` passa contra o executável empacotado.

---

# 22. CRITÉRIOS DE ACEITE DO PRODUTO

O MetaForense é considerado pronto quando **todos** os itens abaixo são verdadeiros:

## 22.1 Funcionais

| # | Critério |
|---|---|
| F-01 | Analista sem treinamento conclui uma análise e encontra a evidência de um achado em < 5 min |
| F-02 | As 54 regras estão implementadas e cobertas por teste unitário |
| F-03 | Toda alteração do score é clicável e abre a evidência que a originou |
| F-04 | Regra cujo dado está ausente aparece como NÃO AVALIADA, nunca como aprovada |
| F-05 | Cobertura < 60% força classificação Inconclusiva, independentemente do score |
| F-06 | Revisões anteriores são extraídas e renderizadas lado a lado quando recuperáveis |
| F-07 | Documento assinado e depois alterado é detectado sem qualquer validação de certificado |
| F-08 | Relatório PDF é autossuficiente: abre e é interpretável sem a aplicação |
| F-09 | Nenhum texto gerado automaticamente usa "falso", "verdadeiro", "fraudulento" ou "autêntico" |
| F-10 | O aviso de limitação aparece em T3 e no relatório |

## 22.2 Não funcionais

| # | Critério |
|---|---|
| NF-01 | SHA-256 do original idêntico antes e depois, em 100% dos casos |
| NF-02 | Zero resíduo em disco após conclusão, cancelamento ou encerramento forçado |
| NF-03 | Nenhum socket é aberto em qualquer caminho de execução (`test_no_network`) |
| NF-04 | Nenhum executor recebe o caminho do arquivo original (`mypy --strict` + inspeção de argv) |
| NF-05 | Logs, quando ativados, não contêm conteúdo do documento |
| NF-06 | Interface não congela durante o processamento |
| NF-07 | Análise de PDF de 7 páginas conclui em < 30s em máquina corporativa padrão |
| NF-08 | Executável roda em Windows 10 e 11 limpos, sem dependências instaladas |
| NF-09 | Contraste mínimo 4.5:1 para texto corrido; relatório legível em preto e branco |
| NF-10 | `THIRD_PARTY_LICENSES.txt` presente e completo na distribuição |

## 22.3 De calibração

Os cinco alvos da seção 20.3.3.

---

# 23. ANEXOS

## 23.1 Decisões registradas

| # | Decisão | Definição | Data |
|---|---|---|---|
| D-01 | Nome do produto | MetaForense | 18/09/2026 |
| D-02 | Cenário de distribuição | Uso interno ao BASA, grupos restritos. Poppler mantido | 18/09/2026 |
| D-03 | Persistência | Nenhuma. Purga após emissão do relatório | 18/09/2026 |
| D-04 | Rastreabilidade formal | Cancelada. O relatório PDF é o artefato; o parecer é do analista | 18/09/2026 |
| D-05 | Assinaturas digitais | Apenas integridade do arquivo assinado. Sem validação de certificado, cadeia, ICP-Brasil, revogação ou carimbo de tempo | 18/09/2026 |
| D-06 | Truststore ICP-Brasil | Cancelado, decorrência de D-05 | 18/09/2026 |
| D-07 | Score | Dois eixos: Integridade (0–100) + Cobertura (0–100%) | 18/09/2026 |
| D-08 | Faixa superior | 85–100, não 90–100 | 18/09/2026 |
| D-09 | Relatório | Autossuficiente, com evidências embutidas (2–6 MB) | 18/09/2026 |
| D-10 | Log operacional | Desligado por padrão; modo diagnóstico ativável, sem conteúdo de documento | 18/09/2026 |
| D-11 | Corpus | Gerador sintético (~25 arquivos) + 10 PDFs legítimos do responsável | 18/09/2026 |
| D-12 | Identidade visual | Paleta oficial BASA; tipografia de sistema Windows | 18/09/2026 |
| D-13 | PyMuPDF e Ghostscript | Descartados por AGPL. Substituídos por pikepdf + pypdfium2 | 18/09/2026 |
| D-14 | Certificado de code signing | Pendente. Não bloqueia MVPs 0–7 | — |
| D-15 | Ferramentas Didier Stevens | Removidas. Extração de revisões, leitura de conteúdo ativo e acesso a objetos passam a ser internos (seção 11.7), sobre pikepdf. Motivo: o download do `pdftool_V0_0_1.zip` é bloqueado por proxy corporativo, e a capacidade é melhor implementada internamente | 18/09/2026 |

## 23.2 Glossário

| Termo | Definição |
|---|---|
| **Atualização incremental** | Mecanismo do PDF em que alterações são acrescentadas ao fim do arquivo sem modificar o conteúdo original, preservando as versões anteriores dentro do mesmo arquivo |
| **Classe de evidência** | Classificação A/B/C que distingue alteração verificável, inconsistência interna e característica técnica |
| **Cluster** | Grupo de regras que descrevem o mesmo evento de edição; aplica-se a maior penalidade, não a soma |
| **Cobertura** | Percentual do escopo pretendido de análise que foi efetivamente executado |
| **DocInfo** | Dicionário de metadados clássico do PDF |
| **DocMDP** | Política de permissão de modificação embutida em uma assinatura digital |
| **MND** | Modelo Normalizado do Documento — estrutura intermediária entre ferramentas e regras |
| **Mitigador** | Fator favorável que reduz penalidades específicas, sem somar pontos |
| **Subset tag** | Prefixo de seis letras que identifica um subconjunto incorporado de fonte |
| **Teto** | Limite máximo de penalidade por categoria |
| **XMP** | Metadados em XML embutidos no PDF, paralelos ao DocInfo |
| **xref** | Tabela de referências cruzadas que mapeia objetos a posições no arquivo |

## 23.3 Fontes consultadas

- ExifTool — https://www.exiftool.org/ · histórico: https://exiftool.sourceforge.net/history.html
- qpdf — https://github.com/qpdf/qpdf · documentação: https://qpdf.readthedocs.io/
- Poppler — https://poppler.freedesktop.org/releases.html · Windows: https://github.com/oschwartz10612/poppler-windows
- pikepdf — https://pikepdf.readthedocs.io/
- pyHanko — https://github.com/MatthiasValvekens/pyHanko · docs: https://docs.pyhanko.eu/
- PyInstaller, licença — https://pyinstaller.org/en/stable/license.html
- Licenciamento PySide6 / LGPL — https://www.pythonguis.com/faq/licensing-differences-between-pyqt6-and-pyside6/

---

**FIM DA ESPECIFICAÇÃO**

Nenhum requisito deste documento pode ser alterado sem autorização expressa do responsável pelo projeto. Divergências encontradas durante a implementação devem ser levantadas e decididas antes de codificar em torno delas.
