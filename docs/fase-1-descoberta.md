# Relatórios de Obra Tavolaro: Fase 1 (descoberta)

Data: 07/12/2026
Base: comando versão 2 + adendo de histórico por obra (mesma data).
Status: **parado, aguardando aprovação do Roberto.** Nenhum código de produto foi escrito.

---

## 1. O que eu encontrei (e o que não encontrei)

### Brand kit no SMIA
- O SMIA está no Drive como backup do código (pastas `smia-*`, `SMIA`, `smia-cofre.dmg`). O brand kit em si fica no banco do SMIA (tabela `brand_kits`, Supabase local), que **não está acessível daqui**.
- O que achei foi indireto: arquivos de render de peças da Tavolaro gerados pelo SMIA usam esta paleta:
  - primária / fundo: `#4a5a60`
  - acento: `#f5b54d`
  - texto: `#ffffff` sobre fundo escuro, `#111111` sobre fundo claro
- Isso é **uso** da marca, não o kit oficial. Não encontrei tipografia nem regras de logo.
- Ponto de atenção: os logos autorizados são "verde e amarelo" e "branco e amarelo". `#4a5a60` é um cinza azulado/esverdeado escuro. Pode ser o "verde" do logo ou pode ser uma aproximação do SMIA. Só dá para fechar comparando com o arquivo do logo.
- **Conclusão: não vou aplicar cor nenhuma até você confirmar.** Pela regra da seção 5, isso é um "pare e avise".

### Logos
- A pasta "1. ARQUIVOS IMPORTANTES" que aparece na conta é a da R2B/Pires Creative (tem o manual da Pires Creative), não a da Tavolaro. A pasta da Tavolaro com esse nome não está compartilhada com esta conta, ou está em outro Drive.

### Fotos
- Encontrei a estrutura real em `TAVOLARO CONSTRUTORA/2026/`:
  - `VIX/SERRA 03/12/` com subpastas `BOULEVARD LAGOA 1`, `BOULEVARD LAGOA 2`, `CASA MANGUINHOS`
  - `SERRA - 06/11/`
- Padrão: **pasta por visita (região + data) e subpasta por obra.** Arquivos com nome de câmera (`IMG_1755.JPG`), JPEG, de 4,7 a 10,6 MB cada. Não há marcação de aérea/interna no nome.

### Planilha do engenheiro e relatório atual
- **Não encontrei nenhum dos dois.** Sem eles, os campos da planilha e o layout do PDF ficam como hipótese.

---

## 2. Pontos que eu questionaria antes de aprovar

1. **Planilha por relatório ou por quinzena?** O adendo pede para subir a planilha dentro de cada "Novo relatório". Mas o Daniel manda uma planilha só com todas as obras. Se forem 10 obras, a Lorena sobe o mesmo arquivo 10 vezes e o sistema lê a mesma coisa 10 vezes. Isso vai contra "o processo novo tem que ser mais leve".
   **Sugestão:** a Lorena sobe a planilha uma vez por quinzena (tela "Planilha da quinzena"), o sistema reparte por obra, e cada "Novo relatório" já abre com os dados da obra preenchidos. Continua sendo possível subir uma planilha avulsa dentro da obra, para exceções.

2. **6 aéreas + 6 internas por obra, a cada 15 dias, é muito.** A própria Lorena disse que frente e fundo bastam para o exterior. Em obra no início (fundação, estrutura) nem existe foto interna. Travar o PDF em 6+6 vai virar "confirmar com menos" em quase todo relatório, e aviso que aparece sempre deixa de ser lido.
   **Sugestão:** mínimo configurável (ex.: 2 externas, 0 internas), máximo 6+6, e o layout se adapta à quantidade. Se você quiser manter 6+6 como regra, mantenho, mas com esse risco registrado.

3. **"Aérea" quer dizer drone?** As fotos achadas parecem de celular/câmera no chão. Se não houver drone em toda visita, o nome certo é "externa", e a regra muda.

4. **Formato das fotos de iPhone.** iPhone grava em HEIC por padrão. O adendo aceita só PNG e JPEG. As fotos atuais estão em JPG, então hoje funciona, mas se alguém subir direto do celular vai ser recusado. Proposta: aceitar HEIC e converter para JPEG no servidor (o PDF continua só com JPEG). Se preferir não, mantenho a recusa com mensagem clara ("mude a câmera para 'Mais compatível'").

5. **Upload pelo celular com fotos de 5 a 10 MB.** 12 fotos podem passar de 100 MB em 4G. Proposta: o navegador reduz a foto antes de enviar (para cerca de 2500 px no lado maior), sem perda visível no PDF A4.

6. **"Relatório gerado de novo sai igual".** Byte a byte é impossível de garantir com qualquer gerador de PDF por causa de metadados. Proposta de critério: mesmo conteúdo, mesmas fotos, mesmo layout, e a data de criação do PDF fixada na data de geração original. Testo comparando a imagem renderizada das páginas.

7. **Escolha técnica.** O comando sugere FastAPI ou Flask. Recomendo **Django**: já vem com login, hash de senha (argon2), sessão com expiração, proteção CSRF, migrações e tela de administração de usuários. Com FastAPI eu teria de montar tudo isso com bibliotecas avulsas. Para uma equipe pequena manter, menos peças é melhor.

---

## 3. Arquitetura proposta

| Peça | Escolha | Por quê |
|---|---|---|
| Aplicação | Python + Django, páginas renderizadas no servidor (sem app separado de front) | um só projeto, auth e admin prontos |
| Banco | PostgreSQL gerenciado com backup diário automático | vários usuários ao mesmo tempo |
| Arquivos | Armazenamento de objetos privado, compatível com S3 (ex.: Cloudflare R2 ou Backblaze B2) | sem custo de saída alto; URLs assinadas de 5 min |
| PDF | WeasyPrint (HTML + CSS) | layout bonito com controle de tipografia |
| Planilha | openpyxl (.xlsx) e xlrd (.xls) | os dois formatos do adendo |
| Imagens | Pillow (redimensionar, comprimir, corrigir rotação EXIF) | |
| Proteção de login | django-axes (bloqueio por tentativas) | |
| Hospedagem | Render ou Railway (app + Postgres), ou VPS com Docker | decidir por custo; HTTPS automático nas duas primeiras |
| Geração em lote | fila simples no próprio banco (tarefa em segundo plano) | gerar 10 PDFs não pode travar a tela |

Ambientes: desenvolvimento (local), homologação (domínio de teste, dados fictícios) e produção. `robots.txt` bloqueando tudo + cabeçalho `X-Robots-Tag: noindex` em todas as páginas.

O site `tavolaro.r2bagency.com` não é tocado em nenhuma fase até sua autorização por escrito.

---

## 4. Modelo de dados (rascunho)

Junta a seção 7 do comando com a seção G do adendo. Campos da planilha ficam em aberto até eu ver o arquivo.

```
usuarios
  id, nome, email (único), senha_hash, perfil (admin | usuario), pode_cadastrar_obra (bool),
  ativo, criado_em, ultimo_login

obras
  id, nome ("Alpha 12"), codigo_lote (opcional), responsavel (engenheiro),
  regiao (Boulevard | Vitória | Alphaville | Guarapari), situacao (em_andamento | entregue | pausada),
  data_inicio, foto_capa (caminho), criado_em, criado_por
  -> nome é único entre obras ativas; aliases opcionais para casar com o nome que vem na planilha

planilhas_enviadas
  id, arquivo_original (caminho, nunca alterado), nome_arquivo, hash_sha256,
  enviado_em, enviado_por, obras_encontradas (json da leitura), erros_validacao (json)

relatorios
  id, obra_id, periodo_inicio, periodo_fim, planilha_id, dados_obra (json congelado do que entrou no PDF),
  status (pendente | gerado | erro), motivo_erro, pdf (caminho), gerado_em, gerado_por,
  versao_modelo_pdf, apagado_em, apagado_por
  -> restrição: (obra_id, periodo_inicio, periodo_fim) único, a menos que o usuário confirme duplicidade

fotos_relatorio
  id, relatorio_id, tipo (aerea | interna), caminho_original, caminho_otimizado, legenda, ordem, hash_sha256

anexos
  id, obra_id, relatorio_id (opcional), tipo (pdf), caminho, enviado_em, enviado_por

eventos_de_acesso
  id, usuario_id, acao (login, login_falhou, gerar_pdf, baixar_pdf, apagar_relatorio, ...),
  alvo, ip, quando
```

Decisões embutidas:
- `dados_obra` é uma cópia dos dados usados no PDF. Assim, regerar com as mesmas entradas sai igual, mesmo que a planilha seja relida de outro jeito no futuro.
- `versao_modelo_pdf` guarda qual template gerou o PDF. Template novo nunca regera relatório antigo.
- Apagar relatório é exclusão lógica (`apagado_em`), com dupla confirmação e evento no log. Arquivos só são removidos por rotina manual do admin.
- Fotos e PDFs nunca vão para o banco, só o caminho.

---

## 5. Campos esperados da planilha (hipótese, confirmar com o arquivo real)

Pelo que foi dito na reunião: blocos por região/responsável, cada obra com andamento e datas. Espero algo como:

| Campo | Obrigatório? | Validação |
|---|---|---|
| Nome da obra | sim | não vazio; casar com obra cadastrada |
| Código do lote | não | |
| Região / bloco | sim (deduzido do bloco) | |
| Percentual de andamento | sim | 0 a 100 (aceitar 0,45 ou 45%) |
| Etapa atual | sim | |
| Próxima etapa | não | |
| Data de início | não | data válida |
| Prazo previsto | sim | data válida, não anterior ao início |
| Observações do engenheiro | não | |

Leitura tolerante a blocos: o leitor procura o cabeçalho de cada bloco em vez de assumir linha fixa, e ignora linhas em branco. Obra da planilha que não existe no cadastro aparece na prévia como "não cadastrada", com opção de criar.

---

## 6. Telas

1. **Login** (única página pública).
2. **Quadro de obras**: grade de cartões (capa, nome, situação, data do último relatório, total de relatórios, selo "atrasado" se passou de 15 dias do fim do último período). Filtro por situação e busca.
3. **Página da obra**: histórico do mais recente ao mais antigo, botão "Novo relatório", anexos.
4. **Novo relatório** (passos): período sugerido → planilha → fotos → seleção aérea/interna → prévia → gerar.
5. **Admin**: usuários (criar, desativar, redefinir senha) e log de acesso.

Tudo pensado para celular primeiro na parte de envio de fotos.

---

## 7. Proposta de layout do PDF (em texto, sem cor até aprovação)

A4 retrato, margens generosas, uma família tipográfica do kit (pendente).

- **Página 1, capa:** foto de capa da obra sangrando a metade superior. Logo no topo. Nome da obra grande, período ("Relatório quinzenal · 01 a 15/12/2026") e região. Sem texto institucional.
- **Página 2, resumo:** um número grande com o percentual, barra de progresso, três blocos curtos: etapa atual, próxima etapa, prazo previsto. Observações do engenheiro em texto corrido, com o nome do responsável.
- **Página 3, área externa:** 1 foto grande + grade de até 5 menores, legenda curta em cada.
- **Página 4, área interna:** mesmo esquema. Se não houver fotos internas, a página não existe (não fica página vazia).
- **Rodapé em todas:** logo pequeno, número da página, "Gerado em 07/12/2026".
- Sem tabelas com cara de planilha. Nome do arquivo: `Tavolaro_[obra]_[AAAA-MM-DD].pdf`, com a data do fim do período.

---

## 8. Do que eu preciso para seguir

**Arquivos (bloqueiam a Fase 1):**
1. Planilha de exemplo do Daniel (pode ser anonimizada).
2. Um relatório PDF atual, feito pela Lorena.
3. Acesso à pasta "1. ARQUIVOS IMPORTANTES" da Tavolaro, ou os dois logos (de preferência em SVG ou PNG transparente).
4. O brand kit da Tavolaro exportado do SMIA (paleta, fontes, regras), ou confirmação de que `#4a5a60` e `#f5b54d` são as cores oficiais.

**Decisões:**
1. Público do relatório é o comprador do imóvel?
2. Planilha uma vez por quinzena (minha sugestão) ou dentro de cada relatório (como está no adendo)?
3. 6+6 obrigatório ou mínimo configurável?
4. "Aérea" é drone ou só externa?
5. Aceitar HEIC convertendo para JPEG?
6. Periodicidade quinzenal confirmada? Dia de corte (1 a 15 e 16 ao fim do mês, ou a cada 15 dias a partir do início da obra)?
7. Upload de PDF serve para anexar relatório antigo ao histórico? (Se sim, vira anexo, sem regerar.)
8. Obra pode trocar de engenheiro no meio? (Proposta: sim, e o relatório guarda o nome de quem era o responsável naquele período.)
9. Área pública institucional no novo site ou só login? (Padrão: só login.)
10. Domínio final, hospedagem preferida e quem recebe os alertas de backup.
