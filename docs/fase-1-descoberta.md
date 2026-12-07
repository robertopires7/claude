# Relatórios de Obra Tavolaro: Fase 1 (descoberta)

Data: 07/12/2026 · Revisão 2 (com os arquivos reais)
Base: comando versão 2 + adendo de histórico por obra.
Status: **parado, aguardando aprovação do Roberto.** Nenhum código de produto foi escrito.

Arquivos analisados:
- `1_CRONOGRAMAS_COMPLETOS_TMT_1_1.xlsx` (planilha do engenheiro)
- `RELATÓRIO DE FOTOS DA EVOLUÇÃO DE OBRA - LEO E MAIARA Q38 L01.xlsx` (planilha de fotos da Lorena)
- `261204 - RELATÓRIO DE EVOLUÇÃO DE OBRA - SARA E UALACE Q38 L03A.pdf` (relatório final atual)

---

## 1. Como o processo funciona hoje (o que os arquivos mostram)

O relatório final é a **junção de duas planilhas impressas em PDF**, coladas com o iLovePDF:

1. **Páginas 1 a 4:** a aba da obra no cronograma do Daniel, impressa em A3, só as colunas B a F (etapa, descrição, início, término, término real, % executado).
2. **Páginas 5 e 6:** a planilha de fotos da Lorena: cabeçalho com logo, endereço, engenheiro e data, depois 6 fotos de drone (página 5) e 6 fotos internas (página 6). Sem legenda.

Ou seja: hoje a Lorena faz, por obra, uma planilha de fotos à mão, imprime duas coisas em PDF e junta. Isso confirma o tamanho da dor.

Confirmações que os arquivos trouxeram:
- **"Aérea" é drone mesmo.** As 6 fotos externas são aéreas. A regra 6 + 6 é o padrão atual, não uma invenção do comando.
- **O público é o dono da obra** (o PDF leva o nome do casal: "Sara e Ualace"). São casas sob encomenda, não unidades à venda.
- **A periodicidade quinzenal já existe na planilha:** colunas de "MEDIÇÃO (%)" a cada 14 dias (08/05, 22/05, 05/06, 19/06 ... 04/12). O corte natural do período é a data de medição, não o dia 15 do mês.

---

## 2. A planilha do engenheiro

### Estrutura
- **Uma aba por obra**, com nome do cliente: `LEONARDO`, `UALACE`, `JULIA`, `R13`, `R12`, `BRUNO`. Não é o formato de "blocos por região" descrito na reunião.
- Cabeçalho (linhas 1 a 6): custo total de mão de obra, nome da obra com o condomínio entre parênteses, encarregado, prazo, data de início e entrega (tudo num texto só, ex.: `DATA INÍCIO: 20/04/2026 DATA ENTREGA: 20/08/2026`), status do cronograma.
- Corpo: cerca de 50 etapas principais, cada uma com subitens. Colunas B a F são as que vão para o cliente. Colunas H em diante são uso interno: pedido de material, custo por etapa, pesos, medições quinzenais em reais.

### Problemas encontrados (importantes para o leitor do sistema)
1. **A aba `R12` tem layout diferente:** tudo uma linha acima, sem a coluna A de marcação e sem pesos. O leitor não pode depender de linha ou coluna fixa.
2. **A marcação de etapa/subitem está desalinhada** na metade de baixo das abas. Exemplo na aba UALACE: a linha "ARREMATES" está marcada como etapa principal 14, e "REBOCO INTERNO (2° PAVIMENTO)", que é etapa principal, está marcada como subitem 14.1. **Esse erro já aparece no PDF que vai para o cliente hoje** (ex.: "13 ALVENARIA PLATIBANDA", "16 CONCRETAGEM" como se fossem etapas). Solução: o sistema identifica etapa principal por ter data de início, e não pela marcação. Testei assim e as 6 abas fecharam com 50 a 53 etapas cada, batendo com o item "ENTREGA".
3. **Vários cabeçalhos estão vazios** (UALACE, R13, R12, BRUNO não têm prazo nem data de entrega no cabeçalho). A data de entrega existe na linha "ENTREGA" no fim da aba; o sistema usa essa.
4. **"DATA DE ATUALIZAÇÃO" está vazia na planilha.** No PDF aparece 04/12/2026, provavelmente digitado na hora. No sistema, essa data vem do período do relatório.
5. **"STATUS CRONOGRAMA: 132 ADIANTADO" engana o cliente.** A fórmula soma os dias de folga de todas as etapas concluídas. Não significa que a obra está 132 dias adiantada. Proponho não mostrar esse número no PDF e mostrar só "Em dia" ou "Adiantada" / "Atrasada", ou a data prevista de entrega.
6. **A planilha tem custo de mão de obra e valores por medição.** Isso nunca pode ir para o PDF. O sistema só lê as colunas B a F e o cabeçalho; o resto é ignorado e nem vai para o banco.

### Percentual geral da obra
Não existe uma célula com o % geral da obra. Dá para calcular com os pesos que já estão na planilha (coluna T): peso da etapa × % executado dos subitens. O cálculo fecha em 100% de peso nas abas completas. Resultado em 04/12:

| Aba | Andamento calculado | Primeira etapa ainda aberta |
|---|---|---|
| LEONARDO | 52,7% | Estrutura piscina |
| UALACE | 51,9% | Reboco interno (térreo) |
| JULIA | 14,1% | Vigamento (2° pavimento) |
| R13 | 8,3% | Alvenaria/pilares da garagem |
| R12 | sem pesos | (calcular por média simples ou pedir pesos ao Daniel) |
| BRUNO | 0% | Serviços preliminares (não começou) |

**Preciso que o Daniel valide esses números antes de irem para o cliente.** Um percentual errado no PDF é pior do que nenhum percentual.

---

## 3. A planilha de fotos da Lorena

- Uma planilha por obra, com 13 imagens: logo + 12 fotos (6 aéreas, 6 internas).
- Cabeçalho que não vem do cronograma: **endereço com quadra e lote** ("Condomínio Boulevard Lagoa, Quadra 38, Lote 01, Serra/ES") e **engenheiro responsável com CREA e telefone**.
- Isso define campos do cadastro da obra (endereço, quadra, lote) e do cadastro do engenheiro (nome, CREA, telefone).

### Identificação da obra
A mesma obra aparece com três nomes diferentes:
- aba da planilha: `UALACE`
- título na planilha: `OBRA UALACE E SARA (BOULEVARD LAGOA)`
- nome do arquivo final: `SARA E UALACE Q38 L03A`

E nenhum deles é do tipo "Alpha 12" ou "Casa Bonfim" citado na reunião. Proposta: o cadastro da obra tem **nome de exibição** (o que a Lorena quiser), **quadra/lote** e **nome da aba na planilha**. Na primeira leitura, o sistema sugere a ligação aba → obra e a Lorena confirma uma vez.

---

## 4. Marca

- O logo que está no relatório atual é um JPEG pequeno (579 × 168 px) com fundo texturizado escuro. Não serve para o PDF novo: precisamos do arquivo original, de preferência SVG ou PNG com fundo transparente.
- Cores medidas no logo do relatório (aproximadas, por causa da compressão JPEG):
  - fundo escuro: cerca de `#273744` (azul acinzentado)
  - dourado: cerca de `#D8B070`
- Cores que o SMIA usou nas peças da Tavolaro: `#4A5A60` e `#F5B54D`.
- **As duas não batem.** `#273744` é bem mais escuro e azulado que `#4A5A60`, e o dourado do logo é mais fechado que o amarelo do SMIA. Também não sei se o "verde" dos logos autorizados é esse azul acinzentado. **Continuo sem aplicar cor até você confirmar a paleta oficial.**
- Tipografia: não encontrada. O logo usa uma fonte geométrica de caixa alta, parecida com a família Avant Garde / Futura, mas isso é palpite visual, não fonte oficial.

---

## 5. Pontos que eu questionaria antes de aprovar

1. **Planilha uma vez por quinzena, não por relatório.** O Daniel manda um arquivo com todas as obras. Subir o mesmo arquivo dentro de cada "Novo relatório" é retrabalho. Proposta: tela "Planilha da quinzena", upload único, o sistema distribui por aba; cada relatório já abre com os dados da obra. Subir planilha avulsa dentro da obra continua possível.
2. **O cronograma completo no PDF.** Hoje o cliente recebe 4 páginas A3 com 200 linhas, quase todas "100%". É transparente, mas ninguém lê. Proposta: uma página de resumo (percentual, etapa atual, próximas etapas, previsão de entrega) e uma linha do tempo com as ~50 etapas principais (concluída / em andamento / a iniciar), sem os subitens. Se o Túlio fizer questão do detalhe, entra como anexo no fim.
3. **A regra 6 + 6.** Vale como padrão, porque é o que já se faz. Mas a obra BRUNO, por exemplo, nem começou, e não vai ter foto interna. Proposta: 6 + 6 é o esperado, e menos que isso só com confirmação (como o comando pede), sem deixar página vazia no PDF.
4. **Fotos do iPhone em HEIC.** As fotos atuais estão em JPEG, mas a câmera do iPhone grava em HEIC por padrão. Proposta: aceitar HEIC e converter. Se preferir só PNG e JPEG, mantenho a recusa com instrução clara.
5. **Fotos de 5 a 10 MB pelo celular.** Reduzir no navegador antes de enviar (cerca de 2500 px no lado maior). No relatório atual as fotos têm 1400 px, então 2500 px já é qualidade superior.
6. **"Regerar sai igual".** Critério proposto: mesmo conteúdo, fotos e layout, com data de criação fixada. Teste por comparação das páginas renderizadas, não byte a byte.
7. **Tecnologia: Django** em vez de FastAPI/Flask, porque login, sessão, hash de senha, admin de usuários e migrações já vêm prontos.

---

## 6. Arquitetura proposta

| Peça | Escolha |
|---|---|
| Aplicação | Python + Django, páginas renderizadas no servidor |
| Banco | PostgreSQL gerenciado, backup diário |
| Arquivos | Armazenamento de objetos privado compatível com S3 (Cloudflare R2 ou Backblaze B2), URLs assinadas de 5 min |
| PDF | WeasyPrint (HTML + CSS), A4 |
| Planilha | openpyxl (.xlsx), xlrd (.xls) |
| Imagens | Pillow (redimensionar, comprimir, corrigir rotação) |
| Proteção de login | django-axes |
| Hospedagem | Render ou Railway (app + Postgres, HTTPS automático), ou VPS com Docker |
| Lote | fila em segundo plano no próprio banco |

Ambientes: desenvolvimento, homologação (domínio de teste) e produção. Nenhuma página indexável. `tavolaro.r2bagency.com` intocado até autorização escrita.

---

## 7. Modelo de dados (revisado com os arquivos)

```
usuarios
  id, nome, email, senha_hash, perfil (admin | usuario), pode_cadastrar_obra, ativo, criado_em, ultimo_login

engenheiros
  id, nome, crea, telefone, ativo

obras
  id, nome_exibicao, cliente (ex.: "Sara e Ualace"), condominio, quadra, lote, cidade_uf,
  aba_planilha (ex.: "UALACE"), engenheiro_id, encarregado, situacao (em_andamento | entregue | pausada),
  data_inicio, data_entrega_prevista, foto_capa, criado_em, criado_por

planilhas_enviadas
  id, arquivo_original (nunca alterado), nome_arquivo, hash_sha256, data_medicao,
  enviado_em, enviado_por, abas_lidas (json), erros_validacao (json)

relatorios
  id, obra_id, periodo_inicio, periodo_fim, planilha_id,
  dados_obra (json congelado: etapas B a F, % calculado, etapa atual, previsão; sem custos),
  engenheiro_snapshot (nome, CREA, telefone no momento do relatório),
  status (pendente | gerado | erro), motivo_erro, pdf, gerado_em, gerado_por, versao_modelo_pdf,
  apagado_em, apagado_por
  -> (obra_id, periodo_inicio, periodo_fim) único, salvo confirmação

fotos_relatorio
  id, relatorio_id, tipo (aerea | interna), caminho_original, caminho_otimizado, legenda, ordem, hash_sha256

anexos
  id, obra_id, relatorio_id (opcional), tipo (pdf), caminho, enviado_em, enviado_por

eventos_de_acesso
  id, usuario_id, acao, alvo, ip, quando
```

Mudanças em relação ao rascunho anterior: entraram `engenheiros` (CREA e telefone vão no PDF), endereço com quadra/lote, `aba_planilha` para ligar a obra à aba do Daniel, e `engenheiro_snapshot` no relatório, que resolve a pergunta "a obra pode trocar de engenheiro": pode, e cada relatório guarda quem era o responsável naquele período.

---

## 8. Campos lidos da planilha (definidos)

| Campo | Onde está | Obrigatório | Validação |
|---|---|---|---|
| Nome da obra | linha "OBRA ..." | sim | casar com `aba_planilha` ou nome |
| Condomínio | parênteses do nome | não | |
| Encarregado | "ENCARREGADO:" | não | |
| Data de início | "DATA INÍCIO:" ou início da etapa 1 | sim | data válida |
| Entrega prevista | linha "ENTREGA" | sim | data válida, depois do início |
| Etapas principais | linhas com data de início | sim | início ≤ término |
| Subitens e % executado | linhas sem data, coluna E | sim | 0 a 100% |
| Término real | coluna F | não | |
| Peso da etapa | coluna T | não | se faltar, % geral por média simples e aviso |

Ignorado de propósito: custos, medições em reais, pedidos de material, "status cronograma".

---

## 9. Proposta de layout do PDF (texto, cores pendentes)

A4 retrato (o atual é A3, ruim para ler no celular, que é onde o cliente abre).

1. **Capa:** foto aérea principal ocupando a metade de cima, logo, nome da obra, endereço (condomínio, quadra, lote), período ("Relatório quinzenal · 21/11 a 04/12/2026").
2. **Resumo:** percentual geral em destaque com barra, etapa atual, próximas 2 ou 3 etapas, previsão de entrega, situação (em dia / adiantada / atrasada), observações. Rodapé com engenheiro responsável e CREA.
3. **Linha do tempo:** as ~50 etapas principais em lista compacta, com marcador de concluída / em andamento / a iniciar e datas previstas. Etapas concluídas agrupadas e recolhidas ("28 etapas concluídas"), para destacar o que está acontecendo.
4. **Vista aérea:** 6 fotos, uma grande e cinco menores, legenda curta opcional.
5. **Área interna:** 6 fotos no mesmo esquema. Se não houver, a página não existe.
6. **(Opcional) Anexo:** cronograma detalhado com subitens, se o Túlio quiser manter.

Rodapé em todas: logo pequeno, página, "Gerado em DD/MM/AAAA". Nome do arquivo: `Tavolaro_[obra]_[AAAA-MM-DD].pdf`.

---

## 10. O que ainda falta

**Arquivos:**
1. Logo original (SVG ou PNG transparente) nas duas versões autorizadas.
2. Paleta e fontes oficiais, ou confirmação de qual par de cores vale (`#273744` + `#D8B070` do logo, ou `#4A5A60` + `#F5B54D` do SMIA).

**Decisões:**
1. Planilha uma vez por quinzena (sugestão) ou dentro de cada relatório (adendo)?
2. Cronograma no PDF: resumo + linha do tempo (sugestão) ou as 4 páginas completas como hoje?
3. Mostrar percentual geral calculado? (Precisa da validação do Daniel.)
4. Esconder o número do "status cronograma" e mostrar só em dia / adiantada / atrasada?
5. Período: corte nas datas de medição da planilha (sugestão) ou outra regra?
6. Aceitar HEIC convertendo?
7. Upload de PDF é para anexar relatórios antigos ao histórico?
8. A aba R12 vai ganhar pesos, ou o % dela fica por média simples?
9. Área pública ou só login? Domínio final? Hospedagem?
