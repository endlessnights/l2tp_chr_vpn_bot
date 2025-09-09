#!/bin/bash

python manage.py makemigrations chrvpnbot
python manage.py migrate
python manage.py runserver 0.0.0.0:8000 &
python manage.py bot