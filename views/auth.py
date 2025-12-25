from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from models import get_db, hash_password, verify_password, get_patient_basic
import pymysql

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/')
def index():
    """登录首页"""
    # 清除可能存在的旧消息
    from flask import get_flashed_messages
    get_flashed_messages()  # 这会清除所有Flash消息
    return render_template('login.html', page_type='home')


@auth_bp.route('/patient-login', methods=['GET', 'POST'])
def patient_login():
    """患者登录"""
    # 清除旧消息
    from flask import get_flashed_messages
    get_flashed_messages()

    if request.method == 'POST':
        patient_id = request.form.get('patient_id', '').strip()
        password = request.form.get('password', '').strip()

        if not patient_id or not password:
            flash('请输入病号和密码', 'danger')
            return render_template('login.html', page_type='patient')

        try:
            conn = get_db()
            cursor = conn.cursor(pymysql.cursors.DictCursor)

            # 查询患者信息
            cursor.execute("SELECT * FROM patients WHERE patient_id = %s", (patient_id,))
            patient = cursor.fetchone()
            cursor.close()
            conn.close()

            if not patient:
                flash('病号不存在', 'danger')
                return render_template('login.html', page_type='patient')

            # 验证密码（数据库中存储的是哈希后的密码）
            if verify_password(password, patient['password']):
                # 设置会话
                session['patient_id'] = patient['patient_id']
                session['patient_name'] = patient['name']
                session['is_patient'] = True
                session['is_admin'] = False

                # 使用不同的消息机制，避免Flash消息污染
                session['login_message'] = f'欢迎回来，{patient["name"]}！'
                return redirect(url_for('patient.dashboard'))
            else:
                flash('密码错误', 'danger')
                return render_template('login.html', page_type='patient')

        except Exception as e:
            flash(f'登录失败：{str(e)}', 'danger')
            return render_template('login.html', page_type='patient')

    # GET请求显示登录表单
    return render_template('login.html', page_type='patient')


@auth_bp.route('/admin-login', methods=['GET', 'POST'])
def admin_login():
    """管理员登录"""
    # 清除旧消息
    from flask import get_flashed_messages
    get_flashed_messages()

    if request.method == 'POST':
        password = request.form.get('password', '').strip()

        if not password:
            flash('请输入密码', 'danger')
            return render_template('login.html', page_type='admin')

        # 管理员密码验证（固定密码，也可以从数据库读取）
        ADMIN_PASSWORD = 'admin123'  # 与config.py中的一致

        if password == ADMIN_PASSWORD:
            # 设置管理员会话
            session['is_admin'] = True
            session['is_patient'] = False
            session['admin_name'] = '管理员'

            # 使用session传递消息，避免Flash消息
            session['login_success'] = True
            return redirect(url_for('admin.dashboard'))
        else:
            flash('管理员密码错误', 'danger')
            return render_template('login.html', page_type='admin')

    # GET请求显示登录表单
    return render_template('login.html', page_type='admin')


@auth_bp.route('/logout')
def logout():
    """退出登录"""
    # 清除所有会话数据
    session.clear()
    # 使用session传递退出消息
    session['logout_message'] = True
    return redirect(url_for('auth.index'))


# 辅助函数：检查用户是否已登录
def login_required(func):
    """登录检查装饰器"""

    def wrapper(*args, **kwargs):
        if not session.get('is_patient') and not session.get('is_admin'):
            # 清除旧消息
            from flask import get_flashed_messages
            get_flashed_messages()
            flash('请先登录', 'warning')
            return redirect(url_for('auth.index'))
        return func(*args, **kwargs)

    wrapper.__name__ = func.__name__
    return wrapper