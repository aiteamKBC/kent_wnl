import os
import sys
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / 'backend'))
os.environ.update(DJANGO_SETTINGS_MODULE='config.settings.dev', DATABASE_URL='sqlite:///:memory:', SUPABASE_STORAGE_ENABLED='False', DB_POOL_ENABLED='False', DB_TRANSACTION_POOLER='False', Q_SYNC='False', LOCAL_PREVIEW_ADMIN='False')
import django
from django.conf import settings
settings.DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': ':memory:'}}
settings.EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'
settings.STORAGES = {name: {'BACKEND': 'django.core.files.storage.FileSystemStorage'} for name in ('default', 'private', 'models')}
settings.STORAGES['staticfiles'] = {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}
settings.PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']
with tempfile.TemporaryDirectory(prefix='kent-dashboard-audit-') as media:
    settings.MEDIA_ROOT = media
    django.setup()
    from django.test.utils import get_runner
    runner = get_runner(settings)(verbosity=2, interactive=False)
    failures = runner.run_tests(sys.argv[1:] or ['apps.core', 'apps.catalog'])
    raise SystemExit(bool(failures))
