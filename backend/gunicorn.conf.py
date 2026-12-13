"""Gunicorn settings for production. Start with: gunicorn -c gunicorn.conf.py run:app"""
import os

bind = f"0.0.0.0:{os.environ.get('PORT', '10000')}"
workers = int(os.environ.get("WEB_CONCURRENCY", "2"))
threads = int(os.environ.get("GUNICORN_THREADS", "4"))
worker_class = "gthread"
# AI analysis calls can be slow, so allow longer than the default 30s.
timeout = int(os.environ.get("GUNICORN_TIMEOUT", "120"))
graceful_timeout = 30
keepalive = 5
max_requests = 1000
max_requests_jitter = 100
accesslog = "-"
errorlog = "-"
loglevel = os.environ.get("LOG_LEVEL", "info").lower()
# Access logs record method, path and status only. Request bodies are never logged.
access_log_format = '%(h)s "%(m)s %(U)s" %(s)s %(L)ss'
