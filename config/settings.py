"""Configurações do sistema de relatórios de obra.

Tudo que muda entre ambientes vem de variáveis de ambiente (veja .env.exemplo).
"""
import os
from pathlib import Path

import dj_database_url

BASE_DIR = Path(__file__).resolve().parent.parent


def _bool(nome, padrao=False):
    return os.environ.get(nome, str(padrao)).lower() in ("1", "true", "sim", "yes")


AMBIENTE = os.environ.get("AMBIENTE", "desenvolvimento")  # desenvolvimento | homologacao | producao
DEBUG = _bool("DEBUG", AMBIENTE == "desenvolvimento")
SECRET_KEY = os.environ.get("SECRET_KEY", "")
if not SECRET_KEY:
    if AMBIENTE != "desenvolvimento":
        raise RuntimeError("SECRET_KEY é obrigatória fora do desenvolvimento.")
    SECRET_KEY = "dev-inseguro-nao-usar-em-producao"

ALLOWED_HOSTS = [h.strip() for h in os.environ.get("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if h.strip()]
CSRF_TRUSTED_ORIGINS = [o.strip() for o in os.environ.get("CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "axes",
    "relatorios",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "axes.middleware.AxesMiddleware",
    "relatorios.middleware.SemIndexacaoMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# Banco: sempre PostgreSQL (DATABASE_URL). Ex.: postgres://usuario:senha@host:5432/tavolaro
DATABASES = {
    "default": dj_database_url.config(
        default="postgres://postgres@localhost:5433/tavolaro",
        conn_max_age=60,
        ssl_require=_bool("DATABASE_SSL", AMBIENTE == "producao"),
    )
}

AUTH_USER_MODEL = "relatorios.Usuario"
LOGIN_URL = "entrar"
LOGIN_REDIRECT_URL = "quadro"
LOGOUT_REDIRECT_URL = "entrar"

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",
    "django.contrib.auth.backends.ModelBackend",
]

# Proteção contra força bruta: 5 erros bloqueiam o par e-mail + IP por 30 minutos.
AXES_FAILURE_LIMIT = 5
AXES_COOLOFF_TIME = 0.5  # horas
AXES_LOCKOUT_PARAMETERS = [["username", "ip_address"]]
AXES_RESET_ON_SUCCESS = True
AXES_LOCKOUT_TEMPLATE = "relatorios/bloqueado.html"
AXES_USERNAME_FORM_FIELD = "username"
AXES_USERNAME_CALLABLE = "relatorios.permissoes.email_das_tentativas"

# Sessão: expira em 8 horas e ao fechar o navegador.
SESSION_COOKIE_AGE = 8 * 60 * 60
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"

if AMBIENTE != "desenvolvimento":
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30
    SECURE_HSTS_INCLUDE_SUBDOMAINS = False
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"

LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Sao_Paulo"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# Arquivos (fotos, planilhas, PDFs): nunca públicos.
# Produção: armazenamento de objetos compatível com S3, privado, com URL assinada de 5 minutos.
# Desenvolvimento: pasta local fora do servidor web, entregue só por view com login.
ARMAZENAMENTO = os.environ.get("ARMAZENAMENTO", "local")  # local | s3
MEDIA_ROOT = Path(os.environ.get("MEDIA_ROOT", BASE_DIR / "arquivos_privados"))
if ARMAZENAMENTO == "s3":
    _padrao = {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            "bucket_name": os.environ["S3_BUCKET"],
            "endpoint_url": os.environ.get("S3_ENDPOINT_URL") or None,
            "region_name": os.environ.get("S3_REGION") or None,
            "access_key": os.environ["S3_ACCESS_KEY_ID"],
            "secret_key": os.environ["S3_SECRET_ACCESS_KEY"],
            "default_acl": None,  # o bucket já é privado; o R2 da Cloudflare não usa ACL
            "querystring_auth": True,
            "querystring_expire": 300,
            "file_overwrite": False,
            "signature_version": "s3v4",
        },
    }
else:
    _padrao = {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
        "OPTIONS": {"location": str(MEDIA_ROOT), "base_url": None},
    }
STORAGES = {
    "default": _padrao,
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"
                    if AMBIENTE != "desenvolvimento" else
                    "django.contrib.staticfiles.storage.StaticFilesStorage"},
}

# Uploads
DATA_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
TAMANHO_MAX_FOTO = 30 * 1024 * 1024
TAMANHO_MAX_PLANILHA = 20 * 1024 * 1024
TAMANHO_MAX_ANEXO = 40 * 1024 * 1024
FOTOS_POR_TIPO = 6
# Fotos enviadas são apagadas depois deste prazo para liberar espaço. O PDF gerado continua guardado.
FOTOS_DIAS_GUARDADAS = 15

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": os.environ.get("LOG_LEVEL", "INFO")},
    "loggers": {"fontTools": {"level": "WARNING"}, "weasyprint": {"level": "ERROR"}},
}
