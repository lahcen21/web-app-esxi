# ESXi Web Inventory Manager

## Description du Projet

`web-app-esxi` est une application web conçue pour visualiser et gérer les inventaires de plusieurs serveurs VMware ESXi. Elle permet aux utilisateurs de se connecter, d'enregistrer leurs hôtes ESXi, et d'interagir avec les machines virtuelles (démarrer, arrêter, supprimer, etc.) via une interface web simple et réactive.

L'application est construite sur une architecture microservices moderne, garantissant la séparation des responsabilités, la scalabilité et la facilité de maintenance.

## Architecture Microservices

La solution est décomposée en plusieurs services indépendants, orchestrés par Docker Compose :

1.  **`api-gateway` (Nginx)**: Le point d'entrée unique de l'application. Il reçoit toutes les requêtes et les redirige vers le service approprié en fonction de l'URL.
2.  **`frontend-service` (Flask & JavaScript)**: Sert l'interface utilisateur (pages HTML, CSS, JS). C'est une application "client-lourd" qui communique avec les services backend via des appels API.
3.  **`auth-service` (Flask)**: Gère l'authentification des utilisateurs, la création des comptes, et la génération/validation des jetons de sécurité (JWT).
4.  **`esxi-service` (Flask & pyVmomi)**: Le cœur de l'application. Il gère la logique métier pour interagir avec les serveurs ESXi, récupérer les inventaires, et exécuter des actions sur les VMs.
5.  **`db` (MySQL)**: La base de données relationnelle qui stocke les informations des utilisateurs et des hôtes ESXi enregistrés.

  <!-- Vous pouvez créer un diagramme et héberger l'image -->

## Technologies Utilisées

*   **Backend**: Python, Flask
*   **Frontend**: HTML, JavaScript, Tailwind CSS
*   **Base de Données**: MySQL
*   **Conteneurisation & Orchestration**: Docker, Docker Compose
*   **Passerelle API**: Nginx
*   **Interaction VMware**: pyVmomi
*   **Authentification**: Flask-JWT-Extended (avec cookies)
*   **Chiffrement**: Cryptography (pour les mots de passe ESXi)
*   **Serveur WSGI**: Gunicorn

## Comment Exécuter la Solution

Suivez ces étapes pour lancer l'application sur votre machine locale.

### Prérequis

*   Docker et Docker Compose doivent être installés.

### 1. Configuration des Secrets

Avant de lancer l'application, vous devez configurer vos secrets dans le fichier `docker-compose.yml`. Remplacez les valeurs par défaut :

*   `MYSQL_PASSWORD`: Le mot de passe pour l'utilisateur de la base de données.
*   `MYSQL_ROOT_PASSWORD`: Le mot de passe root de la base de données.
*   `JWT_SECRET_KEY`: Une longue chaîne de caractères aléatoire pour sécuriser les sessions.
(CMD pour generee le key : docker compose run --rm esxi-service flask generate-key) ou python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
*   `FERNET_KEY`: La clé de chiffrement pour les mots de passe ESXi.

**Important**: Le mot de passe `MYSQL_PASSWORD` doit être encodé pour l'URL dans les sections `auth-service` et `esxi-service` du `docker-compose.yml` si il contient des caractères spéciaux (ex: `@` devient `%40`, `!` devient `%21`).

### 2. Initialisation de la Base de Données

Ces commandes ne doivent être exécutées qu'une seule fois, lors de la première installation.

1.  **Démarrez le service de base de données :**
    ```bash
    docker compose up -d db
    ```
    Attendez quelques secondes que le conteneur soit prêt.

2.  **Créez les tables et les utilisateurs par défaut :**
    ```bash
    docker compose run --rm auth-service flask create-db
    docker compose run --rm auth-service flask seed-db
    docker compose run --rm esxi-service flask create-db
    ```

### 3. Démarrage de l'Application

Une fois la base de données initialisée, vous pouvez démarrer l'ensemble des services.

```bash
docker compose up --build
```

L'application sera accessible à l'adresse http://localhost:5000.

Pour arrêter l'application, appuyez sur `CTRL+C` dans le terminal, puis exécutez :
```bash
docker compose down
```

## Identifiants par Défaut

Deux utilisateurs sont créés par défaut par la commande `seed-db` :

*   **Administrateur**
    *   **Utilisateur :** `admin`
    *   **Mot de passe :** `admin2025`
*   **Utilisateur Standard**
    *   **Utilisateur :** `lahcen`
    *   **Mot de passe :** `lahcen2025`