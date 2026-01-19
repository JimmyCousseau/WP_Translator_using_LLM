# Traducteur WordPress - Installation Docker

## 📋 Prérequis

- Docker
- Docker Compose
- (Optionnel) NVIDIA Docker pour GPU

## 📁 Structure des fichiers

```
.
├── Dockerfile
├── docker compose.yml
├── docker compose.gpu.yml (optionnel)
├── requirements.txt
├── translator.py
└── README.md
```

## 🚀 Installation et démarrage

```bash
# Construire et lancer
docker compose up -d

# Voir les logs
docker compose logs -f
```

Pour l'usage avec le GPU (plus rapide), décommentez l'option deploy dans le docker-compose.yml


## Utilisation

Le service sera accessible sur `http://localhost:5000`

### Vérifier le statut

```bash
curl http://localhost:5000/health
```

### Traduire du contenu WordPress

```bash
curl -X POST http://localhost:5000/translate \
  -H "Content-Type: application/json" \
  -d '{
    "content": "<!-- wp:paragraph --> <p>Al editar un bloque, en «Avanzado» y luego en «Clases CSS adicionales», es posible usar:</p> <!-- /wp:paragraph -->",
    "source_lang": "es",
    "target_lang": "fr"
  }'
```

### Langues supportées

- `en` : Anglais
- `es` : Espagnol
- `fr` : Français

## 🛠️ Commandes utiles

```bash
# Arrêter le service
docker compose down

# Redémarrer
docker compose restart

# Voir les logs en temps réel
docker compose logs -f translator

# Reconstruire après modification
docker compose up -d --build

# Nettoyer les volumes (supprime le cache des modèles)
docker compose down -v
```

## Cache des modèles

Les modèles sont téléchargés au premier démarrage et mis en cache dans un volume Docker.
- Premier démarrage : ~5-10 minutes (téléchargement des modèles)
- Démarrages suivants : ~1-2 minutes (modèles en cache)

## Configuration

Modifier les limites mémoire dans `docker compose.yml` :
```yaml
mem_limit: 8g  # Augmenter si nécessaire
```

## Dépannage

### Le service ne démarre pas
```bash
# Vérifier les logs
docker compose logs translator

# Vérifier la mémoire disponible
docker stats
```

### Modèles trop lents à charger
- Augmenter la `mem_limit` dans docker compose.yml
- Utiliser la version GPU si disponible

### Erreur de mémoire
- Réduire le nombre de modèles préchargés dans `translator.py`
- Augmenter `mem_limit` à 12g ou 16g
