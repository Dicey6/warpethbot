#!/bin/bash
set -e
redis-server --daemonize yes --dir .data/redis --port 6379 --bind 127.0.0.1 --save "" --appendonly no
exec python -u main.py
