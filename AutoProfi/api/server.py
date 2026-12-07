from flask import Flask, jsonify, request
from services import data_service as ds
from db.database import fetch_all

app=Flask(__name__)

@app.get('/api/health')
def health():
    from db.database import check_connection
    return jsonify({'status':'ok','database':check_connection()['database']})

@app.get('/api/<kind>')
def list_api(kind):
    try:return jsonify(ds.list_records(kind,request.args.get('search','')))
    except Exception as e:return jsonify({'error':str(e)}),400

@app.post('/api/<kind>')
def create_api(kind):
    try:
        if kind=='orders': return jsonify({'id':ds.save_order(request.get_json(force=True))}),201
        return jsonify({'result':ds.save_record(kind,request.get_json(force=True))}),201
    except Exception as e:return jsonify({'error':str(e)}),400

@app.put('/api/<kind>/<int:record_id>')
def update_api(kind,record_id):
    try:
        if kind=='orders': ds.save_order(request.get_json(force=True),record_id)
        else: ds.save_record(kind,request.get_json(force=True),record_id)
        return jsonify({'updated':True})
    except Exception as e:return jsonify({'error':str(e)}),400

@app.delete('/api/<kind>/<int:record_id>')
def delete_api(kind,record_id):
    try:ds.delete_record(kind,record_id);return jsonify({'deleted':True})
    except Exception as e:return jsonify({'error':str(e)}),400

@app.get('/api/lookups')
def lookups(): return jsonify(ds.lookups())

if __name__=='__main__':
    from config import DB_CONFIG
    import os
    app.run(host=os.getenv('API_HOST','127.0.0.1'),port=int(os.getenv('API_PORT','5000')),debug=False)
