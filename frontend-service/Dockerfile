FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# Gunicorn est un serveur de production WSGI, en utilisant 'application' comme callable WSGI
CMD ["gunicorn", "--bind", "0.0.0.0:5003", "app:application"]
