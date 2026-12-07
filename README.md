# Relatórios de obra · Tavolaro Construtora

Sistema interno que gera o relatório de evolução de obra em PDF a partir da planilha do engenheiro e das fotos (6 aéreas e 6 internas), e guarda o histórico de cada obra.

Substitui o site de teste `tavolaro.r2bagency.com`. **Esse site antigo só é desligado com autorização escrita do Roberto.** Não confundir com `tavolaroconstrutora.com.br`, que é o site institucional e não tem relação com este sistema.

Decisões e levantamento: `docs/fase-1-descoberta.md`.

## Como funciona, em uma frase por tela

1. **Planilhas**: a Lorena envia a planilha da quinzena como o engenheiro mandou. O arquivo original fica guardado sem nenhuma alteração; o sistema só lê as colunas B a F (custos nunca são lidos).
2. **Obras**: cada obra aponta para uma aba da planilha. O quadro mostra as obras em cartões com foto de capa, filtro por situação e busca.
3. **Novo relatório**: data, planilha, envio das fotos (reduzidas no navegador antes de subir), escolha das 6 aéreas e 6 internas na ordem, revisão e geração.
4. **Gerar todos**: gera de uma vez os relatórios em preparação de todas as obras.
5. **Histórico**: cada obra lista os relatórios do mais novo para o mais antigo, com data, quem gerou, situação e download.

Regras que o sistema garante:

- Títulos, textos e números saem exatamente como estão na planilha. Nada é calculado.
- Menos de 6 fotos de algum tipo, avisos na planilha ou relatório repetido (mesma obra e mesma data) pedem confirmação explícita antes de gerar.
- Relatório gerado não muda mais: o PDF fica guardado e registra a versão do modelo usada (`relatorios/pdf/v1/`). Um modelo novo vai numa pasta nova (`v2`) e não afeta os antigos.
- Apagar é só para administrador, pede marcar a confirmação e digitar APAGAR, fica registrado e o arquivo continua guardado.
- Fotos, planilhas e PDFs ficam só no armazenamento privado. O download passa pelo login; no S3 o link é assinado e vale 5 minutos.
- Sem cadastro público, senha com argon2, bloqueio de 30 minutos depois de 5 senhas erradas, sessão de 8 horas que acaba ao fechar o navegador.
- Nenhuma página é indexável (`X-Robots-Tag: noindex` e `robots.txt`).
- Nada é enviado por e-mail, WhatsApp ou qualquer outro canal automático.

## Rodar no computador (desenvolvimento)

Precisa de Python 3.13, PostgreSQL e as bibliotecas do WeasyPrint (Pango).

```bash
pip install -r requirements-dev.txt
export DATABASE_URL=postgres://postgres@localhost:5432/tavolaro
python manage.py migrate
python manage.py criar_admin roberto@exemplo.com "Roberto"
python manage.py runserver
```

Os arquivos ficam em `arquivos_privados/`, fora do repositório (está no `.gitignore`).

Testes (usam planilha e fotos sintéticas, nunca dados de cliente):

```bash
pytest
```

## Produção

Configuração por variáveis de ambiente; veja `.env.exemplo`. O `Dockerfile` instala as dependências do PDF, roda as migrações e sobe o gunicorn na porta 8000. Precisa de HTTPS na frente (o sistema já força HTTPS e cookies seguros fora do desenvolvimento).

```bash
docker build -t tavolaro-relatorios .
docker run --env-file .env -p 8000:8000 tavolaro-relatorios
```

Recomendações:

- Banco PostgreSQL gerenciado, com backup automático diário.
- Armazenamento S3 compatível (AWS S3, Cloudflare R2, DigitalOcean Spaces) com o bucket **privado**, sem acesso público e com versionamento ligado.
- A geração em lote roda em segundo plano dentro do próprio servidor. Como garantia, agende `python manage.py processar_fila` a cada 5 minutos: se algum relatório ficou na fila (por exemplo, o servidor reiniciou no meio), ele é gerado.

### Primeiro acesso

1. `python manage.py criar_admin email "Nome"` cria o administrador (a senha é pedida no terminal).
2. Pelo sistema, em **Usuários**, o administrador cria os outros acessos. A Lorena precisa de "pode cadastrar obras". O Túlio pode ser usuário comum: vê as obras e baixa os relatórios.
3. Em **Engenheiros**, cadastrar o engenheiro como deve sair no relatório.
4. Em **Obras**, cadastrar cada obra com a aba correspondente da planilha.

## Backup e restauração

O que precisa de backup: o banco (cadastros, histórico, registro de acessos) e o armazenamento (planilhas originais, fotos, PDFs). Um sem o outro não basta.

```bash
# backup
pg_dump --format=custom "$DATABASE_URL" > tavolaro-$(date +%F).dump
aws s3 sync s3://$S3_BUCKET ./backup-arquivos --endpoint-url "$S3_ENDPOINT_URL"

# restauração (banco vazio)
pg_restore --no-owner --dbname "$DATABASE_URL" tavolaro-AAAA-MM-DD.dump
aws s3 sync ./backup-arquivos s3://$S3_BUCKET --endpoint-url "$S3_ENDPOINT_URL"
```

Teste a restauração num banco separado antes de precisar dela de verdade.

## Trocar o logo e a fonte

- Logo: `relatorios/pdf/logo.png` (PDF) e `relatorios/static/relatorios/logo.png` (telas). É o logo oficial, confirmado pelo Roberto em 07/12/2026.
- Fonte: Inter é **provisória**. A fonte oficial da Tavolaro entra em `relatorios/pdf/fontes/` e `relatorios/static/relatorios/fontes/`.
- Mudança visual no PDF depois que o sistema estiver em uso vai numa pasta nova (`relatorios/pdf/v2/`) e em `VERSAO_ATUAL` em `relatorios/servicos/pdf.py`, para os relatórios antigos continuarem iguais.

## Limitações conhecidas

- Fonte provisória (Inter) até o envio da oficial.
- Relatórios antigos feitos fora do sistema entram como PDF anexado à obra; o sistema não lê esses PDFs.
- A obra é ligada à planilha pelo nome da aba. Se o engenheiro renomear a aba, é preciso atualizar o cadastro da obra.
- Fotos são guardadas já otimizadas (lado maior até 2500 px), não o original da câmera.
