"""
WSGI config for config project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/6.1/howto/deployment/wsgi/
"""

import logging
import os
import tempfile

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

application = get_wsgi_application()


def _ensure_migrations_on_render():
    """Apply pending migrations once on Render if build/start commands skipped them."""
    if not os.environ.get('RENDER'):
        return

    logger = logging.getLogger('django.server')
    lock_file = None
    try:
        try:
            import fcntl
            lock_path = os.path.join(tempfile.gettempdir(), 'doctorfinder_migrate.lock')
            lock_file = open(lock_path, 'w')
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
        except ImportError:
            pass

        from django.core.management import call_command
        from django.db import connections
        from django.db.migrations.executor import MigrationExecutor

        connection = connections['default']
        executor = MigrationExecutor(connection)
        targets = executor.loader.graph.leaf_nodes()
        if executor.migration_plan(targets):
            logger.info('Pending migrations detected on Render; running migrate --noinput.')
            call_command('migrate', '--noinput', verbosity=1)
            logger.info('Migrations completed successfully.')
    except Exception:
        logger.exception('Automatic migration check on Render failed.')
    finally:
        if lock_file is not None:
            try:
                import fcntl
                fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)
            except Exception:
                pass
            lock_file.close()


_ensure_migrations_on_render()
