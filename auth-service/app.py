import os
from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import create_access_token, JWTManager, set_access_cookies, unset_jwt_cookies
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

# --- CONFIGURATION ---
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config["JWT_SECRET_KEY"] = os.environ.get('JWT_SECRET_KEY')
app.config["JWT_TOKEN_LOCATION"] = ["cookies"]
app.config["JWT_COOKIE_CSRF_PROTECT"] = True

db = SQLAlchemy(app)
jwt = JWTManager(app)

# --- MODÈLE DE DONNÉES ---
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(80), nullable=False, default='user')

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)



# --- ROUTES ---
@app.route('/login', methods=['POST'])
def login():
    username = request.json.get('username', None)
    password = request.json.get('password', None)

    user = User.query.filter_by(username=username).first()

    if user and user.check_password(password):
        access_token = create_access_token(identity=user.username, additional_claims={'role': user.role})
        response = jsonify(message="Login successful")
        set_access_cookies(response, access_token)
        return response, 200
    
    return jsonify(message="Invalid credentials"), 401

@app.route('/logout', methods=['POST'])
def logout():
    response = jsonify(message="Logout successful")
    unset_jwt_cookies(response)
    return response, 200

@app.route('/status', methods=['GET'])
@jwt_required(optional=True)
def status():
    current_user_identity = get_jwt_identity()
    if current_user_identity:
        claims = get_jwt()
        return jsonify(logged_in=True, username=current_user_identity, role=claims.get('role', 'user')), 200
    else:
        return jsonify(logged_in=False), 200

# Route de santé pour vérifier que le service est en ligne
@app.route('/health')
def health_check():
    return "Auth service is healthy", 200

if __name__ == '__main__':
    # Ce mode n'est utilisé que pour le développement local sans Docker
    app.run(port=5001, debug=True)

# --- COMMANDES CLI ---
@app.cli.command("create-db")
def create_db():
    """Crée les tables de la base de données pour ce service."""
    with app.app_context():
        db.create_all()
        print("Tables pour le service d'authentification créées.")

@app.cli.command("seed-db")
def seed_db():
    """Crée les utilisateurs initiaux."""
    with app.app_context():
        admin_user = User.query.filter_by(username='admin').first()
        if not admin_user:
            admin_user = User(username='admin', role='admin')
            admin_user.set_password('admin2025')
            db.session.add(admin_user)
            print("Utilisateur 'admin' créé.")
        
        lahcen_user = User.query.filter_by(username='lahcen').first()
        if not lahcen_user:
            lahcen_user = User(username='lahcen', role='user')
            lahcen_user.set_password('lahcen2025')
            db.session.add(lahcen_user)
            print("Utilisateur 'lahcen' créé.")
            
        db.session.commit()
        print("Seed de la base de données terminé.")
