from flask import Flask, render_template

app = Flask(__name__)

# Définir explicitement l'application WSGI pour Gunicorn
application = app

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login')
def login():
    return render_template('login.html')

@app.route('/esxi/<int:host_id>')
def esxi_details(host_id):
    return render_template('esxi_details.html', host_id=host_id)

if __name__ == '__main__':
    app.run(port=5003, debug=True)
