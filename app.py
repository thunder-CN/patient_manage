from flask import Flask, render_template
from config import Config
from views.auth import auth_bp
from views.admin import admin_bp
from views.patient import patient_bp
from models import init_db, get_db
import pymysql
import sys


def create_app():
    """创建Flask应用"""
    app = Flask(__name__,
                template_folder='templates',
                static_folder='static')
    app.config.from_object(Config)
    app.secret_key = Config.SECRET_KEY

    # 注册蓝图
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(patient_bp, url_prefix='/patient')

    # 错误处理
    @app.errorhandler(404)
    def page_not_found(e):
        return render_template('error.html',
                               error='请求的页面不存在',
                               error_code=404), 404

    @app.errorhandler(500)
    def internal_server_error(e):
        return render_template('error.html',
                               error='服务器内部错误',
                               error_code=500), 500

    return app


def check_database_exists():
    """检查数据库是否存在"""
    try:
        # 尝试连接数据库
        conn = get_db()
        cursor = conn.cursor()

        # 尝试查询一个简单的表
        cursor.execute("SHOW TABLES LIKE 'patients'")
        result = cursor.fetchone()

        cursor.close()
        conn.close()

        return result is not None
    except Exception as e:
        print(f"数据库检查失败: {e}")
        return False


if __name__ == '__main__':
    print("=" * 50)
    print("🏥 患者住院管理系统启动中...")
    print("=" * 50)

    # 检查数据库是否存在
    db_exists = check_database_exists()

    if not db_exists:
        print("⚠️  检测到数据库尚未初始化")
        choice = input("是否初始化数据库？(y/N): ").strip().lower()
        if choice == 'y':
            if init_db():
                print("✅ 数据库已初始化")
            else:
                print("❌ 数据库初始化失败，程序将退出")
                sys.exit(1)
        else:
            print("❌ 数据库未初始化，程序将退出")
            print("ℹ️  请重新运行程序并选择 'y' 来初始化数据库")
            sys.exit(1)
    else:
        print("✅ 数据库已存在，跳过初始化")

    print("\n" + "=" * 50)
    print("✅ 系统启动成功！")
    print("📌 访问地址：http://127.0.0.1:5000")
    print("📌 管理员登录：http://127.0.0.1:5000/admin/login")
    print("📌 患者登录：http://127.0.0.1:5000/patient/login")
    print("📌 管理员默认账号：admin / admin123")
    print("=" * 50 + "\n")

    app = create_app()
    app.run(host='0.0.0.0', port=5000, debug=True)