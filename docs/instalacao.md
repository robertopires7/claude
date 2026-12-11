# Instalação gratuita (piloto)

Custo zero enquanto o cliente não compra. Três serviços grátis e o Cloudflare da R2B:

| Peça | Onde | Plano |
|---|---|---|
| Sistema | Render | Free (dorme após 15 min sem uso; a primeira abertura depois leva ~50 s) |
| Banco PostgreSQL | Neon | Free (0,5 GB, sobra para anos de histórico) |
| Fotos, planilhas e PDFs | Cloudflare R2 (conta da R2B) | Free até 10 GB |
| Domínio tavolaro.r2bagency.com | Cloudflare (DNS da R2B) | — |

Tempo estimado: 20 a 30 minutos, tudo pelo navegador. Ninguém precisa passar chave para o Claude.

## 1. Banco (Neon)

1. Entrar em neon.tech com a conta do GitHub.
2. Criar projeto `tavolaro-relatorios`, região **São Paulo (sa-east-1)** se houver, senão a mais próxima.
3. Copiar a **connection string** (começa com `postgresql://` e termina com `?sslmode=require`). Guardar para o passo 3.

## 2. Arquivos (Cloudflare R2)

1. No painel do Cloudflare da R2B: **R2 Object Storage** → **Create bucket** → nome `tavolaro-relatorios`. Não ligar acesso público.
2. **R2** → **Manage API tokens** → **Create API token**: permissão **Object Read & Write**, só no bucket `tavolaro-relatorios`.
3. Copiar e guardar: **Access Key ID**, **Secret Access Key** e o endpoint `https://<ID-da-conta>.r2.cloudflarestorage.com`. A chave secreta só aparece uma vez.

## 3. Sistema (Render)

1. Entrar em render.com com a conta do GitHub e dar acesso ao repositório `robertopires7/claude`.
2. **New** → **Blueprint** → escolher o repositório. O Render lê o arquivo `render.yaml` e já cria o serviço `tavolaro-relatorios` no plano Free, na branch do sistema.
3. Preencher as variáveis que ele pedir:
   - `DATABASE_URL`: a connection string do Neon.
   - `S3_ENDPOINT_URL`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`: os dados do R2.
   - `ADMIN_EMAIL`: o e-mail do administrador (Roberto).
   - `ADMIN_SENHA_INICIAL`: uma senha provisória com pelo menos 10 caracteres. Trocar no primeiro acesso (clicar no próprio nome no topo).
4. Aguardar o primeiro deploy (uns 5 a 10 minutos). Testar em `https://tavolaro-relatorios.onrender.com`.

## 4. Domínio (Cloudflare DNS)

Autorizado pelo Roberto em 07/12/2026. Cópia do site antigo guardada antes da troca.

1. No Render: serviço → **Settings** → **Custom Domains** → adicionar `tavolaro.r2bagency.com`.
2. No Cloudflare, zona `r2bagency.com` → **DNS**: editar o registro `tavolaro` (hoje aponta para o Netlify) para **CNAME** → `tavolaro-relatorios.onrender.com`, com a nuvem **cinza (DNS only)** até o Render emitir o certificado. Depois pode ficar laranja, com SSL em **Full (strict)**.
3. No Netlify, remover `tavolaro.r2bagency.com` do site antigo para não haver conflito.

## 5. Acessos

Entrar como administrador, ir em **Usuários** e criar:

- Lorena (engenharia1@tavolaroconstrutora.com.br): perfil Usuário, marcar **pode cadastrar obras**.
- Túlio: fica para depois. Quando for liberar, perfil Usuário (vê e baixa relatórios).

Passar a senha provisória por um canal seguro e pedir para trocar no primeiro acesso.

## Se o administrador perder a senha

O plano grátis do Render não tem terminal, então a senha é redefinida por uma variável:

1. No Render: serviço `tavolaro-relatorios` → **Environment** → **Add Environment Variable**: nome `ADMIN_NOVA_SENHA`, valor a nova senha (pelo menos 10 caracteres, digitada por você direto no Render).
2. **Save, rebuild, and deploy**. Ao subir, o sistema troca a senha do e-mail que está em `ADMIN_EMAIL`, tira o bloqueio de tentativas erradas e registra o evento.
3. Entrar com a nova senha e **apagar** a variável `ADMIN_NOVA_SENHA` no Render.

Cada valor é aplicado uma vez só: se a variável ficar esquecida, uma senha trocada depois pela tela não volta à anterior.

## Fotos

As fotos enviadas ficam guardadas por 15 dias e depois são apagadas automaticamente (ao ligar o sistema e a cada 6 horas de uso). O PDF gerado continua guardado. O prazo está em `FOTOS_DIAS_GUARDADAS`, no `config/settings.py`.

## Depois, se o cliente comprar

Trocar o serviço do Render para o plano pago (Starter) e acabou a espera da primeira abertura. Nada no sistema muda.
