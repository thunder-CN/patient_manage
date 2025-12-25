import pymysql
import hashlib
from datetime import date, datetime
from config import Config


def get_db():
    """获取数据库连接"""
    return pymysql.connect(**Config.DB_CONFIG)


def hash_password(password):
    """密码加密"""
    return hashlib.sha256(password.encode()).hexdigest()


def verify_password(input_password, stored_hash):
    """验证密码"""
    return hash_password(input_password) == stored_hash


def init_db():
    """初始化数据库"""
    conn = None
    cursor = None

    try:
        # 创建数据库（保持不变）
        conn_temp = pymysql.connect(
            host=Config.DB_CONFIG['host'],
            user=Config.DB_CONFIG['user'],
            password=Config.DB_CONFIG['password']
        )
        with conn_temp.cursor() as cursor_temp:
            cursor_temp.execute(
                "CREATE DATABASE IF NOT EXISTS `医院管理` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        conn_temp.close()

        conn = get_db()
        cursor = conn.cursor()

        print("🔄 正在创建数据表...")

        # 1. 创建科室表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS departments (
                dept_id VARCHAR(20) PRIMARY KEY,
                dept_name VARCHAR(50) NOT NULL,
                description TEXT,
                location VARCHAR(100),
                contact_phone VARCHAR(20),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            )
        ''')
        print("✅ 科室表创建成功")

        # 2. 插入默认科室数据
        default_departments = [
            ('D001', '内科', '内科疾病诊治', '1号楼3层', '010-12345678'),
            ('D002', '外科', '外科手术', '1号楼4层', '010-12345679'),
            ('D003', '儿科', '儿童疾病', '2号楼2层', '010-12345680'),
            ('D004', '急诊科', '紧急救治', '急诊楼1层', '010-12345681'),
            ('D005', '妇产科', '妇科与产科', '3号楼2层', '010-12345682'),
            ('D006', '骨科', '骨骼疾病', '1号楼5层', '010-12345683'),
            ('D007', '神经科', '神经系统疾病', '2号楼3层', '010-12345684')
        ]

        for dept in default_departments:
            cursor.execute(
                "INSERT IGNORE INTO departments (dept_id, dept_name, description, location, contact_phone) VALUES (%s, %s, %s, %s, %s)",
                dept)

        # 3. 创建医生表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS doctors (
                doctor_id VARCHAR(20) PRIMARY KEY,
                doctor_name VARCHAR(50) NOT NULL,
                gender ENUM('男','女'),
                title VARCHAR(50),
                specialty VARCHAR(100),
                dept_id VARCHAR(20),
                phone VARCHAR(20),
                email VARCHAR(100),
                is_active BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                FOREIGN KEY (dept_id) REFERENCES departments(dept_id) ON DELETE SET NULL
            )
        ''')
        print("✅ 医生表创建成功")

        # 4. 插入默认医生数据
        default_doctors = [
            ('DR001', '王医生', '男', '主任医师', '心血管疾病', 'D001', '13800138001', 'wang@hospital.com'),
            ('DR002', '李医生', '女', '副主任医师', '消化系统疾病', 'D001', '13800138002', 'li@hospital.com'),
            ('DR003', '张医生', '男', '主治医师', '外科手术', 'D002', '13800138003', 'zhang@hospital.com'),
            ('DR004', '刘医生', '女', '主任医师', '儿童保健', 'D003', '13800138004', 'liu@hospital.com'),
            ('DR005', '陈医生', '男', '副主任医师', '急诊抢救', 'D004', '13800138005', 'chen@hospital.com'),
            ('DR006', '赵医生', '女', '主治医师', '妇产科手术', 'D005', '13800138006', 'zhao@hospital.com'),
            ('DR007', '孙医生', '男', '主任医师', '骨科手术', 'D006', '13800138007', 'sun@hospital.com'),
            ('DR008', '周医生', '女', '副主任医师', '神经内科', 'D007', '13800138008', 'zhou@hospital.com')
        ]

        for doctor in default_doctors:
            cursor.execute(
                "INSERT IGNORE INTO doctors (doctor_id, doctor_name, gender, title, specialty, dept_id, phone, email) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                doctor)

        # 5. 创建床位表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS beds (
                bed_id VARCHAR(20) PRIMARY KEY,
                ward VARCHAR(50),
                daily_rate DECIMAL(10,2)
            )
        ''')
        print("✅ 床位表创建成功")

        # 6. 插入默认床位数据
        default_beds = [
            ('B001', '内科病房', 100.00),
            ('B002', '外科病房', 120.00),
            ('B003', '儿科病房', 80.00),
            ('B004', '急诊科病房', 150.00),
            ('B005', '妇产科病房', 110.00),
            ('B006', '骨科病房', 130.00),
            ('B007', '神经科病房', 140.00),
            ('B008', '内科病房', 100.00),
            ('B009', '外科病房', 120.00),
            ('B010', '儿科病房', 80.00)
        ]

        for bed in default_beds:
            cursor.execute("INSERT IGNORE INTO beds (bed_id, ward, daily_rate) VALUES (%s, %s, %s)", bed)

        # 7. 创建患者表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS patients (
                patient_id VARCHAR(20) PRIMARY KEY,
                password VARCHAR(100) NOT NULL,
                name VARCHAR(50) NOT NULL,
                gender VARCHAR(10),
                age INT,
                phone VARCHAR(20),
                id_card VARCHAR(18) UNIQUE,
                emergency_name VARCHAR(50),
                emergency_phone VARCHAR(20),
                medical_history TEXT,
                admission_date DATE,
                expected_discharge DATE,
                discharge_date DATE,
                status VARCHAR(20) DEFAULT '住院',
                department VARCHAR(50),
                attending_doctor VARCHAR(50),
                diagnosis TEXT,
                medication_fee DECIMAL(10,2) DEFAULT 0.00,
                bed_id VARCHAR(20),
                blood_type VARCHAR(10),
                marital_status VARCHAR(20),
                occupation VARCHAR(50),
                address TEXT,
                allergy_history TEXT,
                family_history TEXT,
                smoking_history TEXT,
                drinking_history TEXT,
                birth_date DATE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                FOREIGN KEY (bed_id) REFERENCES beds(bed_id) ON DELETE SET NULL
            )
        ''')
        print("✅ 患者表创建成功")

        # 8. 插入测试患者数据
        test_patients = [
            ('P001', hash_password('123456'), '张三', '男', 45, '13800138001',
             '110101198001011234', '李四', '13800138002', '高血压病史5年',
             '2025-01-01', '2025-01-15', None, '住院', 'D001', 'DR001',
             '高血压二级，冠心病待查', 1500.00, 'B001', 'A型', '已婚',
             '工程师', '北京市朝阳区', '青霉素过敏', '父亲有高血压',
             '不吸烟', '偶尔饮酒', '1980-01-01'),

            ('P002', hash_password('123456'), '李四', '女', 38, '13800138003',
             '110102198701012345', '王五', '13800138004', '无',
             '2025-01-05', '2025-01-20', None, '住院', 'D002', 'DR003',
             '急性阑尾炎术后', 800.00, 'B002', 'O型', '未婚',
             '教师', '北京市海淀区', '无', '无', '无', '不饮酒',
             '1987-01-01')
        ]

        for patient in test_patients:
            cursor.execute("""
                INSERT IGNORE INTO patients (
                    patient_id, password, name, gender, age, phone, id_card,
                    emergency_name, emergency_phone, medical_history,
                    admission_date, expected_discharge, discharge_date, status,
                    department, attending_doctor, diagnosis, medication_fee,
                    bed_id, blood_type, marital_status, occupation, address,
                    allergy_history, family_history, smoking_history,
                    drinking_history, birth_date
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                         %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, patient)

        # 9. 创建出院申请表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS discharge_requests (
                id INT AUTO_INCREMENT PRIMARY KEY,
                patient_id VARCHAR(20) NOT NULL,
                reason VARCHAR(100) NOT NULL,
                description TEXT,
                expected_date DATE,
                status ENUM('pending', 'approved', 'rejected') DEFAULT 'pending',
                reviewer_id VARCHAR(50),
                review_notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                reviewed_at TIMESTAMP NULL,
                FOREIGN KEY (patient_id) REFERENCES patients(patient_id) ON DELETE CASCADE
            )
        ''')
        print("✅ 出院申请表创建成功")

        conn.commit()
        print("✅ 数据库基础表创建完成")

        # ================ 新增：创建5个额外索引 ================
        print("🔄 正在创建索引...")

        try:
            # 1. 患者表的索引（原有3个）
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_patients_status ON patients(status)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_patients_department ON patients(department)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_patients_bed ON patients(bed_id)")

            # 2. 出院申请表的索引（原有2个）
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_discharge_status ON discharge_requests(status)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_discharge_patient ON discharge_requests(patient_id)")

            # 3. 新增5个索引
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_patients_name ON patients(name)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_patients_admission_date ON patients(admission_date)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_patients_attending_doctor ON patients(attending_doctor)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_doctors_dept ON doctors(dept_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_beds_ward ON beds(ward)")

        except Exception as e:
            pass

        # ================ 新增：创建视图 ================
        print("🔄 正在创建视图...")

        try:
            # 1. 科室患者分布视图
            cursor.execute('''
                CREATE OR REPLACE VIEW v_department_patients AS
                SELECT 
                    d.dept_id,
                    d.dept_name,
                    d.location,
                    COUNT(p.patient_id) as total_patients,
                    SUM(CASE WHEN p.status = '住院' THEN 1 ELSE 0 END) as inpatients,
                    SUM(CASE WHEN p.status = '已出院' THEN 1 ELSE 0 END) as discharged_patients,
                    GROUP_CONCAT(DISTINCT p.name ORDER BY p.name) as patient_names
                FROM departments d
                LEFT JOIN patients p ON d.dept_id = p.department
                GROUP BY d.dept_id, d.dept_name, d.location
                ORDER BY d.dept_name
            ''')

            # 2. 患者个人信息视图（包含所有详细信息）
            cursor.execute('''
                CREATE OR REPLACE VIEW v_patient_full_info AS
                SELECT 
                    p.*,
                    d.dept_name as department_name,
                    d.location as department_location,
                    dr.doctor_name as attending_doctor_name,
                    dr.title as doctor_title,
                    dr.specialty as doctor_specialty,
                    b.ward,
                    b.daily_rate,
                    DATEDIFF(CURDATE(), p.admission_date) + 1 as current_days_in_hospital,
                    (DATEDIFF(CURDATE(), p.admission_date) + 1) * b.daily_rate as current_bed_fee,
                    ((DATEDIFF(CURDATE(), p.admission_date) + 1) * b.daily_rate) + COALESCE(p.medication_fee, 0) as current_total_fee
                FROM patients p
                LEFT JOIN departments d ON p.department = d.dept_id
                LEFT JOIN doctors dr ON p.attending_doctor = dr.doctor_id
                LEFT JOIN beds b ON p.bed_id = b.bed_id
            ''')

            # 3. 医生信息视图
            cursor.execute('''
                CREATE OR REPLACE VIEW v_doctors_info AS
                SELECT 
                    d.*,
                    dept.dept_name,
                    dept.location as dept_location,
                    dept.contact_phone as dept_phone,
                    COUNT(p.patient_id) as total_patients,
                    SUM(CASE WHEN p.status = '住院' THEN 1 ELSE 0 END) as current_patients,
                    GROUP_CONCAT(DISTINCT p.name ORDER BY p.name) as patient_names
                FROM doctors d
                LEFT JOIN departments dept ON d.dept_id = dept.dept_id
                LEFT JOIN patients p ON d.doctor_id = p.attending_doctor
                WHERE d.is_active = TRUE
                GROUP BY d.doctor_id, d.doctor_name, d.gender, d.title, d.specialty, 
                         d.dept_id, d.phone, d.email, dept.dept_name, dept.location, dept.contact_phone
                ORDER BY d.dept_id, d.doctor_name
            ''')

            # 4. 在院患者费用视图
            cursor.execute('''
                CREATE OR REPLACE VIEW v_inpatient_fees AS
                SELECT 
                    p.patient_id,
                    p.name,
                    p.department,
                    p.bed_id,
                    p.admission_date,
                    p.status,
                    p.medication_fee,
                    b.daily_rate,
                    DATEDIFF(CURDATE(), p.admission_date) + 1 AS inpatient_days,
                    (DATEDIFF(CURDATE(), p.admission_date) + 1) * b.daily_rate AS current_bed_fee,
                    (DATEDIFF(CURDATE(), p.admission_date) + 1) * b.daily_rate + COALESCE(p.medication_fee, 0) AS total_fee
                FROM patients p
                LEFT JOIN beds b ON p.bed_id = b.bed_id
                WHERE p.status = '住院'
            ''')

        except Exception as e:
            pass

        # ================ 新增：创建日志表和2个触发器 ================
        print("🔄 正在创建日志表和触发器...")

        try:
            # 创建患者状态变更日志表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS patient_status_log (
                    log_id INT AUTO_INCREMENT PRIMARY KEY,
                    patient_id VARCHAR(20) NOT NULL,
                    old_status VARCHAR(20),
                    new_status VARCHAR(20),
                    change_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    change_type ENUM('入院', '出院', '状态变更') NOT NULL,
                    notes TEXT,
                    FOREIGN KEY (patient_id) REFERENCES patients(patient_id) ON DELETE CASCADE
                )
            ''')

            # 1. 患者入院触发器
            cursor.execute('''
                CREATE TRIGGER trg_patient_admission
                AFTER UPDATE ON patients
                FOR EACH ROW
                BEGIN
                    -- 当状态从非'住院'变为'住院'时（入院）
                    IF NEW.status = '住院' AND OLD.status != '住院' THEN
                        INSERT INTO patient_status_log (patient_id, old_status, new_status, change_type, notes)
                        VALUES (NEW.patient_id, OLD.status, NEW.status, '入院', 
                                CONCAT('入院日期: ', NEW.admission_date, ', 床位: ', NEW.bed_id));
                    END IF;
                END
            ''')

            # 2. 患者出院触发器
            cursor.execute('''
                CREATE TRIGGER trg_patient_discharge
                AFTER UPDATE ON patients
                FOR EACH ROW
                BEGIN
                    -- 当状态从'住院'变为'已出院'时（出院）
                    IF NEW.status = '已出院' AND OLD.status = '住院' THEN
                        INSERT INTO patient_status_log (patient_id, old_status, new_status, change_type, notes)
                        VALUES (NEW.patient_id, OLD.status, NEW.status, '出院', 
                                CONCAT('出院日期: ', COALESCE(NEW.discharge_date, CURDATE()), 
                                       ', 住院天数: ', DATEDIFF(COALESCE(NEW.discharge_date, CURDATE()), OLD.admission_date)));
                    END IF;
                END
            ''')

        except Exception as e:
            pass

        conn.commit()
        print("✅ 数据库初始化完成")

    except Exception as e:
        print(f"❌ 数据库初始化失败: {e}")
        if conn:
            conn.rollback()
        return False

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

    return True


def calculate_bed_fee(patient):
    """计算床位费"""
    try:
        if not patient or not patient.get('admission_date'):
            return 0.0

        admission_date = patient['admission_date']
        if isinstance(admission_date, str):
            admission_date = datetime.strptime(admission_date, '%Y-%m-%d').date()

        today = date.today()
        days_in_hospital = (today - admission_date).days + 1
        if days_in_hospital < 1:
            days_in_hospital = 1

        bed_id = patient.get('bed_id')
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
                    return daily_rate * days_in_hospital
            except:
                pass

        return 100.0 * days_in_hospital

    except Exception as e:
        return 100.0


def get_total_fee(patient_id):
    """获取总费用"""
    try:
        conn = get_db()
        cursor = conn.cursor(pymysql.cursors.DictCursor)

        cursor.execute("""
            SELECT 
                admission_date,
                bed_id,
                medication_fee
            FROM patients 
            WHERE patient_id = %s
        """, (patient_id,))

        patient = cursor.fetchone()
        cursor.close()
        conn.close()

        if not patient:
            return 0.0

        bed_fee = calculate_bed_fee(patient)
        medication_fee = float(patient['medication_fee']) if patient['medication_fee'] else 0.0

        return bed_fee + medication_fee

    except Exception as e:
        return 0.0


def generate_patient_id():
    """生成病号"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT patient_id FROM patients WHERE patient_id LIKE 'P%' ORDER BY CAST(SUBSTRING(patient_id, 2) AS UNSIGNED) DESC LIMIT 1")
    last = cursor.fetchone()
    cursor.close()
    conn.close()
    new_num = 1
    if last:
        try:
            new_num = int(last[0][1:]) + 1
        except:
            pass
    return f"P{new_num:03d}"


def get_available_bed(department=None):
    """获取可用床位"""
    conn = get_db()
    cursor = conn.cursor()
    if department:
        cursor.execute("SELECT bed_id FROM beds WHERE ward = %s ORDER BY bed_id", (department,))
    else:
        cursor.execute("SELECT bed_id FROM beds ORDER BY bed_id")
    all_beds = [r[0] for r in cursor.fetchall()]
    cursor.execute("SELECT bed_id FROM patients WHERE status='住院'")
    used_beds = {r[0] for r in cursor.fetchall()}
    cursor.close()
    conn.close()
    for bed in all_beds:
        if bed not in used_beds:
            return bed
    return None


def get_patient_basic(pid):
    """获取患者基本信息"""
    if not pid:
        return None
    conn = get_db()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    try:
        cursor.execute("SELECT * FROM patients WHERE patient_id = %s", (pid,))
        patient = cursor.fetchone()

        if patient:
            for key in ['name', 'gender', 'age', 'phone', 'emergency_name',
                        'emergency_phone', 'medical_history', 'department',
                        'attending_doctor', 'diagnosis', 'blood_type',
                        'marital_status', 'occupation', 'address',
                        'allergy_history', 'family_history', 'smoking_history',
                        'drinking_history']:
                if patient.get(key) is None:
                    patient[key] = ''

            if patient.get('age'):
                try:
                    patient['age'] = int(patient['age'])
                except:
                    patient['age'] = 0

            if patient.get('birth_date'):
                try:
                    if isinstance(patient['birth_date'], date):
                        patient['birth_date_str'] = patient['birth_date'].strftime('%Y-%m-%d')
                    else:
                        patient['birth_date_str'] = str(patient['birth_date'])
                except:
                    patient['birth_date_str'] = ''
            else:
                patient['birth_date_str'] = ''

    except Exception as e:
        patient = None
    finally:
        cursor.close()
        conn.close()
    return patient


def get_patient_full_info(pid):
    """获取患者完整信息"""
    patient = get_patient_basic(pid)
    if patient:
        fields_to_check = [
            'blood_type', 'marital_status', 'occupation', 'address',
            'allergy_history', 'family_history', 'smoking_history',
            'drinking_history', 'birth_date_str'
        ]

        for field in fields_to_check:
            if field not in patient or patient[field] is None:
                patient[field] = ''

    return patient