import os
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass
DB_CONFIG = {
    'host': os.getenv('DB_HOST', '127.0.0.1'),
    'port': int(os.getenv('DB_PORT', '5432')),
    'user': os.getenv('DB_USER', 'postgres'),
    'password': os.getenv('DB_PASSWORD', ''),
    'dbname': os.getenv('DB_NAME', 'auto_service'),
}
APP_TITLE = 'АвтоПрофи — управление автосервисом'
