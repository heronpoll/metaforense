"""Por que cada achado é um achado.

`message_user` diz *o que* foi encontrado e `false_positives` diz *quando
isso é normal*. Faltava a ponte: por que aquilo merece a atenção do analista.
O relatório informava o achado e, na linha seguinte, explicava por que ele
podia ser ignorado -- de modo que ler a lista inteira não dizia nada sobre o
documento.

Os textos ficam reunidos aqui, e não espalhados pelas definições das regras,
porque são o que o analista efetivamente lê: revisar a linguagem do relatório
significa ler este arquivo de uma ponta à outra.

Regras de escrita, todas dentro da invariante 8:

- descreve o que o indício **levanta**, nunca conclui sobre o documento;
- nenhuma ocorrência de "falso", "verdadeiro", "fraudulento", "autêntico" ou
  "adulterado" -- a conclusão é do analista humano;
- escrito para quem não conhece a estrutura interna de um PDF;
- uma a três frases, no presente, sem jargão que o próprio texto não explique.
"""

from __future__ import annotations

POR_QUE_IMPORTA: dict[str, str] = {
    # -- METADADOS ---------------------------------------------------------
    "META-001": (
        "Registra que o arquivo não está no estado em que foi criado: houve pelo menos "
        "um salvamento posterior. Isoladamente diz pouco, mas define a janela de tempo "
        "em que qualquer edição teria acontecido."
    ),
    "META-002": (
        "Nenhum programa salva um arquivo antes de criá-lo. Datas nessa ordem indicam que "
        "pelo menos uma delas foi escrita por outro meio que não o fluxo normal de gravação "
        "— por edição direta do metadado ou por relógio ajustado."
    ),
    "META-003": (
        "Um PDF guarda a data de modificação em dois lugares independentes, e os programas "
        "que geram o arquivo escrevem os dois de uma vez. Discordarem indica que um foi "
        "atualizado sem o outro, o que é o resultado típico de alterar o metadado por fora "
        "do programa que produziu o documento."
    ),
    "META-004": (
        "Vale o mesmo raciocínio da data de modificação, agora sobre a data de criação — "
        "que é a que sustenta a alegação de quando o documento passou a existir."
    ),
    "META-005": (
        "O par registra a cadeia de produção: quem escreveu o conteúdo e quem gerou o PDF. "
        "Um editor de PDF no lugar de quem deveria ter apenas exportado indica que o arquivo "
        "foi aberto e regravado depois de pronto."
    ),
    "META-006": (
        "Editores de PDF servem para modificar um arquivo já existente, não para produzi-lo. "
        "A presença de um deles na cadeia mostra que houve uma etapa de edição sobre o "
        "documento já formado."
    ),
    "META-007": (
        "A ausência completa de metadados apaga a trilha de origem: não há como saber que "
        "programa gerou o arquivo nem quando. Não é um defeito em si, mas remove as "
        "verificações que dependeriam desses dados."
    ),
    "META-008": (
        "Programas que geram PDF escrevem ou os dois blocos de metadados ou nenhum. Um "
        "presente e o outro vazio é o padrão deixado por ferramentas de remoção de "
        "metadados, que costumam limpar só um dos blocos."
    ),
    "META-009": (
        "O histórico interno é escrito pelo próprio programa a cada salvamento. Duas ou mais "
        "entradas mostram que o documento foi reaberto e regravado depois de criado, e "
        "indicam quantas vezes."
    ),
    "META-010": (
        "O identificador de instância muda a cada gravação; o de documento acompanha o "
        "arquivo desde a origem. Serem diferentes num arquivo que guarda uma única versão "
        "indica que ele foi gravado mais vezes do que sua estrutura admite."
    ),
    "META-011": (
        "As datas de um documento gerado de uma vez carregam o mesmo fuso. Fusos diferentes "
        "entre si indicam que as datas não foram escritas na mesma máquina nem no mesmo "
        "momento."
    ),
    "META-012": (
        "Um arquivo não pode ter sido criado depois do instante em que está sendo analisado. "
        "A data foi escrita à mão ou gerada com o relógio do sistema alterado, e por isso "
        "não sustenta nenhuma alegação sobre quando o documento surgiu."
    ),
    "META-013": (
        "O par de identificadores do arquivo tem as duas metades iguais quando ele é gravado "
        "pela primeira vez, e a segunda muda a cada nova gravação. Divergirem confirma que "
        "houve gravação posterior à original."
    ),
    # -- ESTRUTURA ---------------------------------------------------------
    "STRU-001": (
        "PDF permite salvar alterações acrescentando-as ao fim do arquivo, sem reescrevê-lo. "
        "Quando isso acontece, o estado anterior continua ali dentro — e é justamente o que "
        "permite comparar o documento com o que ele era antes."
    ),
    "STRU-002": (
        "A versão anterior da página foi recuperada de dentro do próprio arquivo e o conteúdo "
        "não é o mesmo. Este é o achado mais direto que a análise produz: mostra o que a "
        "página dizia antes e o que passou a dizer."
    ),
    "STRU-003": (
        "O índice interno que localiza cada elemento do arquivo estava quebrado e teve de ser "
        "remontado. Isso acontece por corrupção de transmissão, mas também é o resultado "
        "típico de edição feita fora de um programa de PDF, que deixa o índice fora de sincronia."
    ),
    "STRU-004": (
        "São elementos que continuam no arquivo sem que nenhuma página os use. Costumam ser "
        "restos de conteúdo removido — o que foi apagado da vista segue gravado e pode ser "
        "examinado."
    ),
    "STRU-005": (
        "Um elemento interno foi substituído por outro numa gravação posterior, e o original "
        "continua no arquivo. É a assinatura estrutural de uma troca pontual de conteúdo, não "
        "de um documento gerado de uma vez."
    ),
    "STRU-006": (
        "O arquivo declara quantos elementos contém, e a contagem real não bate. A divergência "
        "aparece quando elementos são acrescentados ou removidos sem que o cabeçalho seja "
        "corrigido — o que um programa de PDF sempre faz, e uma edição manual não."
    ),
    "STRU-007": (
        "A versão do formato é declarada em dois pontos do arquivo, e programas de PDF mantêm "
        "os dois iguais. Divergirem indica que o arquivo foi produzido ou reprocessado por um "
        "caminho diferente do salvamento normal."
    ),
    "STRU-008": (
        "O arquivo se declara otimizado para leitura por partes, mas a organização interna não "
        "corresponde a essa declaração. É o que sobra quando um arquivo otimizado é editado "
        "depois, sem ser reotimizado."
    ),
    "STRU-009": (
        "Há conteúdo que executa automaticamente ao abrir o documento. Independentemente de "
        "integridade, isso significa que o arquivo pode se comportar de forma diferente do "
        "que exibe — e merece cautela ao ser aberto fora desta aplicação."
    ),
    "STRU-010": (
        "As codificações usadas para comprimir o conteúdo interno estão fora do conjunto que "
        "os geradores comuns empregam. Indica produção por ferramenta atípica ou montagem "
        "manual do arquivo."
    ),
    "STRU-011": (
        "A verificação estrutural independente apontou erros de formação no arquivo. Documentos "
        "gerados por sistemas passam limpos nessa verificação; erros indicam montagem irregular "
        "ou edição que deixou a estrutura inconsistente."
    ),
    "STRU-012": (
        "Esta página é construída de forma diferente das demais do mesmo documento. Um documento "
        "gerado de uma vez produz páginas uniformes; uma página destoante costuma ter vindo de "
        "outra origem."
    ),
    "STRU-013": (
        "A página não existia na versão original e foi acrescentada depois. Muda a extensão do "
        "documento em relação ao que foi criado inicialmente."
    ),
    "STRU-014": (
        "Uma anotação — comentário, carimbo ou campo preenchível — foi incorporada ao conteúdo "
        "da página, sobre uma área de texto. Depois de incorporada, ela se torna indistinguível "
        "do texto original aos olhos de quem lê, embora não fizesse parte dele."
    ),
    # -- FONTES ------------------------------------------------------------
    "FONT-001": (
        "Uma fonte que aparece em uma única página, num documento onde as demais compartilham "
        "as mesmas fontes, indica que o conteúdo dessa página foi produzido separadamente do "
        "restante."
    ),
    "FONT-002": (
        "Quase todas as fontes do arquivo estão incorporadas, e uma não está. A exceção costuma "
        "marcar texto acrescentado por um programa diferente daquele que gerou o documento."
    ),
    "FONT-003": (
        "A mesma fonte foi incorporada duas vezes, em recortes distintos. Isso ocorre quando "
        "trechos de texto vêm de momentos ou programas diferentes: cada um trouxe o seu próprio "
        "recorte da fonte."
    ),
    "FONT-004": (
        "Um documento gerado de uma vez costuma usar uma ou duas tecnologias de fonte. Três ou "
        "mais indicam que o conteúdo foi reunido a partir de origens diferentes."
    ),
    "FONT-005": (
        "Type3 é um formato em que cada caractere é um desenho, e não um caractere de uma fonte "
        "real. Aparece em conversões atípicas e em texto produzido para imitar a aparência de "
        "outro, e dificulta a extração confiável do que está escrito."
    ),
    "FONT-006": (
        "O nome da fonte não segue a convenção que os programas de PDF aplicam automaticamente. "
        "Indica fonte incorporada por caminho não usual."
    ),
    "FONT-007": (
        "Não há texto no arquivo, apenas imagem. Nada do que está escrito pode ser verificado "
        "diretamente: todas as checagens de conteúdo, valores e identificadores ficam sem dado."
    ),
    # -- IMAGENS -----------------------------------------------------------
    "IMG-001": (
        "Páginas de um mesmo documento digitalizado ou gerado saem com resolução equivalente. "
        "Variação grande indica que as páginas não vieram do mesmo processo."
    ),
    "IMG-002": (
        "Uma imagem com proporções fora do padrão das demais páginas indica inserção posterior, "
        "vinda de um arquivo de origem diferente."
    ),
    "IMG-003": (
        "Perfis de cor distintos no mesmo arquivo indicam imagens de procedências diferentes "
        "reunidas num só documento."
    ),
    "IMG-004": (
        "A imagem carrega marcas de ter sido comprimida, descomprimida e comprimida de novo — o "
        "rastro que uma edição em editor de imagem deixa. Mostra que ela não é o arquivo "
        "original, mas uma versão reprocessada."
    ),
    "IMG-005": (
        "Há uma imagem desenhada por cima de uma área de texto, depois dele. O texto coberto "
        "continua gravado no arquivo e esta análise consegue recuperá-lo — é o padrão clássico "
        "de um trecho substituído visualmente sem que o original fosse removido."
    ),
    "IMG-006": (
        "Uma página com muito mais imagens que as demais concentra elementos gráficos que o "
        "restante do documento não tem, o que aponta para conteúdo montado nessa página."
    ),
    "IMG-007": (
        "O documento é uma digitalização uniforme. Isso limita a análise: não há estrutura "
        "interna de texto para verificar, e a maior parte das checagens de conteúdo fica sem dado."
    ),
    "IMG-008": (
        "A imagem não existia na versão original do arquivo e foi acrescentada numa gravação "
        "posterior. O documento exibe hoje um elemento gráfico que não fazia parte do que foi "
        "criado."
    ),
    # -- ASSINATURAS -------------------------------------------------------
    "SIG-001": (
        "Sem assinatura digital, não há como verificar criptograficamente se o arquivo continua "
        "como estava quando foi emitido. A análise passa a depender só dos indícios estruturais."
    ),
    "SIG-002": (
        "Confirma, por verificação criptográfica, que os bytes do arquivo são exatamente os que "
        "foram assinados. É a garantia mais forte que esta análise consegue oferecer sobre "
        "ausência de alteração posterior — embora não diga nada sobre quem assinou."
    ),
    "SIG-003": (
        "O resumo criptográfico calculado sobre o arquivo não corresponde ao que está gravado "
        "dentro da assinatura. Em termos práticos: os bytes mudaram depois de assinados. Não há "
        "fluxo legítimo que produza esse resultado."
    ),
    "SIG-004": (
        "Existe conteúdo gravado depois do trecho coberto pela assinatura. O documento assinado "
        "e o documento exibido hoje não são o mesmo, e o que foi acrescentado está fora da "
        "garantia da assinatura."
    ),
    "SIG-005": (
        "A assinatura protege apenas parte do arquivo, e o restante pode ter sido alterado sem "
        "que isso a invalide. Uma assinatura assim aparenta garantir o documento inteiro quando "
        "não garante."
    ),
    "SIG-006": (
        "A própria assinatura declarou quais alterações seriam permitidas depois dela, e foi "
        "feita uma que estava fora dessa permissão."
    ),
    # -- PROCESSAMENTO -----------------------------------------------------
    "PROC-001": (
        "O texto foi obtido por reconhecimento óptico sobre uma imagem, e não é o texto original "
        "do documento. Pode conter erros de leitura, e os valores e identificadores extraídos "
        "daqui têm confiabilidade menor."
    ),
    "PROC-002": (
        "O arquivo foi gerado imprimindo outro documento para PDF. Esse caminho descarta a "
        "estrutura interna do original e produz um arquivo novo: qualquer rastro de edição "
        "anterior à impressão não sobrevive."
    ),
    "PROC-003": (
        "O arquivo foi gerado por um programa e depois reaberto em um editor de PDF. A segunda "
        "etapa só existe para modificar o que a primeira produziu."
    ),
    "PROC-004": (
        "O arquivo foi exportado de novo e, nesse processo, o histórico de edições anterior "
        "desapareceu. O que quer que tenha acontecido antes da reexportação deixou de ser "
        "verificável."
    ),
    "PROC-005": (
        "O arquivo veio de outro formato. Registra a origem e explica diferenças estruturais "
        "que, num PDF gerado diretamente, seriam atípicas."
    ),
    "PROC-006": (
        "Campos preenchíveis ou camadas foram incorporados ao conteúdo da página. Depois disso, "
        "o que era preenchimento passa a ser indistinguível do documento original."
    ),
    # -- PROCEDÊNCIA -------------------------------------------------------
    "PROV-001": (
        "Nenhuma operadora, banco ou órgão emite fatura, extrato, contracheque ou nota fiscal "
        "por ferramenta de design gráfico — esses documentos saem de sistemas de faturamento. "
        "A origem declarada é incompatível com o tipo de documento, e essa incompatibilidade "
        "não depende de o arquivo ter sido alterado: ela diz respeito a como ele nasceu."
    ),
    "PROV-002": (
        "A classe de programa que gerou o arquivo não é a que produz esse tipo de documento. "
        "Aponta para um arquivo montado por fora do fluxo que o emitiria."
    ),
    "PROV-003": (
        "O arquivo declara ter sido feito por um programa, mas sua estrutura interna tem as "
        "marcas de outro. Um dos dois está errado, e o que se pode dizer é que a origem "
        "declarada não se sustenta ao exame da construção do arquivo."
    ),
    "PROV-004": (
        "Documentos emitidos por sistema carregam uma estrutura interna de marcação que "
        "descreve o que é título, tabela e parágrafo. Reimprimir o documento para PDF descarta "
        "essa estrutura — e é a forma mais simples de apagar o rastro de uma edição feita antes."
    ),
    "PROV-005": (
        "O arquivo guarda mais de uma versão de si mesmo, mas nenhum registro de quem as gravou "
        "nem quando. Programas que salvam PDF escrevem esse registro; sua ausência junto de "
        "múltiplas gravações indica que ele foi removido ou que as gravações não vieram de um "
        "programa de PDF."
    ),
    "PROV-006": (
        "Documentos emitidos por sistema identificam o programa que os gerou. Não haver essa "
        "identificação remove a principal verificação de origem disponível, justamente no tipo "
        "de documento em que ela é esperada."
    ),
    "PROV-007": (
        "Transparência e modos de mesclagem são recursos de composição gráfica. Sistemas de "
        "faturamento geram páginas simples e não os utilizam; sua presença indica que a página "
        "foi montada em uma ferramenta de design."
    ),
    "PROV-008": (
        "Sistemas emissores geram texto corrido, e o programa decide onde cada palavra cai. "
        "Texto cujas peças foram posicionadas uma a uma em coordenadas fixas é o resultado de "
        "alguém montando visualmente o layout."
    ),
    "PROV-009": (
        "Registra a origem do arquivo, que é legível dos metadados. Ferramentas de design "
        "produzem legitimamente peças gráficas e material de divulgação — mas não documentos "
        "emitidos por sistema. Declarar o tipo do documento permite avaliar se esta origem é "
        "compatível com ele."
    ),
    # -- COERÊNCIA INTERNA -------------------------------------------------
    "CONT-001": (
        "O detalhamento e o total impresso no mesmo documento não fecham. Um documento emitido "
        "por sistema tem os valores calculados pelo próprio sistema e sempre fecha; a "
        "divergência indica que ao menos um dos números foi escrito por fora do cálculo."
    ),
    "CONT-002": (
        "O documento mistura datas de anos diferentes sem que o tipo justifique. É o rastro "
        "típico de um documento reaproveitado como modelo, em que parte das datas foi atualizada "
        "e parte permaneceu."
    ),
    "CONT-003": (
        "CPF e CNPJ têm dígitos finais calculados a partir dos anteriores. Um número que não "
        "fecha nessa conta não é emitido pela Receita Federal — foi digitado ou alterado sem "
        "refazer o cálculo."
    ),
    "CONT-004": (
        "A linha digitável carrega dígitos de conferência calculados sobre o próprio código. "
        "Não fecharem significa que o código não seria aceito para pagamento, e que os números "
        "foram escritos sem refazer o cálculo."
    ),
    "CONT-005": (
        "A linha digitável carrega o valor do pagamento dentro dela. Ele diferir do valor "
        "impresso significa que quem pagasse o documento pagaria uma quantia diferente da que "
        "está exibida."
    ),
    "CONT-006": (
        "Documentos deste tipo são emitidos com linha digitável para pagamento. A ausência dela "
        "indica que o arquivo não é o documento emitido, ou que a parte que a continha foi "
        "removida."
    ),
    # -- GEOMETRIA ---------------------------------------------------------
    "GEO-001": (
        "Há texto escrito exatamente por cima de outro texto, e o de baixo continua gravado no "
        "arquivo. Visualmente só se enxerga o de cima; esta análise recupera o de baixo e mostra "
        "os dois. É a evidência mais direta de substituição visual de um trecho, porque o "
        "conteúdo anterior está ali para ser lido."
    ),
    "GEO-002": (
        "Um elemento opaco cobre um trecho de texto que continua gravado no arquivo. Quem lê o "
        "documento vê o elemento; o texto coberto segue recuperável e revela o que estava "
        "escrito naquele ponto."
    ),
    "GEO-003": (
        "O texto ultrapassa os limites do campo que deveria contê-lo. Sistemas emissores "
        "dimensionam os campos para o conteúdo que geram; texto transbordando indica conteúdo "
        "substituído por outro de tamanho diferente, sem ajuste do layout."
    ),
    "GEO-004": (
        "Linhas desalinhadas em relação ao bloco em que estão indicam que foram inseridas ou "
        "reposicionadas depois, fora da grade que o restante da página segue."
    ),
    # -- TIPOGRAFIA --------------------------------------------------------
    "TIPO-001": (
        "Duas partes do documento declaram a mesma fonte, mas os programas de fonte embutidos "
        "são diferentes. Num documento gerado de uma vez isso não ocorre: a mesma identificação "
        "corresponde ao mesmo recorte. Indica que os dois trechos vieram de arquivos distintos."
    ),
    "TIPO-002": (
        "Sistemas emissores usam um conjunto pequeno e fixo de tamanhos de letra. Muitos corpos "
        "ligeiramente diferentes entre si são o rastro de ajuste manual, em que cada trecho foi "
        "dimensionado a olho para caber no espaço."
    ),
    "TIPO-003": (
        "Parte das fontes foi incorporada com o mapeamento que permite extrair o texto e parte "
        "sem ele. A mistura indica que os trechos foram produzidos por processos diferentes, e "
        "torna parte do texto não extraível de forma confiável."
    ),
}
