# Relatórios de Obra Tavolaro: Fase 1 (descoberta)

Data: 07/12/2026 · Revisão 2 (com os arquivos reais)
Base: comando versão 2 + adendo de histórico por obra.
Status: **Fase 1 respondida pelo Roberto em 07/12. Fase 2 entregue (PDF de amostra), aguardando aprovação visual.**

> **Regra definida pelo Roberto em 07/12/2026:** as planilhas não são alteradas e o relatório segue **exatamente** o que está nos relatórios atuais. É assim que a Tavolaro trabalha. O sistema só automatiza a montagem; não reinterpreta, não corrige e não resume os dados.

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

### Como o sistema lê a planilha (sem mudar nada nela)
- O arquivo do Daniel é guardado como veio e nunca é editado. O sistema lê uma cópia.
- Para cada obra, o PDF reproduz a aba **linha por linha, na ordem da planilha**, só nas colunas B a F, como no relatório atual: etapa, descrição, data início, data término, término real e "EXECUTADO (%)".
- Numeração, marcação de etapa principal e subitem, textos e status são copiados **como estão**, inclusive o "STATUS CRONOGRAMA" (ex.: "132 ADIANTADO") e campos em branco do cabeçalho (ex.: "PRAZO: MESES").
- Nada é calculado nem acrescentado: sem percentual geral, sem resumo, sem reorganizar etapas.
- O que fica de fora é só o que já fica de fora hoje: colunas H em diante (material, custos, pesos, medições em reais) e a linha de custo total de mão de obra.

### Diferenças entre abas que o leitor precisa aceitar
Não são erros para corrigir, são variações reais de como as abas estão montadas:
1. **A aba `R12` começa uma linha acima** e não tem a coluna A. O leitor localiza o cabeçalho pelo texto "ETAPA" / "DESCRIÇÃO", e não por linha fixa.
2. **A coluna A (p / s / P / S) nem sempre acompanha o conteúdo.** O sistema segue a marcação que está na planilha, como o relatório atual faz.
3. **"DATA DE ATUALIZAÇÃO" está vazia na planilha.** No relatório atual aparece a data do relatório (04/12/2026). O sistema preenche com a data de fim do período, que é o mesmo comportamento.
4. **Algumas fórmulas dependem de "hoje"** (ex.: contador de dias). Só importa se alguma delas aparecer nas colunas B a F; nas abas enviadas, não aparece.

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

## 5. Pontos ainda em aberto

1. **Planilha uma vez por quinzena ou dentro de cada relatório?** Não muda a planilha, só o fluxo no sistema. O Daniel manda um arquivo com todas as obras. Sugestão: a Lorena sobe esse arquivo uma vez e o sistema usa a aba certa em cada relatório. Subir dentro de cada relatório continua possível.
2. **Fotos do iPhone em HEIC.** Aceitar e converter para JPEG, ou recusar com instrução? As fotos atuais estão em JPEG.
3. **Fotos de 5 a 10 MB pelo celular.** Reduzir no navegador antes de enviar (cerca de 2500 px no lado maior). No relatório atual as fotos têm cerca de 1400 px.
4. **"Regerar sai igual".** Critério: mesmo conteúdo, fotos e layout, com data de criação fixada. Teste por comparação das páginas renderizadas.
5. **Tecnologia: Django**, porque login, sessão, hash de senha, admin de usuários e migrações já vêm prontos.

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
  id, obra_id, data_relatorio, planilha_id,
  dados_obra (json congelado: cabeçalho e linhas B a F da aba, na ordem e como estão; sem custos),
  engenheiro_snapshot (nome, CREA, telefone no momento do relatório),
  status (pendente | gerado | erro), motivo_erro, pdf, gerado_em, gerado_por, versao_modelo_pdf,
  apagado_em, apagado_por
  -> (obra_id, data_relatorio) único, salvo confirmação

fotos_relatorio
  id, relatorio_id, tipo (aerea | interna), caminho_original, caminho_otimizado, legenda, ordem, hash_sha256

anexos
  id, obra_id, relatorio_id (opcional), tipo (pdf), caminho, enviado_em, enviado_por

eventos_de_acesso
  id, usuario_id, acao, alvo, ip, quando
```

Mudanças em relação ao rascunho anterior: entraram `engenheiros` (CREA e telefone vão no PDF), endereço com quadra/lote, `aba_planilha` para ligar a obra à aba do Daniel, e `engenheiro_snapshot` no relatório, que resolve a pergunta "a obra pode trocar de engenheiro": pode, e cada relatório guarda quem era o responsável naquele período.

---

## 8. O que é lido da planilha

| Bloco | Onde está | Como entra no PDF |
|---|---|---|
| Nome da obra | linha "OBRA ..." | texto igual |
| Encarregado, prazo, data início, data entrega | linhas do cabeçalho | texto igual, mesmo em branco |
| Data de atualização | (vazia na planilha) | data de fim do período |
| Status cronograma | número + "ADIANTADO"/"ATRASADO" | igual |
| "PRIMEIRA ETAPA", "SEGUNDA ETAPA" | títulos de bloco | igual |
| Linhas de etapa e subitem | colunas B a F, da primeira etapa até "ENTREGA" | linha por linha, na ordem |

Validação antes de gerar (só avisa, não corrige):
- aba da obra não encontrada no arquivo;
- percentual fora de 0 a 100%;
- data que não é data;
- linha "ENTREGA" ausente.

Se houver aviso, a Lorena vê a lista e decide: gerar assim mesmo ou pedir correção ao Daniel. O sistema nunca altera o valor.

---

## 9. Layout do PDF: mesma estrutura do relatório atual

Mesma ordem, mesmas seções, mesmo formato A3:

1. **Cronograma de obra** (páginas 1 a 4 no exemplo, varia por obra): cabeçalho com nome da obra, encarregado, prazo, datas, data de atualização, logo e status cronograma; depois "PRIMEIRA ETAPA", "SEGUNDA ETAPA" e as linhas da aba, com as mesmas colunas. Mantém os destaques visuais que o relatório já tem (etapa principal destacada, percentual concluído em verde).
2. **Relatório fotográfico de evolução de obra:** cabeçalho com logo, título "RELATÓRIO FOTOGRÁFICO DE EVOLUÇÃO DE OBRA", endereço, engenheiro responsável com CREA e telefone, e data. Depois 6 fotos aéreas em grade 2 × 3, e na página seguinte 6 fotos internas em grade 2 × 3. Sem legenda, como hoje.

Nome do arquivo: segue o padrão atual, `AAMMDD - RELATÓRIO DE EVOLUÇÃO DE OBRA - [CLIENTE] [QUADRA LOTE].pdf` (ex.: `261204 - RELATÓRIO DE EVOLUÇÃO DE OBRA - SARA E UALACE Q38 L03A.pdf`). Isso substitui o padrão "Tavolaro_[obra]_[data]" do comando, para não mudar o que o cliente já recebe.

O que o sistema muda: só o trabalho manual. Acabam a planilha de fotos montada à mão, a impressão em PDF e a junção no iLovePDF.

**Ponto para confirmar:** "exatamente como está" vale também para o visual (tabela com cara de Excel, fontes e bordas iguais), ou mantemos conteúdo e estrutura idênticos e só deixamos o acabamento mais limpo com o logo em boa resolução? O comando original dizia "remodelado, não copiado"; a sua instrução de hoje prevalece, então por padrão vou copiar o visual atual.

---

## 10. Decisões do Roberto (07/12/2026)

1. **Planilhas não são alteradas.** O visual do relatório é modernizado para o cliente entender melhor, mas **títulos, subtítulos, números e textos ficam exatamente como na planilha e no relatório atual**. Nada é calculado nem acrescentado como dado.
2. **Visual com a paleta do SMIA:** `#4A5A60` (principal), `#F5B54D` (destaque), `#111111` (texto), `#FFFFFF`.
3. **Logo:** o Roberto envia depois. Até lá a amostra usa um recorte provisório do logo do relatório atual.
4. **"STATUS CRONOGRAMA" é em dias** (ex.: 132 dias adiantado). O PDF mostra "132 dias".
5. **Periodicidade:** um relatório por quinzena para todos os clientes, mas **o sistema não se prende a datas**. Sempre que a Lorena enviar os dados, o relatório é gerado.

Consequências no sistema:
- O relatório é identificado pela **data do relatório** (a "DATA DE ATUALIZAÇÃO" / "DATA" que aparece no PDF), escolhida pela Lorena no envio. Sai a exigência de período início/fim do adendo.
- Sem trava e sem selo de "atrasado" no quadro de obras: o cartão mostra só a data do último relatório.
- Mesmo relatório duas vezes (mesma obra, mesma data): o sistema pede confirmação, como no adendo.
- Fluxo da quinzena: a Lorena sobe a planilha do Daniel uma vez, escolhe as fotos de cada obra e gera todos os relatórios de uma vez, ou obra por obra.

### Autorização sobre o site antigo (07/12/2026)

O Roberto autorizou por escrito, nesta data: "autorizo tirar o site antigo de tavolaro.r2bagency.com do ar". O sistema novo vai ocupar o endereço tavolaro.r2bagency.com, na hospedagem da R2. Antes da troca, o conteúdo do site antigo é copiado e guardado para poder voltar atrás. O site institucional tavolaroconstrutora.com.br não é tocado.

## 11. O que ainda falta

1. Logo original (SVG ou PNG transparente).
2. Fonte oficial. A amostra usa Inter como **provisória**; troco quando o kit chegar.
3. Aprovação visual da amostra (Fase 2).
4. Abertos, sem urgência: HEIC do iPhone, uso do upload de PDF, domínio e hospedagem.
