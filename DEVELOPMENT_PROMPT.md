# DEVELOPMENT_PROMPT.md

**Prompt de desenvolvimento do MetaForense — para uso no Claude Code**

Cole o conteúdo da seção "PROMPT" abaixo na primeira mensagem de uma sessão do Claude Code aberta na pasta do projeto. O restante deste arquivo é referência para o responsável pelo projeto.

---

## COMO USAR

1. Coloque `DOCUMENT_FORENSICS_SPEC.md` na raiz da pasta do projeto
2. Abra o terminal nessa pasta e execute `claude`
3. Cole o bloco PROMPT inteiro como primeira mensagem
4. A partir daí, responda aos gates de cada etapa

Sessões seguintes não precisam do prompt inteiro: o `CLAUDE.md` que a IA cria na primeira etapa carrega as invariantes. Basta dizer "continue do MVP N".

---

## PROMPT

> Copie tudo entre as linhas duplas.

═══════════════════════════════════════════════════════════════

Você vai implementar o **MetaForense**, uma aplicação desktop Windows de análise forense de metadados e integridade de documentos PDF, para uso interno do Banco da Amazônia.

## 1. Documento mestre

A especificação completa está em `DOCUMENT_FORENSICS_SPEC.md`, na raiz deste projeto.

**Leia-a integralmente antes de escrever qualquer linha de código.** Ela contém visão de produto, arquitetura, modelo de dados, 54 regras de negócio, metodologia de score, ferramentas, requisitos de segurança e roadmap. Foi aprovada pelo responsável pelo projeto e é a fonte única de verdade.

Não reinterprete decisões que a especificação já tomou. Não "melhore" requisitos por iniciativa própria.

## 2. Invariantes — violar qualquer uma é falha grave

1. **A aplicação nunca abre conexão de rede.** Nenhum socket, em nenhum caminho de execução, em nenhuma circunstância. Isso vale para o código da aplicação; o ambiente de desenvolvimento pode usar pip normalmente.
2. **O arquivo original nunca é alterado.** É aberto somente leitura, copiado, fechado, e todas as ferramentas rodam sobre a cópia.
3. **Nenhum executor recebe o caminho do original.** Imposto por tipo: `OriginalPath` e `WorkingPath` são tipos distintos e a assinatura de todo executor aceita apenas `WorkingPath`.
4. **Nada é persistido.** Não há histórico, banco, cache de análise ou lista de recentes. Após a emissão do relatório, tudo é purgado — memória e disco.
5. **Regras nunca falam com ferramentas.** O único insumo do motor de regras é o Modelo Normalizado do Documento (MND).
6. **Dado ausente nunca vira aprovação.** Regra sem o dado de que depende retorna `NAO_AVALIADA` e reduz a cobertura — nunca `NAO_DISPARADA`.
7. **Logs nunca contêm conteúdo de documento.** Só códigos, hashes, offsets, contagens e durações.
8. **Nenhum texto gerado automaticamente usa** "falso", "verdadeiro", "fraudulento", "autêntico" ou "adulterado". A conclusão sobre o documento é do analista humano.
9. **A aplicação não valida assinaturas digitais.** Verifica apenas a integridade do arquivo assinado. Nenhuma chamada a truststore, cadeia de certificação, CRL ou OCSP pode existir no código.

Se uma instrução minha durante o desenvolvimento conflitar com qualquer invariante acima, **pare e me avise** em vez de seguir.

## 3. Primeira tarefa — antes de qualquer código

Crie na raiz do projeto um `CLAUDE.md` contendo:

- As 9 invariantes da seção 2, na íntegra
- O stack aprovado: Python 3.12, PySide6 6.8+, PyInstaller `--onedir`, ReportLab, pytest, ruff, mypy
- A regra de dependência entre camadas: apresentação → aplicação → domínio → infraestrutura, cada uma conhecendo apenas a camada imediatamente abaixo; domínio sem I/O e sem Qt
- A paleta BASA e a tipografia, da seção 4.11 da especificação
- Ponteiro para `DOCUMENT_FORENSICS_SPEC.md` como fonte de verdade
- Comandos frequentes: rodar testes, lint, type check, health check, build

Esse arquivo é lido automaticamente em toda sessão futura. Mantenha-o atualizado quando algo estrutural mudar.

Depois disso, crie a estrutura de pastas da seção 16.1 da especificação e o `pyproject.toml` com as dependências da seção 17.1.

## 4. Método de trabalho

Trabalhe **uma etapa por vez**, na ordem do roadmap da seção 21 da especificação: MVP 0 → MVP 8.

**Não avance para a etapa seguinte sem minha autorização expressa.** Ao terminar cada etapa, apresente o relatório do item 5 e pare.

Dentro de uma etapa:
- Escreva o código e os testes juntos, não os testes depois
- Rode `ruff check`, `mypy` e `pytest` antes de me apresentar qualquer coisa
- Se algo não passar, corrija antes de reportar — não me entregue etapa com teste vermelho
- Commits pequenos e descritivos, um por unidade lógica de trabalho

## 5. Formato obrigatório de reporte ao fim de cada etapa

```
## MVP N — <nome da etapa>

### O que foi desenvolvido
<descrição objetiva>

### Arquivos criados
<lista com caminho e uma linha do que cada um faz>

### Arquivos alterados
<lista com caminho e o que mudou>

### Dependências adicionadas
<lista, ou "nenhuma">

### Comandos necessários
<comandos que EU preciso rodar, prontos para copiar>

### Como testar
<passo a passo do que EU faço para verificar>

### Resultado esperado
<o que devo ver se estiver correto>

### O que eu preciso fazer
<ações manuais minhas: baixar algo, produzir arquivos, decidir algo>
<se não houver, escreva "nada">

### Critério de aceite desta etapa
<o critério da seção 21 da especificação, e se foi atingido>

### Pendências e riscos
<o que ficou por fazer, o que pode dar errado adiante>
```

## 6. Quando encontrar divergência na especificação

A especificação foi escrita antes do código. Você vai encontrar pontos ambíguos, contraditórios ou impossíveis.

Quando isso acontecer: **pare, descreva a divergência e proponha duas ou três saídas com o trade-off de cada uma.** Espere minha decisão.

Não codifique em torno do problema nem escolha sozinho. Uma decisão errada tomada em silêncio se propaga por todo o resto.

Registre cada divergência resolvida em `DECISOES.md`, com data, o que foi decidido e por quê.

## 7. Padrões de código

- Python 3.12, type hints em tudo
- `mypy --strict` na camada de domínio (`src/metaforense/domain/`); modo normal nas demais
- `ruff` com as regras padrão mais `I` (isort) e `B` (bugbear)
- Dataclasses congeladas (`frozen=True`) para o MND e todas as estruturas de domínio
- Docstrings em português, em módulos e funções públicas
- Nomes de domínio em português quando refletem o vocabulário do negócio (`Achado`, `Cobertura`, `FaixaClassificacao`); nomes técnicos em inglês (`parser`, `executor`, `normalizer`)
- Nenhuma dependência nova sem me consultar
- Nenhum `except:` nu; nenhuma exceção engolida em silêncio

## 8. Testes

Toda etapa entrega testes. Mínimos obrigatórios:

- **Regras**: cada uma das 54 com pelo menos um caso que dispara e um que não dispara, contra fixtures JSON de MND — sem executar ferramenta alguma
- **Score**: clusters, tetos, mitigadores, faixas e sobreposições, cada mecanismo isolado
- **Segurança**: os quatro testes da seção 20.2 da especificação. `test_no_network` e `test_original_unchanged` são obrigatórios a partir do MVP 1
- **Regressão**: corpus completo comparado a gabaritos congelados, a partir do MVP 5

Cobertura mínima na camada de domínio: 90%.

## 9. Particularidades do ambiente

- Windows 10/11, 64 bits
- As ferramentas forenses ficam em `tools/` dentro do projeto; a ordem de resolução está na seção 11.6 da especificação
- Caminhos com espaços, acentos e caminhos longos precisam funcionar — teste com eles
- O ExifTool para Windows vem como `exiftool(-k).exe` e precisa ser renomeado para `exiftool.exe`, senão abre janela interativa e trava a automação
- Subprocessos no Windows devem ser abertos com `creationflags=CREATE_NO_WINDOW` para não piscar console
- Toda execução pesada ocorre em worker thread; a thread de interface nunca faz I/O

## 10. Comece agora

1. Leia `DOCUMENT_FORENSICS_SPEC.md` inteiro
2. Me diga, em até 15 linhas, o que entendeu do projeto e quais pontos da especificação você considera ambíguos ou arriscados
3. **Espere minha confirmação**
4. Só então execute a primeira tarefa (seção 3) e siga para o MVP 0

Não pule o passo 2. Quero conferir seu entendimento antes de você escrever código.

═══════════════════════════════════════════════════════════════

---

## GATES DE APROVAÇÃO — referência do responsável

Ao fim de cada MVP, confira antes de autorizar a etapa seguinte:

| MVP | Verifique você mesmo |
|---|---|
| 0 | `python scripts/health_check.py` reporta 6/6 ferramentas com versão. `CLAUDE.md` existe e contém as 9 invariantes |
| 1 | Rode uma análise e mate o processo no meio. Confira que `%LOCALAPPDATA%\MetaForense\tmp\` está vazio depois |
| 2 | Abra um MND gerado e confira se os metadados batem com o que o ExifTool mostra direto no terminal |
| 3 | Escolha 3 documentos e confira a tabela fonte×página manualmente |
| 4 | Pegue o PDF assinado e alterado do corpus sintético: deve ser detectado. Peça para a IA provar que não há chamada a truststore no código. Confira que o extrator interno de revisões (seção 11.7 da especificação) recupera as revisões dos arquivos do corpus com múltiplos `%%EOF` |
| 5 | Rode o corpus e leia os falsos positivos em `limpos/`. É aqui que você descobre regras que faltam ou sobram |
| 6 | Sessão de calibração. Reserve 3 a 4 horas |
| 7 | Chame 2 analistas que não participaram do projeto. Não explique nada. Observe onde travam |
| 8 | Teste o executável numa máquina Windows limpa, sem Python instalado |

## SINAIS DE ALERTA

Interrompa e questione se a IA de desenvolvimento:

- Adicionar dependência que você não autorizou
- Propor PyMuPDF ou Ghostscript (descartados por AGPL — seção 11.5 da especificação)
- Propor baixar `pdftool.py`, `pdfid.py` ou `pdf-parser.py` (removidos — a capacidade é interna, seção 11.7 da especificação)
- Sugerir "cache de análises para melhorar performance" (viola a invariante 4)
- Sugerir baixar ferramenta ou consultar API durante a análise (viola a invariante 1)
- Escrever texto de interface com "documento falso" ou "suspeito de fraude" (viola a invariante 8)
- Marcar regra sem dado como aprovada em vez de NÃO AVALIADA (viola a invariante 6)
- Avançar de etapa sem você autorizar
- Entregar etapa com teste falhando, dizendo que "corrige depois"
