from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from datetime import datetime, date
from models import get_db, get_total_fee, get_patient_basic, get_patient_full_info
import pymysql

patient_bp = Blueprint('patient', __name__)


def patient_required(func):
    """患者权限装饰器"""

    def wrapper(*args, **kwargs):
        if not session.get('is_patient'):
            flash('请先以患者身份登录', 'danger')
            return redirect(url_for('auth.patient_login'))
        return func(*args, **kwargs)

    wrapper.__name__ = func.__name__
    return wrapper


@patient_bp.route('/dashboard')
@patient_required
def dashboard():
    """患者仪表板"""
    patient_id = session.get('patient_id')
    patient = get_patient_basic(patient_id)

    if not patient:
        flash('患者信息不存在', 'danger')
        return redirect(url_for('auth.patient_login'))

    # 检查是否有待处理的出院申请
    conn = get_db()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    cursor.execute("""
        SELECT id, reason, created_at, status, review_notes
        FROM discharge_requests 
        WHERE patient_id = %s AND status = 'pending'
        ORDER BY created_at DESC
        LIMIT 1
    """, (patient_id,))
    pending_request = cursor.fetchone()

    # 检查是否有被拒绝的出院申请（最近24小时内）
    cursor.execute("""
        SELECT id, reason, reviewed_at, review_notes
        FROM discharge_requests 
        WHERE patient_id = %s 
          AND status = 'rejected' 
          AND reviewed_at > DATE_SUB(NOW(), INTERVAL 24 HOUR)
        ORDER BY reviewed_at DESC
        LIMIT 1
    """, (patient_id,))
    rejected_request = cursor.fetchone()

    cursor.close()
    conn.close()

    # 计算费用信息
    from models import calculate_bed_fee

    bed_fee = calculate_bed_fee(patient)
    medication_fee = float(patient.get('medication_fee', 0) or 0)

    fee_dict = {
        'bed_fee': bed_fee,
        'medication_fee': medication_fee,
        'total': bed_fee + medication_fee
    }

    # 计算住院天数
    admission_date = patient['admission_date']
    if isinstance(admission_date, str):
        try:
            admission_date = datetime.strptime(admission_date, '%Y-%m-%d').date()
        except:
            admission_date = None

    days = 0
    if admission_date:
        days = (date.today() - admission_date).days + 1
        if days < 1:
            days = 1

    return render_template('patient/dashboard.html',
                           patient=patient,
                           fee=fee_dict,
                           days=days,
                           pending_request=pending_request,
                           rejected_request=rejected_request,
                           date=date)

@patient_bp.route('/info/management', methods=['GET', 'POST'])
@patient_required
def info_management():
    """统一信息管理页面（查看和编辑所有信息）"""
    patient_id = session.get('patient_id')
    patient = get_patient_full_info(patient_id)

    if not patient:
        flash('患者信息不存在', 'danger')
        return redirect(url_for('auth.patient_login'))

    if request.method == 'POST':
        try:
            # 获取所有表单数据
            name = request.form.get('name', '').strip()
            gender = request.form.get('gender', '').strip()
            age = request.form.get('age', '').strip()
            phone = request.form.get('phone', '').strip()
            emergency_name = request.form.get('emergency_name', '').strip()
            emergency_phone = request.form.get('emergency_phone', '').strip()

            # 新增字段
            birth_date = request.form.get('birth_date', '').strip()
            blood_type = request.form.get('blood_type', '').strip()
            marital_status = request.form.get('marital_status', '').strip()
            occupation = request.form.get('occupation', '').strip()
            address = request.form.get('address', '').strip()

            # 病史相关字段
            medical_history = request.form.get('medical_history', '').strip()
            allergy_history = request.form.get('allergy_history', '').strip()
            family_history = request.form.get('family_history', '').strip()
            smoking_history = request.form.get('smoking_history', '').strip()
            drinking_history = request.form.get('drinking_history', '').strip()

            # 验证必填字段
            required_fields = {
                '姓名': name,
                '性别': gender,
                '年龄': age,
                '联系电话': phone,
                '紧急联系人': emergency_name,
                '紧急联系电话': emergency_phone
            }

            missing_fields = [field for field, value in required_fields.items() if not value]
            if missing_fields:
                flash(f'请填写以下必填字段：{", ".join(missing_fields)}', 'danger')
                return redirect(url_for('patient.info_management'))

            # 验证年龄
            try:
                age_int = int(age)
                if age_int < 0 or age_int > 150:
                    flash('年龄必须在0-150岁之间', 'danger')
                    return redirect(url_for('patient.info_management'))
            except ValueError:
                flash('年龄必须是数字', 'danger')
                return redirect(url_for('patient.info_management'))

            # 验证电话号码
            if phone and len(phone) != 11:
                flash('联系电话必须是11位数字', 'danger')
                return redirect(url_for('patient.info_management'))

            if emergency_phone and len(emergency_phone) != 11:
                flash('紧急联系电话必须是11位数字', 'danger')
                return redirect(url_for('patient.info_management'))

            conn = get_db()
            cursor = conn.cursor()

            # 构建更新SQL（更新所有字段）
            sql = """
                UPDATE patients 
                SET name = %s, gender = %s, age = %s, phone = %s,
                    emergency_name = %s, emergency_phone = %s,
                    birth_date = %s, blood_type = %s, marital_status = %s,
                    occupation = %s, address = %s,
                    medical_history = %s, allergy_history = %s,
                    family_history = %s, smoking_history = %s,
                    drinking_history = %s,
                    updated_at = CURRENT_TIMESTAMP
                WHERE patient_id = %s
            """

            # 处理出生日期（如果为空则设为NULL）
            birth_date_value = birth_date if birth_date else None

            cursor.execute(sql, (
                name, gender, age_int, phone,
                emergency_name, emergency_phone,
                birth_date_value, blood_type, marital_status,
                occupation, address,
                medical_history, allergy_history,
                family_history, smoking_history,
                drinking_history,
                patient_id
            ))

            conn.commit()

            if cursor.rowcount > 0:
                # 更新会话中的姓名
                session['patient_name'] = name
                flash('个人信息更新成功！数据已同步到管理员端。', 'success')
            else:
                flash('信息更新失败，请重试', 'danger')

            cursor.close()
            conn.close()

            return redirect(url_for('patient.info_management'))

        except Exception as e:
            flash(f'信息更新失败：{str(e)}', 'danger')
            print(f"信息更新错误: {e}")

    return render_template('patient/info_management.html',
                           patient=patient,
                           date=date)


@patient_bp.route('/fee/query')
@patient_required
def fee_query():
    """费用查询"""
    patient_id = session.get('patient_id')
    patient = get_patient_basic(patient_id)

    if not patient:
        flash('患者信息不存在', 'danger')
        return redirect(url_for('auth.patient_login'))

    # 计算费用信息 - 需要构建字典
    from models import calculate_bed_fee

    # 计算床位费
    bed_fee = calculate_bed_fee(patient)

    # 获取药品费
    medication_fee = float(patient.get('medication_fee', 0) or 0)

    # 构建费用字典（匹配模板结构）
    fee_dict = {
        'bed_fee': bed_fee,
        'medication_fee': medication_fee,
        'total': bed_fee + medication_fee
    }

    # 获取床位信息
    bed_id = patient.get('bed_id')
    bed_info = None
    if bed_id:
        try:
            conn = get_db()
            cursor = conn.cursor(pymysql.cursors.DictCursor)
            cursor.execute("SELECT * FROM beds WHERE bed_id = %s", (bed_id,))
            bed_info = cursor.fetchone()
            cursor.close()
            conn.close()
        except:
            bed_info = None

    # 计算住院天数
    admission_date = patient['admission_date']
    if isinstance(admission_date, str):
        try:
            admission_date = datetime.strptime(admission_date, '%Y-%m-%d').date()
        except:
            admission_date = None

    days = 0
    if admission_date:
        if patient['status'] == '已出院' and patient['discharge_date']:
            discharge_date = patient['discharge_date']
            if isinstance(discharge_date, str):
                try:
                    discharge_date = datetime.strptime(discharge_date, '%Y-%m-%d').date()
                except:
                    discharge_date = date.today()
            days = (discharge_date - admission_date).days
        else:
            days = (date.today() - admission_date).days

        if days < 0:
            days = 0

    # 费用明细
    fee_details = {
        '住院天数': days,
        '床位费率': bed_info['daily_rate'] if bed_info else 0.0
    }

    return render_template('patient/fee_query.html',
                           patient=patient,
                           patient_id=patient_id,
                           fee=fee_dict,
                           bed_info=bed_info,
                           fee_details=fee_details,
                           date=date)


@patient_bp.route('/discharge/apply', methods=['GET', 'POST'])
@patient_required
def apply_discharge():
    """患者申请出院（出院日期为当天）"""
    if request.method == 'POST':
        try:
            patient_id = session.get('patient_id')
            reason = request.form.get('reason', '').strip()
            description = request.form.get('description', '').strip()

            # 验证必填字段
            if not reason:
                flash('请填写出院原因', 'danger')
                return redirect(url_for('patient.apply_discharge'))

            # 检查患者是否已在住院状态
            patient = get_patient_basic(patient_id)
            if patient['status'] != '住院':
                flash('您当前不在住院状态，无法申请出院', 'warning')
                return redirect(url_for('patient.dashboard'))

            # 检查是否已有待处理的申请
            conn = get_db()
            cursor = conn.cursor(pymysql.cursors.DictCursor)
            cursor.execute("""
                SELECT id FROM discharge_requests 
                WHERE patient_id = %s AND status = 'pending'
            """, (patient_id,))
            existing_request = cursor.fetchone()

            if existing_request:
                flash('您已有待处理的出院申请，请等待管理员审批', 'warning')
                cursor.close()
                conn.close()
                return redirect(url_for('patient.dashboard'))

            # 获取当前日期作为出院日期
            from datetime import date
            discharge_date = date.today().strftime('%Y-%m-%d')

            # 计算住院天数
            admission_date = patient['admission_date']
            if isinstance(admission_date, str):
                admission_date = datetime.strptime(admission_date, '%Y-%m-%d').date()

            inpatient_days = (date.today() - admission_date).days + 1
            if inpatient_days < 1:
                inpatient_days = 1

            # 插入申请记录（带住院天数信息）
            cursor.execute("""
                INSERT INTO discharge_requests 
                (patient_id, reason, description, expected_date, status, created_at)
                VALUES (%s, %s, %s, %s, 'pending', NOW())
            """, (patient_id, reason, description, discharge_date))

            conn.commit()
            cursor.close()
            conn.close()

            # 更新session信息
            session['has_pending_discharge'] = True

            flash(f'✅ 出院申请提交成功！申请出院日期：{discharge_date}（共住院{inpatient_days}天）', 'success')
            return redirect(url_for('patient.dashboard'))

        except Exception as e:
            flash(f'提交申请失败：{str(e)}', 'danger')
            print(f"申请出院错误: {e}")

    # GET请求：显示申请表单
    patient_id = session.get('patient_id')
    patient = get_patient_basic(patient_id)

    # 计算住院天数
    from datetime import date
    admission_date = patient['admission_date']
    if isinstance(admission_date, str):
        admission_date = datetime.strptime(admission_date, '%Y-%m-%d').date()

    inpatient_days = (date.today() - admission_date).days + 1
    if inpatient_days < 1:
        inpatient_days = 1

    # 当前日期作为默认出院日期
    today_date = date.today().strftime('%Y-%m-%d')

    return render_template('patient/apply_discharge.html',
                           patient=patient,
                           today_date=today_date,
                           inpatient_days=inpatient_days,
                           date=date)