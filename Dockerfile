# Dockerfile
FROM python:3.14-slim

WORKDIR /app

# Installer les dépendances système
RUN apt-get update && apt-get install -y \
  build-essential \
  && rm -rf /var/lib/apt/lists/*

# Copier le fichier requirements
COPY requirements.txt .

# Installer les dépendances Python
RUN pip install --upgrade pip \
  && pip install --prefer-binary -r requirements.txt

# Copier le code
COPY translator.py .

# Variables d'environnement
ENV HF_HOME=/app/models
ENV PYTHONUNBUFFERED=1

# Volume pour le cache des modèles
VOLUME ["/app/models"]

# Exposer le port
EXPOSE 5000

# Lancer l'application
CMD ["python", "translator.py"]
