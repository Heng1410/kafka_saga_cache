from pathlib import Path
import os



# =========================================================
# BASE DIRECTORY
# =========================================================

BASE_DIR = Path(__file__).resolve().parent.parent



# =========================================================
# SECURITY
# =========================================================

SECRET_KEY = 'dev-secret-key'

DEBUG = True

ALLOWED_HOSTS = ['*']



# =========================================================
# INSTALLED APPS
# =========================================================

INSTALLED_APPS = [

    # Default Django apps
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # Django REST Framework
    'rest_framework',

    # Local microservice app
    'orders',
]



# =========================================================
# MIDDLEWARE
# =========================================================

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]



ROOT_URLCONF = 'config.urls'



# =========================================================
# TEMPLATES
# =========================================================

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]



WSGI_APPLICATION = 'config.wsgi.application'



# =========================================================
# DATABASE
# =========================================================

DATABASES = {
    'default': {

        # PostgreSQL backend
        'ENGINE': 'django.db.backends.postgresql',

        # Database values from Docker environment variables
        'NAME': os.getenv('DB_NAME'),
        'USER': os.getenv('DB_USER'),
        'PASSWORD': os.getenv('DB_PASSWORD'),
        'HOST': os.getenv('DB_HOST'),
        'PORT': os.getenv('DB_PORT'),
    }
}



# =========================================================
# PASSWORD VALIDATION
# =========================================================

AUTH_PASSWORD_VALIDATORS = []



# =========================================================
# LANGUAGE / TIMEZONE
# =========================================================

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'UTC'

USE_I18N = True

USE_TZ = True



# =========================================================
# STATIC FILES
# =========================================================

STATIC_URL = 'static/'



# =========================================================
# DEFAULT PRIMARY KEY
# =========================================================

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'



# =========================================================
# DJANGO REST FRAMEWORK
# =========================================================

REST_FRAMEWORK = {

    # Default response format
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
    ],
}



# WHY: This tells Django to use Valkey/Redis as the cache backend.
# Valkey speaks the Redis protocol, so django-redis works with it.
CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",

        # WHY: CACHE_LOCATION comes from docker-compose.yml.
        # Example for order-service: redis://valkey:6379/1
        "LOCATION": os.environ.get("CACHE_LOCATION", "redis://valkey:6379/0"),

        "OPTIONS": {
            # WHY: This is the django-redis client class.
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
        },
    }
}



# =========================================================
# KAFKA SETTINGS
# =========================================================

KAFKA_BOOTSTRAP_SERVERS = os.getenv(
    'KAFKA_BOOTSTRAP_SERVERS',
    'kafka:9092'
)
