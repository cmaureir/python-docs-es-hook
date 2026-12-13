#!/bin/bash
# Production entry point: serve the Flask app with gunicorn.
# config.ini is read relative to the working directory, so run from here.
cd "$(dirname "$0")"
exec gunicorn --workers 2 --bind 0.0.0.0:5000 main:app
