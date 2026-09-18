# SETUP_GUIDE.md

**MetaForense — Guia do responsável pelo projeto**

Este guia pressupõe conhecimento intermediário de tecnologia, mas nenhuma experiência prévia com desenvolvimento Windows. Todos os comandos estão prontos para copiar e colar no **PowerShell**.

**Como abrir o PowerShell:** tecla Windows → digite `powershell` → Enter. O prompt mostra `PS C:\Users\SeuNome>`. Se não mostrar o `PS` no começo, você está no CMD, e alguns comandos deste guia não vão funcionar.

---

## SUMÁRIO

- Parte 1 — Preparar o computador
- Parte 2 — Criar o projeto
- Parte 3 — Baixar as ferramentas forenses
- Parte 4 — Ambiente Python e dependências
- Parte 5 — Testar cada ferramenta isoladamente
- Parte 6 — Iniciar o desenvolvimento com o Claude Code
- Parte 7 — Produzir o corpus de calibração
- Parte 8 — Executar a aplicação
- Parte 9 — Gerar o executável
- Parte 10 — Testar em outro computador
- Parte 11 — Atualizar versões das ferramentas
- Parte 12 — Diagnóstico de erros comuns

---

# PARTE 1 — PREPARAR O COMPUTADOR

## 1.1 Instalar o Python 3.12

1. Acesse `https://www.python.org/downloads/windows/`
2. Localize a seção **Python 3.12.x** e baixe o **Windows installer (64-bit)**
3. Execute o instalador
4. **Marque a caixa "Add python.exe to PATH"** na primeira tela — esquecer isso é o erro mais comum e causa problemas em todas as etapas seguintes
5. Clique em "Install Now"
6. Feche e reabra o PowerShell

Validar:

```powershell
python --version
pip --version
```

Esperado: `Python 3.12.x` e `pip 24.x` ou superior.

> Não use Python 3.13 — algumas bibliotecas ainda não têm pacotes prontos para ele e a instalação tentará compilar do zero.

## 1.2 Instalar o Git para Windows

Necessário para o Claude Code executar comandos de shell e para versionar o projeto.

1. Acesse `https://git-scm.com/downloads/win`
2. Baixe o instalador 64-bit
3. Execute e aceite as opções padrão em todas as telas

Validar:

```powershell
git --version
```

Esperado: `git version 2.x`.

## 1.3 Instalar o Claude Code

No PowerShell:

```powershell
irm https://claude.ai/install.ps1 | iex
```

Feche e reabra o PowerShell. Validar:

```powershell
claude --version
claude doctor
```

`claude --version` deve imprimir um número de versão. `claude doctor` mostra um diagnóstico da instalação e das configurações.

**Observações:**
- Não é necessário executar como Administrador
- A instalação nativa se atualiza sozinha em segundo plano
- É preciso conta Pro, Max, Team, Enterprise ou Console — o plano gratuito do claude.ai não dá acesso ao Claude Code
- O login acontece na primeira execução de `claude`, pelo navegador

> Se `claude` não for reconhecido depois de reabrir o terminal, veja a Parte 12.1.

## 1.4 Configurar a política de execução do PowerShell

Necessária uma única vez, para ativar ambientes virtuais Python:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

Responda `S` (ou `Y`) quando perguntar.

---

# PARTE 2 — CRIAR O PROJETO

```powershell
mkdir C:\metaforense
cd C:\metaforense
mkdir tools, tools\exiftool, tools\qpdf, tools\poppler
mkdir corpus, corpus\limpos, corpus\alterados, corpus\gabaritos
mkdir config, scripts
git init
```

Copie para `C:\metaforense\` os dois arquivos que você já tem:

- `DOCUMENT_FORENSICS_SPEC.md`
- `DEVELOPMENT_PROMPT.md`

Confirme:

```powershell
dir C:\metaforense
```

Os dois `.md` devem aparecer na listagem.

---

# PARTE 3 — BAIXAR AS FERRAMENTAS FORENSES

## 3.1 ExifTool

1. Acesse `https://exiftool.org/`
2. Na seção de download, localize **Windows Executable** — arquivo `exiftool-13.xx_64.zip`
3. Baixe e extraia para `C:\metaforense\tools\exiftool\`
4. Dentro da pasta extraída há um arquivo chamado **`exiftool(-k).exe`**
5. **Renomeie para `exiftool.exe`**

> Essa renomeação é obrigatória. Sem ela o programa abre uma janela interativa que aguarda uma tecla e trava a automação.

6. Confirme que a pasta `exiftool_files\` está ao lado do executável — ela contém a árvore Perl e não pode ser separada

A estrutura final deve ser:

```
C:\metaforense\tools\exiftool\
├── exiftool.exe
└── exiftool_files\
```

## 3.2 qpdf

1. Acesse `https://github.com/qpdf/qpdf/releases/latest`
2. Baixe o arquivo `qpdf-<versão>-msvc64.zip`
3. Extraia para `C:\metaforense\tools\qpdf\`

Os executáveis ficam em `C:\metaforense\tools\qpdf\qpdf-12.4.0\bin\`.

## 3.3 Poppler

1. Acesse `https://github.com/oschwartz10612/poppler-windows/releases/latest`
2. Baixe o arquivo `Release-<versão>.zip`
3. Extraia para `C:\metaforense\tools\poppler\`

Os executáveis ficam em `C:\metaforense\tools\poppler\poppler-26.07.0\Library\bin\`.

> Se der erro de DLL ao testar, a extração ficou incompleta. Extraia de novo preservando toda a árvore de pastas.

## 3.4 Não há quarta ferramenta

Uma versão anterior deste guia pedia o download de três scripts de PDF forense (`pdfid.py`, `pdf-parser.py` e `pdftool.py`). **Eles foram removidos do projeto.**

O download costuma ser bloqueado por proxy corporativo e por navegador, porque são arquivos ZIP contendo scripts executáveis — exatamente o padrão que as políticas de segurança barram. Não há o que contornar: essas capacidades passaram a ser internas à aplicação, sobre a biblioteca pikepdf, que você instala na Parte 4.

O que cada um fazia, e o que faz agora:

| Script removido | O que fazia | O que faz agora |
|---|---|---|
| `pdftool.py` | Extrair revisões anteriores | Módulo interno `infra/revisions/` |
| `pdfid.py` | Detectar JavaScript e ações automáticas | pikepdf lendo o catálogo do PDF |
| `pdf-parser.py` | Acessar objetos e object streams | pikepdf, nativamente |

Detalhe técnico na seção 11.7 do `DOCUMENT_FORENSICS_SPEC.md`. Você não precisa fazer nada aqui — siga para a Parte 4.

---

# PARTE 4 — AMBIENTE PYTHON E DEPENDÊNCIAS

```powershell
cd C:\metaforense
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

O prompt passa a mostrar `(.venv)` no começo. **Sempre que abrir um terminal novo para trabalhar no projeto, execute a linha de ativação de novo.**

```powershell
python -m pip install --upgrade pip
pip install PySide6 pikepdf "pyHanko[image-support,opentype]" pypdfium2 pdfplumber Pillow reportlab
pip install pytest pytest-qt ruff mypy pyinstaller
```

Validar:

```powershell
python -c "import PySide6, pikepdf, pyhanko, pypdfium2, pdfplumber, PIL, reportlab; print('OK')"
```

Esperado: `OK`.

---

# PARTE 5 — TESTAR CADA FERRAMENTA ISOLADAMENTE

Faça este teste antes de iniciar o desenvolvimento. Ferramenta que não responde aqui vai gerar erro confuso depois.

```powershell
# ExifTool
C:\metaforense\tools\exiftool\exiftool.exe -ver

# qpdf
C:\metaforense\tools\qpdf\qpdf-12.4.0\bin\qpdf.exe --version

# Poppler — quatro executáveis
$P = "C:\metaforense\tools\poppler\poppler-26.07.0\Library\bin"
& "$P\pdfinfo.exe" -v
& "$P\pdffonts.exe" -v
& "$P\pdfimages.exe" -v
& "$P\pdftoppm.exe" -v

# pikepdf — substitui os scripts de PDF forense (ver Parte 3.4)
# Execute com o ambiente virtual ativo, depois da Parte 4
python -c "import pikepdf; print('pikepdf', pikepdf.__version__)"
```

**Resultado esperado:** cada comando imprime um número de versão. Nenhum abre janela. Nenhum fica esperando tecla.

Ajuste os caminhos se o número da versão baixada for diferente do exemplo.

---

# PARTE 6 — INICIAR O DESENVOLVIMENTO COM O CLAUDE CODE

```powershell
cd C:\metaforense
claude
```

Na primeira execução, o navegador abre para você fazer login.

Com a sessão aberta:

1. Abra o `DEVELOPMENT_PROMPT.md`
2. Copie **todo o bloco entre as linhas duplas**, da seção PROMPT
3. Cole como primeira mensagem e envie

**O que deve acontecer:** a IA lê a especificação e devolve, em até 15 linhas, o que entendeu e quais pontos considera ambíguos ou arriscados. **Ela deve parar aí e esperar você.**

Leia esse resumo com atenção. É a sua primeira chance de perceber se algo foi entendido errado. Corrija agora — depois sai caro.

Confirmado o entendimento, autorize e ela cria o `CLAUDE.md` e a estrutura do projeto, seguindo para o MVP 0.

## 6.1 Ritmo de trabalho

- Uma etapa por vez. A IA não avança sem sua autorização
- Ao fim de cada etapa você recebe um relatório padronizado, com uma seção "O que eu preciso fazer"
- Use a tabela de gates do `DEVELOPMENT_PROMPT.md` para conferir cada etapa antes de autorizar a seguinte
- Sessões seguintes não precisam do prompt inteiro: basta `claude` e "continue do MVP N"

## 6.2 Comandos úteis dentro do Claude Code

| Comando | O que faz |
|---|---|
| `/clear` | Limpa o contexto da conversa, mantendo o projeto |
| `/compact` | Resume a conversa quando ela fica longa |
| `/cost` | Mostra o consumo da sessão |
| `Esc` | Interrompe o que a IA está fazendo |
| `Esc` duas vezes | Volta a uma mensagem anterior |

---

# PARTE 7 — PRODUZIR O CORPUS DE CALIBRAÇÃO

Esta é a sua tarefa manual mais importante. Sem ela, os pesos do score são arbitrários.

## 7.1 O que a IA gera sozinha

No MVP 0 ela cria `scripts/gerar_corpus.py`, que produz cerca de 25 documentos manipulados a partir de arquivos inventados, cada um com gabarito declarando a manipulação. **Nenhum documento real, nenhum dado de cliente.** Custo de tempo seu: zero.

```powershell
python scripts\gerar_corpus.py
```

## 7.2 O que só você pode produzir — 30 a 45 minutos

Escolha **um único documento sem qualquer informação sensível**: uma norma pública, um texto que você mesmo digite, um comunicado já divulgado.

A partir dele, produza estas versões e salve todas em `C:\metaforense\corpus\limpos\`:

| # | Como produzir | Nome sugerido | Tempo |
|---|---|---|---|
| 1 | Word → Salvar como PDF | `01_word_salvar.pdf` | 1 min |
| 2 | Word → Imprimir → Microsoft Print to PDF | `02_print_to_pdf.pdf` | 1 min |
| 3 | Imprimir em papel → digitalizar na multifuncional a 300 dpi | `03_scan_300.pdf` | 5 min |
| 4 | Mesma digitalização, com OCR ativado | `04_scan_ocr.pdf` | 3 min |
| 5 | Navegador → imprimir página web em PDF | `05_navegador.pdf` | 1 min |
| 6 | Excel → exportar PDF | `06_excel.pdf` | 2 min |
| 7 | Assinar o item 1 com seu certificado ICP-Brasil | `07_assinado_icp.pdf` | 3 min |
| 8 | Assinar o item 1 pelo Gov.br | `08_assinado_govbr.pdf` | 5 min |
| 9 | PDF gerado por sistema interno do banco, **sem dados de cliente** (relatório em branco, formulário vazio) | `09_sistema_interno.pdf` | 5 min |
| 10 | Boleto ou extrato de conta pessoal sua — opcional | `10_extrato.pdf` | 2 min |

**Por que isso é necessário:** o gerador não reproduz fielmente scanner real, Print to PDF, assinatura Gov.br nem camada de OCR. São justamente esses documentos que definem a linha de base do que é normal — ou seja, o que evita falso positivo.

## 7.3 Cadastrar os produtores institucionais

Depois de analisar o item 9, veja qual `Producer` ele declara e cadastre em:

```
C:\metaforense\config\produtores_institucionais.txt
```

Um por linha. Quando um documento vem de um produtor dessa lista, a regra PROC-003 cai de Média para Informativa. É o único ponto onde a ferramenta se calibra ao ambiente do banco sem recompilar nada — e provavelmente o que mais vai reduzir falso positivo na prática.

---

# PARTE 8 — EXECUTAR A APLICAÇÃO

A partir do MVP 7:

```powershell
cd C:\metaforense
.\.venv\Scripts\Activate.ps1
python -m metaforense
```

Verificações que só você pode fazer:

```powershell
# Testes
pytest

# Qualidade de código
ruff check src tests
mypy src\metaforense\domain

# Diagnóstico das ferramentas
python scripts\health_check.py
```

---

# PARTE 9 — GERAR O EXECUTÁVEL

A partir do MVP 8:

```powershell
cd C:\metaforense
.\.venv\Scripts\Activate.ps1
python scripts\build_windows.py
```

O resultado fica em `C:\metaforense\dist\MetaForense\`.

**Confira antes de distribuir:**

- [ ] `MetaForense.exe` existe e abre
- [ ] A pasta `tools\` foi copiada junto
- [ ] `THIRD_PARTY_LICENSES.txt` está presente
- [ ] Os DLLs do Qt estão soltos na pasta, não empacotados num arquivo único

> O modo `--onedir` é obrigatório. Além de iniciar mais rápido, ele mantém os DLLs do Qt como arquivos separados, o que atende à obrigação da licença LGPL de permitir que o usuário substitua a biblioteca.

## 9.1 Assinatura de código

Com certificado disponível:

```powershell
signtool sign /fd SHA256 /a /tr http://timestamp.digicert.com /td SHA256 dist\MetaForense\MetaForense.exe
```

Sem certificado, o Windows SmartScreen exibe aviso em cada máquina. Oriente os usuários: botão direito no ZIP → Propriedades → **Desbloquear** → OK, antes de extrair.

---

# PARTE 10 — TESTAR EM OUTRO COMPUTADOR

Teste obrigatório antes de distribuir. Use uma máquina **sem Python e sem as ferramentas instaladas**.

1. Compacte `dist\MetaForense\` em ZIP
2. Copie para a outra máquina
3. Botão direito no ZIP → Propriedades → Desbloquear → OK
4. Extraia
5. Execute `MetaForense.exe`
6. Analise um PDF do corpus
7. Gere o relatório
8. Confirme que o relatório abre corretamente no Acrobat e no Edge

**Confira também:**

- [ ] O rodapé da tela inicial mostra todas as ferramentas disponíveis
- [ ] Depois de gerar o relatório, `%LOCALAPPDATA%\MetaForense\tmp\` está vazio
- [ ] O arquivo PDF original não teve data de modificação alterada

---

# PARTE 11 — ATUALIZAR VERSÕES DAS FERRAMENTAS

Faça a cada seis meses, ou quando sair correção de segurança.

Para cada ferramenta:

1. Baixe a versão nova do site oficial (Parte 3)
2. Substitua a pasta correspondente em `tools\`
3. Rode `python scripts\health_check.py` e confirme a versão nova
4. Rode `pytest` — a suíte de regressão detecta mudança de comportamento
5. Se algum teste falhar, a saída da ferramenta mudou: peça à IA para ajustar o parser correspondente

> **Nunca ajuste uma regra para acomodar mudança de ferramenta.** O ajuste é sempre no parser ou no normalizador. As regras só conhecem o MND.

Para o ExifTool, lembre de renomear `exiftool(-k).exe` de novo a cada atualização.

---

# PARTE 12 — DIAGNÓSTICO DE ERROS COMUNS

## 12.1 `claude` não é reconhecido

Feche e reabra o PowerShell. Se persistir:

```powershell
$env:PATH -split ';' | Select-String "\.local"
```

Se não aparecer `%USERPROFILE%\.local\bin`, adicione ao PATH do usuário pelas Variáveis de Ambiente do Windows, ou reinstale com `irm https://claude.ai/install.ps1 | iex`.

## 12.2 `python` não é reconhecido

O instalador do Python foi executado sem marcar "Add python.exe to PATH". Reinstale marcando a caixa.

## 12.3 `Activate.ps1 não pode ser carregado`

Política de execução bloqueada:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

## 12.4 O ExifTool abre uma janela e trava

O executável não foi renomeado. Renomeie `exiftool(-k).exe` para `exiftool.exe`.

## 12.5 `Erro ao abrir arquivo` com caminho longo

Exija ExifTool 13.07 ou superior — essa versão ativa o tratamento de caminhos longos do Windows por padrão.

## 12.6 Poppler dá erro de DLL

Extração incompleta. Apague a pasta e extraia o ZIP de novo, preservando toda a árvore.

## 12.7 `pip install` falha ao compilar

Normalmente é Python 3.13. Confirme com `python --version`. Se for 3.13, instale o 3.12 e recrie o ambiente virtual:

```powershell
Remove-Item -Recurse -Force .venv
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

## 12.8 A aplicação congela durante a análise

Falha de arquitetura: alguma operação de I/O está rodando na thread de interface. Relate à IA citando a invariante da seção 9 do `DEVELOPMENT_PROMPT.md`.

## 12.9 Sobram arquivos em `%LOCALAPPDATA%\MetaForense\tmp\`

Falha da purga. É violação da invariante 4 e deve ser corrigida antes de qualquer outra coisa.

## 12.10 O SmartScreen bloqueia o executável

Sem certificado de assinatura de código, é esperado. Botão direito → Propriedades → Desbloquear. Para resolver de vez, obtenha certificado (Parte 9.1).

---

# ONDE ESTÁ CADA COISA

| Preciso de… | Vá para |
|---|---|
| O que a aplicação faz e por quê | `DOCUMENT_FORENSICS_SPEC.md`, seções 1 a 5 |
| Como a aplicação é construída por dentro | `DOCUMENT_FORENSICS_SPEC.md`, seções 6 a 10 |
| Detalhe de uma regra específica | `DOCUMENT_FORENSICS_SPEC.md`, seção 9 |
| Por que uma ferramenta foi escolhida | `DOCUMENT_FORENSICS_SPEC.md`, seção 11 |
| O prompt para o Claude Code | `DEVELOPMENT_PROMPT.md`, seção PROMPT |
| O que conferir ao fim de cada etapa | `DEVELOPMENT_PROMPT.md`, Gates de aprovação |
| Como instalar e operar | este arquivo |
