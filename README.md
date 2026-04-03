# FaceLock - Authentification Faciale pour Windows

## Description
FaceLock est une application Python de verrouillage/déverrouillage de session Windows par reconnaissance faciale basée sur le deep learning.

## Installation

1. Créer un environnement virtuel Python:
```bash
python -m venv venv
```

2. Activer l'environnement virtuel:
- Windows: `venv\Scripts\activate`

3. Installer les dépendances:
```bash
pip install -r requirements.txt
```

## Utilisation

1. Lancer l'application:
```bash
python main.py
```

2. Fonctionnalités:
- **Ajouter un utilisateur**: Cliquez sur "Ajouter Utilisateur", entrez un nom, et positionnez-vous devant la caméra
- **Démarrer la surveillance**: Active la reconnaissance faciale en temps réel
- **Verrouiller maintenant**: Verrouille immédiatement la session Windows
- **Ouvrir un dossier**: Ouvre une boîte de dialogue pour sélectionner un dossier à ouvrir

## Configuration

- **Seuil de reconnaissance**: Ajustez la sensibilité de la reconnaissance (0.3 = très permissif, 0.9 = très strict)
- **Verrouillage après**: Temps d'inactivité avant le verrouillage automatique

## Confidentialité

Ce projet respecte les principes de "Privacy by Design":
- Les images originales ne sont pas stockées
- Seuls les embeddings (vecteurs mathématiques) sont conservés
- Tout le traitement est effectué localement

## Structure du projet

- `camera_handler.py` - Gestion de la capture vidéo
- `face_detector.py` - Détection de visage avec MediaPipe
- `face_encoder.py` - Extraction des caractéristiques faciales (ArcFace)
- `face_authenticator.py` - Authentification et comparaison
- `system_controller.py` - Contrôle du système Windows
- `database.py` - Stockage des utilisateurs (SQLite)
- `main.py` - Interface graphique