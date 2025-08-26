import time
import os
import redis
import psycopg2
from datetime import datetime
import json
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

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
    logger.info("Connected to Redis")
except Exception as e:
    logger.error(f"Failed to connect to Redis: {e}")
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
        logger.error(f"Failed to connect to database: {e}")
        return None

def create_tables():
    """Create necessary tables if they don't exist"""
    conn = get_db_connection()
    if not conn:
        return
    
    try:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id SERIAL PRIMARY KEY,
                task_type VARCHAR(50) NOT NULL,
                status VARCHAR(20) DEFAULT 'pending',
                data JSONB,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP
            )
        """)
        conn.commit()
        logger.info("Database tables created/verified")
    except Exception as e:
        logger.error(f"Error creating tables: {e}")
    finally:
        conn.close()

def process_task(task_data):
    """Process a background task"""
    task_type = task_data.get('type')
    task_id = task_data.get('id')
    
    logger.info(f"Processing task {task_id} of type {task_type}")
    
    # Simulate some work
    time.sleep(2)
    
    # Update task status in database
    conn = get_db_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE tasks 
                SET status = 'completed', completed_at = CURRENT_TIMESTAMP 
                WHERE id = %s
            """, (task_id,))
            conn.commit()
            logger.info(f"Task {task_id} completed")
        except Exception as e:
            logger.error(f"Error updating task {task_id}: {e}")
        finally:
            conn.close()
    
    # Store result in Redis
    if redis_client:
        try:
            result = {
                'task_id': task_id,
                'status': 'completed',
                'completed_at': datetime.now().isoformat(),
                'result': f"Task {task_type} processed successfully"
            }
            redis_client.setex(f"task_result:{task_id}", 3600, json.dumps(result))
            logger.info(f"Task result cached for {task_id}")
        except Exception as e:
            logger.error(f"Error caching task result: {e}")

def add_task_to_queue(task_type, data=None):
    """Add a new task to the queue"""
    conn = get_db_connection()
    if not conn:
        return None
    
    try:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO tasks (task_type, data) 
            VALUES (%s, %s) 
            RETURNING id
        """, (task_type, json.dumps(data) if data else None))
        task_id = cursor.fetchone()[0]
        conn.commit()
        
        # Add to Redis queue
        if redis_client:
            task_data = {
                'id': task_id,
                'type': task_type,
                'data': data
            }
            redis_client.lpush('task_queue', json.dumps(task_data))
            logger.info(f"Task {task_id} added to queue")
        
        return task_id
    except Exception as e:
        logger.error(f"Error adding task to queue: {e}")
        return None
    finally:
        conn.close()

def worker_loop():
    """Main worker loop"""
    logger.info("Worker started")
    
    while True:
        try:
            # Check for tasks in Redis queue
            if redis_client:
                task_json = redis_client.brpop('task_queue', timeout=5)
                if task_json:
                    task_data = json.loads(task_json[1])
                    process_task(task_data)
                else:
                    logger.debug("No tasks in queue, waiting...")
            else:
                logger.warning("Redis not available, sleeping...")
                time.sleep(10)
                
        except Exception as e:
            logger.error(f"Error in worker loop: {e}")
            time.sleep(5)

if __name__ == '__main__':
    # Create tables on startup
    create_tables()
    
    # Start the worker
    worker_loop()
