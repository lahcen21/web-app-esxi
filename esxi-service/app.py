import os
from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from cryptography.fernet import Fernet
from esxi_inventory import collect_esxi_info, manage_vm_power, delete_vm

app = Flask(__name__)

# --- CONFIGURATION ---
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
FERNET_KEY = os.environ.get('FERNET_KEY').encode()

db = SQLAlchemy(app)
fernet = Fernet(FERNET_KEY)

# --- MODÈLE DE DONNÉES ---
class ESXiHost(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    hostname = db.Column(db.String(120), unique=True, nullable=False)
    username = db.Column(db.String(80), nullable=False)
    encrypted_password = db.Column(db.LargeBinary, nullable=False)
    insecure = db.Column(db.Boolean, default=False, nullable=False)

# --- ROUTES ---
@app.route('/hosts', methods=['GET'])
def get_hosts():
    hosts = ESXiHost.query.all()
    return jsonify([{
        'id': host.id, 'name': host.name, 'hostname': host.hostname, 'username': host.username
    } for host in hosts])

@app.route('/hosts', methods=['POST'])
def add_host():
    data = request.json
    if not all(k in data for k in ['name', 'hostname', 'username', 'password']):
        return jsonify(message="Missing required fields"), 400
    
    encrypted_password = fernet.encrypt(data['password'].encode())
    new_host = ESXiHost(
        name=data['name'],
        hostname=data['hostname'],
        username=data['username'],
        encrypted_password=encrypted_password,
        insecure=data.get('insecure', False)
    )
    db.session.add(new_host)
    db.session.commit()
    return jsonify(id=new_host.id, name=new_host.name), 201

@app.route('/hosts/<int:host_id>', methods=['DELETE'])
def delete_host_by_id(host_id):
    host = ESXiHost.query.get_or_404(host_id)
    db.session.delete(host)
    db.session.commit()
    return jsonify(message=f"Host {host.name} deleted"), 200

@app.route('/hosts/<int:host_id>/inventory', methods=['GET'])
def get_inventory(host_id):
    host = ESXiHost.query.get_or_404(host_id)
    try:
        password = fernet.decrypt(host.encrypted_password).decode()
    except Exception:
        return jsonify(message="Cannot decrypt host password"), 500

    inventory = collect_esxi_info(host.hostname, host.username, password, host.insecure)
    if inventory:
        return jsonify(inventory)
    return jsonify(message="Failed to collect inventory"), 500

@app.route('/hosts/<int:host_id>/vms/manage', methods=['POST'])
def manage_vm_route(host_id):
    host = ESXiHost.query.get_or_404(host_id)
    data = request.json
    vm_moid = data.get('vm_moid')
    action = data.get('action')

    try:
        password = fernet.decrypt(host.encrypted_password).decode()
    except Exception:
        return jsonify(message="Cannot decrypt host password"), 500

    if action in ['powerOn', 'powerOff', 'suspend', 'reset']:
        result = manage_vm_power(host.hostname, host.username, password, vm_moid, action, host.insecure)
    elif action == 'delete':
        result = delete_vm(host.hostname, host.username, password, vm_moid, host.insecure)
    else:
        return jsonify(message="Invalid action"), 400

    return jsonify(result), 200 if result.get('success') else 500

if __name__ == '__main__':
    app.run(port=5002, debug=True)

# --- COMMANDES CLI ---
@app.cli.command("create-db")
def create_db():
    """Crée les tables de la base de données pour ce service."""
    with app.app_context():
        db.create_all()
        print("Tables pour le service ESXi créées.")
