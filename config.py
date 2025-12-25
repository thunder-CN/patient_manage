import os


class Config:
    # 基本配置
    SECRET_KEY = 'hospital_secret_key_2025_dev'

    # 数据库配置
    DB_CONFIG = {
        'host': 'localhost',
        'user': 'root',
        'password': '123456789Lt@',
        'database': '医院管理',
        'charset': 'utf8mb4',
        'port': 3306
    }

    # 管理员配置
    ADMIN_PASSWORD = os.getenv('ADMIN_PASSWORD', 'admin123')

    # 应用配置
    DEBUG = True

    # 分页配置
    PATIENTS_PER_PAGE = 10

    # 文件上传配置
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB
    UPLOAD_FOLDER = 'static/uploads'