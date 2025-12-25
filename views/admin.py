from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from datetime import datetime, date, timedelta
from models import get_db, hash_password, verify_password, get_patient_basic
# 移除可能访问费用表的函数
# from models import calculate_bed_fee, get_total_fee, generate_patient_id, get_available_bed
from models import generate_patient_id, get_available_bed
import pymysql

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

# 在 views/admin.py 中添加 safe_calculate_bed_fee 函数
def safe_calculate_bed_fee(patient_data):
    """安全计算床位费"""
    try:
        if not patient_data or not patient_data.get('admission_date'):
            return 0.0

        # 获取入院日期
        admission_date = patient_data['admission_date']
        if isinstance(admission_date, str):
            admission_date = datetime.strptime(admission_date, '%Y-%m-%d').date()

        # 计算住院天数
        today = date.today()
        days_in_hospital = (today - admission_date).days + 1
        if days_in_hospital < 1:
            days_in_hospital = 1

        # 获取床位费率
        bed_id = patient_data.get('bed_id')
        daily_rate = 100.0  # 默认费率

        if bed_id:
            try:
                conn = get_db()
                cursor = conn.cursor(pymysql.cursors.DictCursor)
                cursor.execute("SELECT daily_rate FROM beds WHERE bed_id = %s", (bed_id,))
                bed = cursor.fetchone()
                cursor.close()
                conn.close()

                if bed and bed['daily_rate']:
                    daily_rate = float(bed['daily_rate'])
            except Exception as e:
                print(f"获取床位费率错误: {e}")

        return daily_rate * days_in_hospital

    except Exception as e:
        print(f"计算床位费错误: {e}")
        return 100.0  # 默认费用
def admin_required(func):
    """管理员权限装饰器 - 清理登录消息"""

    def wrapper(*args, **kwargs):
        # 清除登录相关的Flash消息
        from flask import get_flashed_messages
        flashed_messages = get_flashed_messages()

        # 检查是否有管理员登录成功的session标记
        if session.get('login_success'):
            # 显示登录成功消息（使用不同的方式，比如在页面加载时显示）
            session.pop('login_success', None)
            # 可以在这里设置一个标记，让页面JS显示消息

        if not session.get('is_admin'):
            # 清除所有消息，只显示登录提示
            flash('请先以管理员身份登录', 'danger')
            return redirect(url_for('auth.admin_login'))
        return func(*args, **kwargs)

    wrapper.__name__ = func.__name__
    return wrapper


@admin_bp.route('/patients')
@admin_required
def patient_list():
    """患者列表 - 修复统计数据显示问题"""
    search = request.args.get('search', '')
    status = request.args.get('status', '')
    department = request.args.get('department', '')

    conn = get_db()
    cursor = conn.cursor(pymysql.cursors.DictCursor)

    # 构建查询条件
    conditions = []
    params = []

    if search:
        conditions.append("(name LIKE %s OR patient_id LIKE %s OR phone LIKE %s)")
        params.extend([f'%{search}%', f'%{search}%', f'%{search}%'])

    if status:
        conditions.append("status = %s")
        params.append(status)

    if department:
        conditions.append("department = %s")
        params.append(department)

    where_clause = " AND ".join(conditions) if conditions else "1=1"
    sql = f"SELECT * FROM patients WHERE {where_clause} ORDER BY admission_date DESC"

    cursor.execute(sql, params)
    patients = cursor.fetchall()

    # 计算统计信息 - 关键修复点！
    total_patients = len(patients)  # 患者总数

    # 统计住院和出院患者数量
    inpatient_count = 0
    discharged_count = 0

    for patient in patients:
        if patient['status'] == '住院':
            inpatient_count += 1
        elif patient['status'] == '已出院':
            discharged_count += 1

    cursor.close()
    conn.close()

    return render_template('admin/patient_list.html',
                           patients=patients,
                           search=search,
                           status=status,
                           department=department,
                           # 添加统计信息
                           total_patients=total_patients,
                           inpatient_count=inpatient_count,
                           discharged_count=discharged_count)


@admin_bp.route('/patient/<pid>')
@admin_required
def patient_detail(pid):
    """患者详情 - 修复费用显示"""
    # 直接查询患者信息，不使用可能出错的函数
    conn = get_db()
    cursor = conn.cursor(pymysql.cursors.DictCursor)

    cursor.execute("SELECT * FROM patients WHERE patient_id = %s", (pid,))
    patient = cursor.fetchone()

    if not patient:
        cursor.close()
        conn.close()
        flash('患者不存在', 'danger')
        return redirect(url_for('admin.patient_list'))

    # 手动计算费用，创建符合模板期望的字典
    try:
        # 计算床位费
        bed_fee = 0
        days_in_hospital = 0

        if patient.get('admission_date'):
            admission_date = patient['admission_date']
            if isinstance(admission_date, str):
                admission_date = datetime.strptime(admission_date, '%Y-%m-%d').date()

            days_in_hospital = (date.today() - admission_date).days + 1
            if days_in_hospital < 1:
                days_in_hospital = 1

            bed_fee = 100.0 * days_in_hospital  # 固定费率

        # 药品费
        medication_fee = float(patient.get('medication_fee', 0) or 0)

        # 总费用
        total_fee = bed_fee + medication_fee

        # 创建费用字典（符合模板期望的结构）
        fee_dict = {
            'bed_fee': bed_fee,
            'medication_fee': medication_fee,
            'other_fee': 0.0,
            'total': total_fee,
            '住院天数': days_in_hospital
        }

    except Exception as e:
        print(f"计算费用出错: {e}")
        # 出错时使用默认值
        fee_dict = {
            'bed_fee': 0,
            'medication_fee': 0,
            'other_fee': 0,
            'total': 0,
            '住院天数': 0
        }

    cursor.close()
    conn.close()

    return render_template('admin/patient_detail.html',
                           patient=patient,
                           fee=fee_dict,  # 传递字典而不是浮点数
                           date=date)


@admin_bp.route('/patient/new', methods=['GET', 'POST'])
@admin_required
def new_patient():
    """新建患者（最简化版）"""
    today = date.today()
    next_week = today + timedelta(days=7)

    if request.method == 'POST':
        try:
            # 只获取指定的必填信息
            patient_id = generate_patient_id()
            name = request.form.get('name')
            id_card = request.form.get('id_card')
            department = request.form.get('department')
            attending_doctor = request.form.get('attending_doctor')
            admission_date = request.form.get('admission_date')
            expected_discharge = request.form.get('expected_discharge')

            # 验证必填字段
            if not all([name, id_card, department, attending_doctor, admission_date, expected_discharge]):
                flash('请填写所有必填字段', 'danger')
                return redirect(url_for('admin.new_patient'))

            # 验证身份证号格式
            if len(id_card) != 18:
                flash('身份证号必须是18位', 'danger')
                return redirect(url_for('admin.new_patient'))

            # 验证日期
            try:
                admission = datetime.strptime(admission_date, '%Y-%m-%d').date()
                expected = datetime.strptime(expected_discharge, '%Y-%m-%d').date()
                if expected <= admission:
                    flash('出院日期必须晚于入院日期', 'danger')
                    return redirect(url_for('admin.new_patient'))
            except:
                flash('日期格式不正确', 'danger')
                return redirect(url_for('admin.new_patient'))

            # 密码为身份证后6位
            password = hash_password(id_card[-6:])

            # 分配床位（自动分配对应科室的床位）
            bed_id = get_available_bed(department)
            department_full_warning = None  # 新增：用于存储床位警告信息

            if not bed_id:
                # 如果所选科室没有空床，尝试分配其他科室床位
                bed_id = get_available_bed()
                if not bed_id:
                    flash('所有床位均已满，无法创建新患者', 'danger')
                    return redirect(url_for('admin.new_patient'))
                else:
                    # 记录床位与科室不匹配的情况，但不立即显示
                    department_full_warning = f'⚠️ 注意：{department}科室床位已满，已分配其他科室床位 {bed_id}'

            conn = get_db()
            cursor = conn.cursor()

            # 插入患者数据
            sql = """
                INSERT INTO patients (
                    patient_id, password, name, id_card,
                    admission_date, expected_discharge, department,
                    attending_doctor, bed_id, status
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, '住院')
            """

            try:
                cursor.execute(sql, (
                    patient_id, password, name, id_card,
                    admission_date, expected_discharge, department,
                    attending_doctor, bed_id
                ))

                conn.commit()

                # 如果创建成功，显示所有成功消息（包括床位警告）
                success_message = f'✅ 患者创建成功！<br>病号：{patient_id}<br>密码：身份证后6位<br>床位：{bed_id}'
                if department_full_warning:
                    success_message = f'{success_message}<br>{department_full_warning}'

                flash(success_message, 'success')
                return redirect(url_for('admin.patient_list'))

            except pymysql.err.IntegrityError as e:
                conn.rollback()
                if 'Duplicate entry' in str(e) and 'id_card' in str(e):
                    flash(f'❌ 创建患者失败：身份证号 {id_card} 已存在，请使用其他身份证号', 'danger')
                elif 'Duplicate entry' in str(e):
                    flash(f'❌ 创建患者失败：数据重复，请检查输入信息', 'danger')
                else:
                    flash(f'❌ 创建患者失败：数据库错误', 'danger')
                return redirect(url_for('admin.new_patient'))

            except Exception as e:
                conn.rollback()
                error_msg = str(e)
                if 'Duplicate entry' in error_msg:
                    flash('❌ 创建患者失败：数据已存在（可能是身份证号或病号重复）', 'danger')
                else:
                    flash(f'❌ 创建患者失败：{error_msg}', 'danger')
                return redirect(url_for('admin.new_patient'))

            finally:
                cursor.close()
                conn.close()

        except Exception as e:
            flash(f'❌ 创建患者失败：{str(e)}', 'danger')
            print(f"创建患者错误: {e}")  # 保留打印用于调试

    # GET请求显示表单
    patient_id_preview = generate_patient_id()
    return render_template('admin/new_patient_simple.html',
                           patient_id_preview=patient_id_preview,
                           today=today.strftime('%Y-%m-%d'),
                           next_week=next_week.strftime('%Y-%m-%d'))


@admin_bp.route('/patient/<pid>/update_fee', methods=['POST'])
@admin_required
def update_medication_fee(pid):
    """更新药品费"""
    try:
        medication_fee = float(request.form.get('medication_fee', 0))

        conn = get_db()
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE patients 
            SET medication_fee = %s 
            WHERE patient_id = %s
        """, (medication_fee, pid))

        conn.commit()
        cursor.close()
        conn.close()

        flash('药品费已更新', 'success')
    except Exception as e:
        flash(f'更新失败：{str(e)}', 'danger')

    # 修改这里：重定向回费用管理页面而不是患者详情页面
    return redirect(url_for('admin.fee_overview'))

# 在 admin.py 中，更新 payment_management 路由为 fee_overview
# 在 admin.py 中，完全替换 fee_overview 函数
@admin_bp.route('/fee_overview')
@admin_required
def fee_overview():
    """费用总览 - 修复查询功能"""
    # 获取查询参数
    search_name = request.args.get('name', '').strip()
    search_pid = request.args.get('patient_id', '').strip()
    department = request.args.get('department', '').strip()

    conn = get_db()
    cursor = conn.cursor(pymysql.cursors.DictCursor)

    # 构建查询条件
    conditions = []
    params = []

    # 注意：这里不使用固定状态限制，允许搜索所有患者
    if search_name:
        conditions.append("p.name LIKE %s")
        params.append(f'%{search_name}%')

    if search_pid:
        conditions.append("p.patient_id LIKE %s")
        params.append(f'%{search_pid}%')

    if department:
        conditions.append("p.department = %s")
        params.append(department)

    # 默认只显示住院患者，但可以通过搜索查找到其他状态的患者
    where_clause = " AND ".join(conditions) if conditions else "1=1"

    # 获取患者费用信息
    sql = f"""
        SELECT p.*, 
               b.daily_rate as bed_rate
        FROM patients p 
        LEFT JOIN beds b ON p.bed_id = b.bed_id
        WHERE {where_clause}
        ORDER BY 
            CASE p.status 
                WHEN '住院' THEN 1
                WHEN '已出院' THEN 2
                ELSE 3
            END,
            p.bed_id
    """

    print(f"DEBUG: 执行SQL: {sql}")
    print(f"DEBUG: 参数: {params}")

    cursor.execute(sql, params)
    rows = cursor.fetchall()

    patients = []
    bed_fee_total = 0.0
    med_fee_total = 0.0

    for row in rows:
        # 只有住院患者才计算床位费
        if row['status'] == '住院':
            bed_fee = safe_calculate_bed_fee(row)
        else:
            bed_fee = 0.0

        # 药品费
        med_fee = float(row['medication_fee']) if row['medication_fee'] is not None else 0.0

        bed_fee_float = float(bed_fee)
        total = bed_fee_float + med_fee

        # 累加总额
        bed_fee_total += bed_fee_float
        med_fee_total += med_fee

        # 计算住院天数（只计算住院患者）
        days = 0
        if row['status'] == '住院' and row.get('admission_date'):
            admission_date = row['admission_date']
            if isinstance(admission_date, str):
                try:
                    admission_date = datetime.strptime(admission_date, '%Y-%m-%d').date()
                except:
                    admission_date = None

            if admission_date:
                today = date.today()
                days = (today - admission_date).days + 1
                if days < 1:
                    days = 1

        patients.append({
            'patient_id': row['patient_id'],
            'name': row['name'],
            'department': row['department'],
            'bed_id': row['bed_id'],
            'status': row['status'],  # 添加状态字段
            'fee': {
                'bed_fee': bed_fee_float,
                'medication_fee': med_fee,
                'total': total
            },
            '住院天数': days
        })

    # 获取所有科室用于下拉选择
    cursor.execute("""
        SELECT DISTINCT department 
        FROM patients 
        WHERE department IS NOT NULL 
        AND department != '' 
        ORDER BY department
    """)
    departments_list = [row['department'] for row in cursor.fetchall()]

    cursor.close()
    conn.close()

    total_fee = bed_fee_total + med_fee_total

    return render_template('admin/fee_overview.html',
                           patients=patients,
                           bed_fee_total=bed_fee_total,
                           med_fee_total=med_fee_total,
                           total_fee=total_fee,
                           departments=departments_list,
                           date=date)


@admin_bp.route('/discharge_requests')
@admin_required
def discharge_requests():
    """出院申请管理"""
    from datetime import date, datetime  # 添加导入

    conn = get_db()
    cursor = conn.cursor(pymysql.cursors.DictCursor)

    # 获取所有待处理的出院申请
    cursor.execute("""
        SELECT dr.*, p.name as patient_name, p.department, p.bed_id,
               p.phone, p.admission_date,
               DATEDIFF(CURDATE(), p.admission_date) + 1 as inpatient_days,
               DATE(dr.created_at) as apply_time
        FROM discharge_requests dr
        JOIN patients p ON dr.patient_id = p.patient_id
        WHERE dr.status = 'pending'
        ORDER BY dr.created_at DESC
    """)

    pending_requests = cursor.fetchall()

    # 获取最近处理的申请
    cursor.execute("""
        SELECT dr.*, p.name as patient_name, p.department,
               CASE dr.status 
                   WHEN 'pending' THEN '待审批'
                   WHEN 'approved' THEN '已批准'
                   WHEN 'rejected' THEN '已拒绝'
                   ELSE dr.status 
               END as status_text
        FROM discharge_requests dr
        JOIN patients p ON dr.patient_id = p.patient_id
        WHERE dr.status != 'pending'
        ORDER BY dr.reviewed_at DESC
        LIMIT 20
    """)

    recent_requests = cursor.fetchall()

    cursor.close()
    conn.close()

    # 计算今日日期
    today = date.today().strftime('%Y-%m-%d')

    return render_template('admin/discharge_requests.html',
                           pending_requests=pending_requests,
                           recent_requests=recent_requests,
                           today=today,
                           date=date)  # 传递 date 到模板


@admin_bp.route('/discharge_request/<int:request_id>/review', methods=['POST'])
@admin_required
def review_discharge_request(request_id):
    """审核出院申请 - 修复版本"""
    try:
        action = request.form.get('action')  # approve 或 reject
        review_notes = request.form.get('review_notes', '').strip()

        if action not in ['approve', 'reject']:
            flash('无效的操作', 'danger')
            return redirect(url_for('admin.discharge_requests'))

        conn = get_db()
        cursor = conn.cursor(pymysql.cursors.DictCursor)

        # 获取申请信息
        cursor.execute("""
            SELECT dr.*, p.patient_id, p.name, p.phone
            FROM discharge_requests dr
            JOIN patients p ON dr.patient_id = p.patient_id
            WHERE dr.id = %s
        """, (request_id,))

        request_info = cursor.fetchone()

        if not request_info:
            flash('申请不存在', 'danger')
            return redirect(url_for('admin.discharge_requests'))

        # 更新申请状态
        new_status = 'approved' if action == 'approve' else 'rejected'
        reviewer_id = session.get('admin_name', '管理员')

        cursor.execute("""
            UPDATE discharge_requests 
            SET status = %s, 
                reviewed_at = NOW(),
                reviewer_id = %s,
                review_notes = %s
            WHERE id = %s
        """, (new_status, reviewer_id, review_notes, request_id))

        # 如果批准，自动办理出院
        if action == 'approve':
            # 调用出院函数
            discharge_patient(request_info['patient_id'])
            flash(f'✅ 已批准患者 {request_info["name"]} 的出院申请，并自动办理出院手续', 'success')
        else:
            # 拒绝时，更新申请表的拒绝信息（不修改患者表）
            flash(f'已拒绝患者 {request_info["name"]} 的出院申请', 'warning')

        conn.commit()
        cursor.close()
        conn.close()

    except Exception as e:
        flash(f'处理申请失败：{str(e)}', 'danger')
        print(f"审核出院申请错误: {e}")

    return redirect(url_for('admin.discharge_requests'))

@admin_bp.route('/')
@admin_required
def dashboard():
    """管理员仪表板 - 合并的数据统计页面"""
    # 检查是否有登录成功消息需要显示
    show_login_success = session.pop('login_success', False)

    conn = get_db()
    cursor = conn.cursor(pymysql.cursors.DictCursor)

    # 统计信息
    cursor.execute("SELECT COUNT(*) as count FROM patients")
    total_patients = cursor.fetchone()['count']

    cursor.execute("SELECT COUNT(*) as count FROM patients WHERE status='住院'")
    inpatients = cursor.fetchone()['count']

    cursor.execute("SELECT COUNT(*) as count FROM beds")
    total_beds = cursor.fetchone()['count']

    cursor.execute("SELECT COUNT(*) as count FROM patients WHERE DATE(admission_date) = CURDATE()")
    today_new = cursor.fetchone()['count']

    # 科室统计
    cursor.execute("""
        SELECT department, COUNT(*) as count 
        FROM patients 
        WHERE status='住院' 
        GROUP BY department
    """)
    department_stats = cursor.fetchall()

    # 床位状态
    cursor.execute("""
        SELECT b.bed_id, b.ward, 
               CASE WHEN p.patient_id IS NOT NULL THEN '占用' ELSE '空床' END as status,
               p.name as patient_name
        FROM beds b
        LEFT JOIN patients p ON b.bed_id = p.bed_id AND p.status = '住院'
        ORDER BY b.bed_id
    """)
    bed_status = cursor.fetchall()

    # 今日入院患者
    cursor.execute("""
        SELECT patient_id, name, department, bed_id
        FROM patients 
        WHERE DATE(admission_date) = CURDATE()
        ORDER BY admission_date DESC
        LIMIT 10
    """)
    today_admissions = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('admin/dashboard.html',
                           total_patients=total_patients,
                           inpatients=inpatients,
                           total_beds=total_beds,
                           occupied_beds=inpatients,
                           today_new=today_new,
                           today_date=date.today(),
                           current_time=datetime.now(),
                           department_stats=department_stats,
                           bed_status=bed_status,
                           today_admissions=today_admissions,
                           show_login_success=show_login_success)


# 确保没有其他同名的 dashboard 函数
# 如果有，需要删除或重命名

# 另外检查是否有其他路由冲突
# 比如：fee_overview 和 payment_management 不能同时存在

# 找到第209行的 record_payment 函数，修改重定向
@admin_bp.route('/record_payment', methods=['POST'])
@admin_required
def record_payment():
    """记录缴费"""
    try:
        patient_id = request.form.get('patient_id')
        payment_amount = float(request.form.get('payment_amount', 0))
        payment_method = request.form.get('payment_method', 'cash')

        # 获取患者信息
        conn = get_db()
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute("SELECT * FROM patients WHERE patient_id = %s", (patient_id,))
        patient = cursor.fetchone()

        if not patient:
            flash('患者不存在', 'danger')
            # 修改这里：重定向到 fee_overview 而不是 payment_management
            return redirect(url_for('admin.fee_overview'))

        # 计算当前费用 - 使用安全函数
        bed_fee = safe_calculate_bed_fee(patient)
        med_fee = float(patient['medication_fee']) if patient['medication_fee'] is not None else 0.0
        total_fee = bed_fee + med_fee

        # 这里可以记录到支付记录表，暂时只记录日志
        payment_methods = {
            'cash': '现金',
            'card': '银行卡',
            'mobile': '移动支付'
        }

        method_name = payment_methods.get(payment_method, payment_method)

        flash(f'缴费记录成功：患者 {patient["name"]} ({patient_id}) 缴费 ¥{payment_amount:.2f}，方式：{method_name}',
              'success')

        cursor.close()
        conn.close()

    except Exception as e:
        flash(f'记录缴费失败：{str(e)}', 'danger')

    # 修改这里：重定向回费用管理页面
    return redirect(url_for('admin.fee_overview'))


@admin_bp.route('/discharge')
@admin_required
def discharge_management():
    """出院管理页面"""
    conn = get_db()
    cursor = conn.cursor(pymysql.cursors.DictCursor)

    # 获取在院患者
    cursor.execute("""
        SELECT patient_id, name, department, bed_id, 
               admission_date, expected_discharge
        FROM patients 
        WHERE status = '住院'
        ORDER BY bed_id
    """)

    patients = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template('admin/discharge.html',
                           patients=patients,
                           date=date)


@admin_bp.route('/patient/<pid>/discharge', methods=['POST'])
@admin_required
def discharge_patient(pid):
    """办理出院 - 完全独立的版本"""
    print(f"=== 办理出院，患者ID: {pid} ===")

    conn = None
    cursor = None

    try:
        final_diagnosis = request.form.get('final_diagnosis', '').strip()

        # 创建独立的数据库连接
        conn = get_db()
        cursor = conn.cursor(pymysql.cursors.DictCursor)

        # 1. 查询患者基本信息
        cursor.execute("""
            SELECT patient_id, name, status, admission_date, medication_fee, diagnosis
            FROM patients 
            WHERE patient_id = %s
        """, (pid,))

        patient = cursor.fetchone()

        if not patient:
            flash('患者不存在', 'danger')
            return redirect(url_for('admin.patient_list'))

        if patient['status'] != '住院':
            flash(f'患者当前状态为{patient["status"]}，无法办理出院', 'warning')
            return redirect(url_for('admin.patient_list'))

        # 2. 计算费用（只在内存中计算）
        bed_fee = 0
        medication_fee = float(patient.get('medication_fee', 0) or 0)

        if patient.get('admission_date'):
            try:
                admission_date = patient['admission_date']
                if isinstance(admission_date, str):
                    admission_date = datetime.strptime(admission_date, '%Y-%m-%d').date()

                days_in_hospital = (date.today() - admission_date).days + 1
                if days_in_hospital < 1:
                    days_in_hospital = 1

                bed_fee = 100.0 * days_in_hospital
            except:
                bed_fee = 100.0

        total_fee = bed_fee + medication_fee

        # 3. 执行出院更新
        today = date.today().strftime('%Y-%m-%d')
        cursor.execute("""
            UPDATE patients 
            SET status = '已出院',
                discharge_date = %s,
                updated_at = NOW()
            WHERE patient_id = %s AND status = '住院'
        """, (today, pid))

        affected_rows = cursor.rowcount

        # 4. 更新诊断记录（可选）
        if final_diagnosis:
            try:
                current_diagnosis = patient['diagnosis'] or ''
                new_diagnosis = f"{current_diagnosis}\n出院诊断：{final_diagnosis}" if current_diagnosis else f"出院诊断：{final_diagnosis}"

                cursor.execute("""
                    UPDATE patients 
                    SET diagnosis = %s
                    WHERE patient_id = %s
                """, (new_diagnosis.strip(), pid))
            except:
                pass  # 忽略诊断更新错误

        conn.commit()

        if affected_rows == 0:
            flash('患者状态已改变，请刷新页面', 'warning')
        else:
            flash(f'✅ 患者 {patient["name"]} 出院成功！<br>出院日期：{today}<br>总费用：¥{total_fee:.2f}', 'success')

        return redirect(url_for('admin.patient_list'))

    except Exception as e:
        print(f"出院错误: {e}")

        if conn:
            try:
                conn.rollback()
            except:
                pass

        flash(f'办理出院失败：{str(e)}', 'danger')
        return redirect(url_for('admin.patient_list'))

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@admin_bp.route('/patient/<pid>/update_patient_info', methods=['POST'])
@admin_required
def update_patient_info(pid):
    """管理员更新患者信息"""
    try:
        # 获取所有表单数据（与患者端相同的字段）
        name = request.form.get('name', '').strip()
        gender = request.form.get('gender', '').strip()
        age = request.form.get('age', '').strip()
        phone = request.form.get('phone', '').strip()
        emergency_name = request.form.get('emergency_name', '').strip()
        emergency_phone = request.form.get('emergency_phone', '').strip()
        birth_date = request.form.get('birth_date', '').strip()
        blood_type = request.form.get('blood_type', '').strip()
        marital_status = request.form.get('marital_status', '').strip()
        occupation = request.form.get('occupation', '').strip()
        address = request.form.get('address', '').strip()
        medical_history = request.form.get('medical_history', '').strip()
        allergy_history = request.form.get('allergy_history', '').strip()
        family_history = request.form.get('family_history', '').strip()
        smoking_history = request.form.get('smoking_history', '').strip()
        drinking_history = request.form.get('drinking_history', '').strip()

        # 验证年龄
        age_int = int(age) if age else None

        conn = get_db()
        cursor = conn.cursor()

        # 使用与患者端相同的更新逻辑
        sql = """
            UPDATE patients 
            SET name = %s, gender = %s, age = %s, 
                phone = %s, emergency_name = %s, emergency_phone = %s,
                birth_date = %s, blood_type = %s, marital_status = %s,
                occupation = %s, address = %s,
                medical_history = %s, allergy_history = %s,
                family_history = %s, smoking_history = %s,
                drinking_history = %s,
                updated_at = CURRENT_TIMESTAMP
            WHERE patient_id = %s
        """

        birth_date_value = birth_date if birth_date else None

        cursor.execute(sql, (
            name, gender, age_int, phone,
            emergency_name, emergency_phone,
            birth_date_value, blood_type, marital_status,
            occupation, address,
            medical_history, allergy_history,
            family_history, smoking_history,
            drinking_history,
            pid
        ))

        conn.commit()
        cursor.close()
        conn.close()

        flash('患者信息已更新', 'success')

    except Exception as e:
        flash(f'更新失败：{str(e)}', 'danger')
        print(f"管理员更新患者信息错误: {e}")

    return redirect(url_for('admin.patient_detail', pid=pid))


@admin_bp.route('/patient/<pid>/delete', methods=['POST'])
@admin_required
def delete_patient(pid):
    """删除患者"""
    try:
        # 获取患者信息
        conn = get_db()
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute("SELECT name, status FROM patients WHERE patient_id = %s", (pid,))
        patient = cursor.fetchone()

        if not patient:
            flash('患者不存在', 'danger')
            return redirect(url_for('admin.patient_list'))

        # 只允许删除已出院患者
        if patient['status'] == '住院':
            flash('住院患者不能删除，请先办理出院', 'warning')
            return redirect(url_for('admin.patient_list'))

        # 执行删除
        cursor.execute("DELETE FROM patients WHERE patient_id = %s", (pid,))
        conn.commit()

        flash(f'已删除患者：{patient["name"]}', 'success')

        cursor.close()
        conn.close()

    except Exception as e:
        flash(f'删除失败：{str(e)}', 'danger')

    return redirect(url_for('admin.patient_list'))