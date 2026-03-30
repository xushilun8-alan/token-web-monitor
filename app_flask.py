from flask import Flask, jsonify
import os

app = Flask(__name__)

@app.route('/')
def index():
    return "Hello, Flask!"

@app.route('/api/token')
def token_api():
    return jsonify({"status": "ok", "message": "Token API working"})

if __name__ == '__main__':
    app.run(port=8507, host='127.0.0.1')