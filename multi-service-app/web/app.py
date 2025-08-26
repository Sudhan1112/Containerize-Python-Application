from flask import Flask, jsonify, request
import os
import redis
import psycopg2
from datetime import datetime
import json

app = Flask(__name__)

# Configuration
REDIS_HOST = os.getenv('REDIS_HOST', 'localhost')
REDIS_PORT = int(os.getenv('REDIS_PORT', 6379))
DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_NAME = os.getenv('DB_NAME', 'postgres')
DB_USER = os.getenv('DB_USER', 'postgres')
DB_PASSWORD = os.getenv('DB_PASSWORD', 'password')

# Initialize Redis connection
try:
    redis_client = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
except:
    redis_client = None

def get_db_connection():
    """Get database connection"""
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            database=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD
        )
        return conn
    except Exception as e:
        print(f"Database connection error: {e}")
        return None

@app.route('/')
def home():
    return jsonify({
        'message': 'Welcome to Containerized Python Application!',
        'timestamp': datetime.now().isoformat(),
        'status': 'running',
        'services': ['web', 'worker', 'redis', 'postgresql']
    })

@app.route('/health')
def health():
    status = {
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'services': {
            'redis': 'unknown',
            'database': 'unknown'
        }
    }
    
    # Check Redis connection
    if redis_client:
        try:
            redis_client.ping()
            status['services']['redis'] = 'connected'
        except:
            status['services']['redis'] = 'disconnected'
    
    # Check Database connection
    try:
        conn = get_db_connection()
        if conn:
            conn.close()
            status['services']['database'] = 'connected'
        else:
            status['services']['database'] = 'disconnected'
    except:
        status['services']['database'] = 'disconnected'
    
    return jsonify(status)

@app.route('/cache/<key>')
def get_cache(key):
    if not redis_client:
        return jsonify({'error': 'Redis not available'}), 500
    
    try:
        value = redis_client.get(key)
        if value:
            return jsonify({'key': key, 'value': value})
        else:
            return jsonify({'key': key, 'value': None, 'message': 'Key not found'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/cache/<key>/<value>')
def set_cache(key, value):
    if not redis_client:
        return jsonify({'error': 'Redis not available'}), 500
    
    try:
        redis_client.set(key, value)
        return jsonify({'key': key, 'value': value, 'message': 'Cached successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/tasks', methods=['POST'])
def create_task():
    """Create a new background task"""
    data = request.get_json()
    if not data or 'type' not in data:
        return jsonify({'error': 'Task type is required'}), 400
    
    task_type = data['type']
    task_data = data.get('data', {})
    
    # Add task to database
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Database not available'}), 500
    
    try:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO tasks (task_type, data) 
            VALUES (%s, %s) 
            RETURNING id
        """, (task_type, json.dumps(task_data)))
        task_id = cursor.fetchone()[0]
        conn.commit()
        
        # Add to Redis queue
        if redis_client:
            queue_data = {
                'id': task_id,
                'type': task_type,
                'data': task_data
            }
            redis_client.lpush('task_queue', json.dumps(queue_data))
        
        return jsonify({
            'task_id': task_id,
            'type': task_type,
            'status': 'queued',
            'message': 'Task created successfully'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()

@app.route('/tasks/<int:task_id>', methods=['GET'])
def get_task(task_id):
    """Get task status and result"""
    # First check Redis for cached result
    if redis_client:
        cached_result = redis_client.get(f"task_result:{task_id}")
        if cached_result:
            return jsonify(json.loads(cached_result))
    
    # Check database for task status
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Database not available'}), 500
    
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, task_type, status, data, created_at, completed_at 
            FROM tasks 
            WHERE id = %s
        """, (task_id,))
        task = cursor.fetchone()
        
        if not task:
            return jsonify({'error': 'Task not found'}), 404
        
        return jsonify({
            'task_id': task[0],
            'type': task[1],
            'status': task[2],
            'data': json.loads(task[3]) if task[3] else None,
            'created_at': task[4].isoformat() if task[4] else None,
            'completed_at': task[5].isoformat() if task[5] else None
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()

@app.route('/tasks', methods=['GET'])
def list_tasks():
    """List all tasks"""
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Database not available'}), 500
    
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, task_type, status, created_at, completed_at 
            FROM tasks 
            ORDER BY created_at DESC 
            LIMIT 50
        """)
        tasks = cursor.fetchall()
        
        task_list = []
        for task in tasks:
            task_list.append({
                'task_id': task[0],
                'type': task[1],
                'status': task[2],
                'created_at': task[3].isoformat() if task[3] else None,
                'completed_at': task[4].isoformat() if task[4] else None
            })
        
        return jsonify({'tasks': task_list})
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
