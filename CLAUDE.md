# CLAUDE.md — MetaForense

Guia de contexto para qualquer sessão de desenvolvimento (humana ou de IA) neste repositório.

## Fonte de verdade

**[DOCUMENT_FORENSICS_SPEC.md](DOCUMENT_FORENSICS_SPEC.md)** é a especificação funcional e técnica oficial, aprovada pelo responsável pelo projeto (Jânio Heron Neves — Banco da Amazônia S.A.). Contém visão de produto, arquitetura, o Modelo Normalizado do Documento (MND), as 54 regras de negócio, a metodologia do Score de Integridade, requisitos de segurança e o roadmap do MVP. Nenhum requisito ali pode ser reinterpretado ou "melhorado" por iniciativa própria — divergências encontradas durante a implementação são levantadas e decididas antes de codificar em torno delas, e registradas em `DECISOES.md`.

## As 9 invariantes

Violar qualquer uma é falha grave. Se uma instrução de desenvolvimento conflitar com alguma delas, o trabalho para e o responsável é avisado — nunca se segue em frente.

1. **A aplicação nunca abre conexão de rede.** Nenhum socket, em nenhum caminho de execução, em nenhuma circunstância. Vale para o código da aplicação; o ambiente de desenvolvimento pode usar pip normalmente.
2. **O arquivo original nunca é alterado.** É aberto somente leitura, copiado, fechado, e todas as ferramentas rodam sobre a cópia.
3. **Nenhum executor recebe o caminho do original.** Imposto por tipo: `OriginalPath` e `WorkingPath` são tipos distintos e a assinatura de todo executor aceita apenas `WorkingPath`.
4. **Nada é persistido.** Não há histórico, banco, cache de análise ou lista de recentes. Após a emissão do relatório, tudo é purgado — memória e disco.
5. **Regras nunca falam com ferramentas.** O único insumo do motor de regras é o Modelo Normalizado do Documento (MND).
6. **Dado ausente nunca vira aprovação.** Regra sem o dado de que depende retorna `NAO_AVALIADA` e reduz a cobertura — nunca `NAO_DISPARADA`.
7. **Logs nunca contêm conteúdo de documento.** Só códigos, hashes, offsets, contagens e durações.
8. **Nenhum texto gerado automaticamente usa** "falso", "verdadeiro", "fraudulento", "autêntico" ou "adulterado". A conclusão sobre o documento é do analista humano.
9. **A aplicação não valida assinaturas digitais.** Verifica apenas a integridade do arquivo assinado. Nenhuma chamada a truststore, cadeia de certificação, CRL ou OCSP pode existir no código.

## Stack aprovado

| Camada | Escolha |
|---|---|
| Linguagem | Python 3.12 |
| UI | PySide6 6.8+ (LGPL v3) |
| Empacotamento | PyInstaller 6.21+, modo `--onedir` (obrigatório — nunca `--onefile`) |
| Relatório PDF | ReportLab 4.x |
| Testes | pytest + pytest-qt |
| Qualidade | ruff (regras padrão + `I` isort + `B` bugbear), mypy (`--strict` na camada de domínio) |

Nenhuma dependência nova sem consultar o responsável pelo projeto.

## Regra de dependência entre camadas

```
apresentação → aplicação → domínio → infraestrutura
```

Cada camada conhece **apenas** a camada imediatamente abaixo dela. Em particular:

- `domain/` não importa nada de `infra/` nem de Qt/PySide6 — é 100% testável sem I/O.
- `app/` (orquestrador, config, reporting) conhece `domain/` e `infra/`, nunca `ui/`.
- `ui/` (telas, widgets, viewmodels) fala com `app/` exclusivamente por sinais Qt emitidos de worker thread; nenhuma operação de I/O roda na thread de interface.
- `infra/` (intake, executors, parsers, normalizer, toolchain, rendering, diagnostics) não conhece `domain/rules` nem `domain/scoring` — produz o MND e para.

`mypy --strict` é obrigatório em `src/metaforense/domain/`; modo normal nas demais camadas.

## Paleta BASA e tipografia (spec §4.11)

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

Severidade (escala própria, independente da marca):

| Severidade | Cor | Fundo de etiqueta |
|---|---|---|
| Crítica / Alta | `#A3261C` | `#F8E3E0` |
| Média | `#B26A00` (texto `#8A5200`) | `#FBEFD9` |
| Baixa / Informativa / OK | `#1F6B4A` | `#E6F1EA` |

Tipografia: `'Segoe UI', system-ui, sans-serif`. Cor nunca é o único canal de informação (rótulo textual e/ou forma sempre acompanham). Contraste mínimo 4.5:1 para texto corrido, 3:1 acima de 24px. Alvos de clique com no mínimo 38px de altura. Zero animação decorativa. Conformidade com tema claro/escuro do Windows.

## Método de trabalho

- Uma etapa do roadmap por vez (MVP 0 → MVP 8, spec §21). Não avançar sem autorização expressa do responsável.
- Código e testes escritos juntos, nunca testes depois.
- `ruff check`, `mypy` e `pytest` passam antes de qualquer entrega — nunca reportar etapa com teste vermelho.
- Commits pequenos e descritivos, um por unidade lógica de trabalho.
- Divergências de especificação: parar, descrever, propor 2–3 saídas com trade-off, esperar decisão. Registrar em `DECISOES.md` (data, decisão, motivo).

## Comandos frequentes

> **Atenção:** todos os comandos abaixo precisam do Python do `.venv`. Rodar
> `python -m metaforense` com o Python do sistema resulta em
> `No module named metaforense`, porque o pacote está instalado em modo
> editável apenas dentro do ambiente virtual.
>
> - PowerShell: `.\.venv\Scripts\Activate.ps1`
> - cmd.exe: `.venv\Scripts\activate.bat`
> - Sem ativar: chame `.venv\Scripts\python.exe` diretamente.
>
> Atalhos prontos na raiz: `MetaForense.bat` (abre a aplicação) e
> `health_check.bat` (verifica as ferramentas).

```powershell
# Abrir a aplicação
python -m metaforense

# Health check das ferramentas (também disponível como flag da aplicação)
python -m metaforense --health-check
python scripts/health_check.py

# Testes (a suíte de UI precisa da plataforma offscreen em ambiente sem display)
pytest
$env:QT_QPA_PLATFORM="offscreen"; pytest

# Testes com cobertura da camada de domínio
pytest --cov=src/metaforense/domain --cov-report=term-missing

# Lint e type check
ruff check .
mypy --strict src/metaforense/domain
mypy src/metaforense scripts

# Analisar um documento pelo console, sem abrir a interface (homologação)
python scripts/analisar.py "corpus_local/documento.pdf" --tipo fatura_consumo
python scripts/analisar.py doc.pdf --pdf relatorio.pdf --json relatorio.json

# Corpus sintético de calibração (gera em corpus/, fora do versionamento)
python scripts/gerar_corpus.py --limpar
python scripts/harvest_corpus.py --limpar

# Build do executável Windows (gera dist/MetaForense/ e o ZIP de distribuição)
python scripts/build_windows.py
python scripts/build_windows.py --sem-zip

# Artefatos de build regerados quando necessário
python scripts/gerar_icone.py      # assets/metaforense.ico (versionado)
python scripts/gerar_licencas.py   # THIRD_PARTY_LICENSES.txt (não versionado)
```

## Estado atual da implementação

| Camada | Estado |
|---|---|
| `domain/` | Completa: MND, **75 regras**, motor de score em **três eixos**. `mypy --strict` limpo |
| `infra/` | Completa: intake/purga, executores (ExifTool, qpdf, Poppler), extrator interno de revisões, normalizador, assinaturas via pyHanko, renderização via pypdfium2 |
| `app/` | Orquestrador com sinais Qt e worker thread, config, relatórios PDF e JSON |
| `ui/` | T1, T2, T3 e T7 funcionais. T4 é um diálogo simplificado; T5 (linha do tempo) e T6 (detalhes técnicos) ainda não existem como telas |
| Calibração | Pendente — pesos e limiares são os da spec, sem ajuste contra corpus real (spec 20.3.3) |
| Corpus | **Fora do repositório** (DEC-12). Fixtures geradas em diretório temporário; documentos reais em `corpus_local/`, ignorada pelo git |
| Empacotamento | **Completo** — `scripts/build_windows.py` (PyInstaller `--onedir`), teste de fumaça sobre o binário e ZIP de distribuição |

## Metodologia de análise — três eixos (DEC-10)

A análise responde a **três perguntas independentes**, e a classificação
final é a do **pior eixo avaliado** — nunca uma média, nunca um número só.

| Eixo | Pergunta | Categorias de regra |
|---|---|---|
| Integridade estrutural | Foi alterado após a criação? | `metadata`, `structure`, `fonts`, `images`, `signatures`, `processing`, `tipografia`, `geometria` |
| Procedência | A origem é compatível com o que o documento afirma ser? | `producao` |
| Coerência interna | Os fatos do documento concordam entre si? | `conteudo` |

Motivo: o modelo de eixo único deixou passar uma fatura forjada no Canva com
"Integridade elevada", porque ela **não foi adulterada — foi fabricada do
zero**, e o eixo de integridade estava certo ao dizer que não houve alteração
posterior. Ver DEC-10.

**Regras de honestidade do eixo** (aplicação da invariante 6 nesse nível):

- Eixo sem nenhuma regra avaliável → `NAO_AVALIADO`, nunca 100.
- Eixo com *parte* das regras em silêncio → marcado `parcial` e **limitado a
  "com observações"**; jamais exibe a faixa mais alta.
- Regra que depende do tipo declarado (`requer_tipo_declarado`) sai como
  `NAO_AVALIADA` quando o analista não informou o tipo.
- Regra cujo sinal a infraestrutura ainda não mede de forma confiável
  (`requer_capacidade`) também sai `NAO_AVALIADA` — o indicador é reconhecido
  sem que se afirme sua ausência. É o caso de GEO-002 hoje.

## Build e distribuição

`python scripts/build_windows.py` executa os 7 passos da spec §19.1 e, ao
final, compacta `dist/MetaForense/` (spec §19.4). `--onedir` é obrigatório e
não há opção para mudar — é o que mantém os DLLs do Qt substituíveis (LGPL v3)
e permite que as ferramentas de `tools/` sejam executadas a partir do disco.

Dois pontos que já quebraram o build e estão travados por verificação:

- **Metadados de pacote.** O health check lê a versão de `pikepdf`, `pyHanko`
  e `pypdfium2` por `importlib.metadata`. O PyInstaller não copia `.dist-info`
  por conta própria; sem `--copy-metadata`, as três aparecem como "não
  instalada" no executável. Está em `METADADOS_NECESSARIOS`.
- **Bibliotecas sem seus arquivos de dado.** Ler a versão declarada não prova
  que a biblioteca funciona empacotada. `infra/diagnostics/selftest.py`
  executa os quatro motores in-process de ponta a ponta (pikepdf, ReportLab,
  pypdfium2, pyHanko) sobre um PDF mínimo criado em memória, e `--health-check`
  só retorna 0 se todos passarem. É o que faz o teste de fumaça do passo 7
  significar alguma coisa.

Sem certificado de assinatura (`METAFORENSE_SIGN_CERT`), o passo 6 é pulado e
o SmartScreen avisa na primeira execução — orientar: botão direito no ZIP →
Propriedades → Desbloquear, **antes** de extrair.

## Particularidades do ambiente

- Windows 10/11, 64 bits. Caminhos com espaços, acentos e caminhos longos precisam funcionar.
- Ferramentas forenses ficam em `tools/` dentro do projeto; ordem de resolução em spec §11.6 (`tools/<ferramenta>/` → `config/tools.json` → `PATH`).
- O ExifTool para Windows vem como `exiftool(-k).exe` e precisa ser renomeado para `exiftool.exe`, senão abre janela interativa e trava a automação.
- Subprocessos no Windows devem usar `creationflags=CREATE_NO_WINDOW`.
- Toda execução pesada ocorre em worker thread; a thread de interface nunca faz I/O.
