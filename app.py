import os
from datetime import datetime, timedelta
import secrets
import hashlib
from functools import wraps

from cryptography.fernet import Fernet
from flask import Flask, abort, flash, redirect, render_template, request, session, url_for
from flask_login import (
    LoginManager,
    UserMixin,
    current_user,
    login_required,
    login_user,
    logout_user,
)
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import FlaskForm
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import check_password_hash, generate_password_hash
from wtforms import PasswordField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length

# ==========================================
# Ø¥Ø¹Ø¯Ø§Ø¯ Ø§Ù„ØªØ·Ø¨ÙŠÙ‚ ÙˆÙ‚Ø§Ø¹Ø¯Ø© Ø§Ù„Ø¨ÙŠØ§Ù†Ø§Øª ÙˆØ§Ù„Ø£Ù…Ø§Ù†
# ==========================================
app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('FLASK_SECRET_KEY', 'demo-change-this-secret')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///medshield.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=8)
app.config['SESSION_REFRESH_EACH_REQUEST'] = True

csrf = CSRFProtect(app)
db = SQLAlchemy(app)

login_manager = LoginManager(app)
login_manager.login_view = 'login'

@app.route('/set-language/<language>')
def set_language(language):
    if language in ('en', 'ar'):
        session['language'] = language
    return redirect(url_for('dashboard') if current_user.is_authenticated else url_for('index'))


@app.context_processor
def inject_language():
    return {
        'current_language': session.get('language', 'en'),
        'is_arabic': session.get('language', 'en') == 'ar'
    }

@app.before_request
def enforce_idle_timeout():
    if current_user.is_authenticated:
        now = datetime.utcnow().timestamp()
        last_activity = session.get('last_activity')

        if last_activity and now - last_activity > 600:
            username = current_user.username
            log_event(
                'Session timed out',
                f'User: {username}; idle timeout: 10 minutes'
            )
            logout_user()
            session.clear()
            flash('Your session expired due to 10 minutes of inactivity. Please sign in again.', 'error')
            return redirect(url_for('login'))

        session['last_activity'] = now


# Demo key is stored in a local file for this prototype only. In a real system use a KMS/Vault.
KEY_PATH = 'demo_fernet.key'
if not os.path.exists(KEY_PATH):
    with open(KEY_PATH, 'wb') as f:
        f.write(Fernet.generate_key())

with open(KEY_PATH, 'rb') as f:
    FERNET = Fernet(f.read())

ROLES = ['Admin', 'Doctor', 'Nurse', 'HR', 'Receptionist']


# ==========================================
# Ø¯ÙˆØ§Ù„ Ø§Ù„ØªØ´ÙÙŠØ± ÙˆØ§Ù„ØªØ³Ø¬ÙŠÙ„ ÙˆØ§Ù„ØµÙ„Ø§Ø­ÙŠØ§Øª
# ==========================================
def encrypt(value: str) -> str:
    return FERNET.encrypt((value or '').encode()).decode()


def decrypt(value: str) -> str:
    try:
        return FERNET.decrypt(value.encode()).decode()
    except Exception:
        return '[Unable to decrypt]'


def log_event(action: str, detail: str = '') -> None:
    username = current_user.username if current_user.is_authenticated else 'anonymous'
    role = current_user.role if current_user.is_authenticated else 'none'
    ip_address = request.remote_addr or 'Unknown'
    safe_detail = f'{detail[:220]} | IP: {ip_address}'
    entry = AuditLog(
        username=username,
        role=role,
        action=action,
        detail=safe_detail[:300],
    )
    db.session.add(entry)
    db.session.commit()


def roles_required(*roles):
    def decorator(fn):

        @wraps(fn)
        @login_required
        def wrapped(*args, **kwargs):

            if current_user.role not in roles:
                log_event('Denied access', request.path)
                abort(403)

            return fn(*args, **kwargs)

        return wrapped

    return decorator


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# ==========================================
# Ù†Ù…Ø§Ø°Ø¬ Ù‚Ø§Ø¹Ø¯Ø© Ø§Ù„Ø¨ÙŠØ§Ù†Ø§Øª (Models)
# ==========================================
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(30), nullable=False)
    display_name = db.Column(db.String(100), nullable=False)

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)



class InviteToken(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    token_hash = db.Column(db.String(64), unique=True, nullable=False)
    username = db.Column(db.String(80), nullable=False)
    display_name = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(30), nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    used_at = db.Column(db.DateTime, nullable=True)


class Patient(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name_enc = db.Column(db.Text, nullable=False)
    phone_enc = db.Column(db.Text, nullable=False)
    diagnosis_enc = db.Column(db.Text, nullable=False)
    notes_enc = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Employee(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name_enc = db.Column(db.Text, nullable=False)
    department = db.Column(db.String(100), nullable=False)
    phone_enc = db.Column(db.Text, nullable=False)
    job_title = db.Column(db.String(100), nullable=False)


class AuditLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80))
    role = db.Column(db.String(30))
    action = db.Column(db.String(200))
    detail = db.Column(db.String(300))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)


class LoginAttempt(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    failed_attempts = db.Column(db.Integer, default=0, nullable=False)
    locked_until = db.Column(db.DateTime, nullable=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow)


# ==========================================
# Ù†Ù…Ø§Ø°Ø¬ Ø§Ù„Ø¥Ø¯Ø®Ø§Ù„ (Forms)
# ==========================================
class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Sign in')


class PatientForm(FlaskForm):
    name = StringField('Patient name (demo)', validators=[DataRequired(), Length(max=120)])
    phone = StringField('Phone (demo)', validators=[Length(max=50)])
    diagnosis = StringField('Diagnosis (demo)', validators=[Length(max=200)])
    notes = TextAreaField('Notes (demo)', validators=[Length(max=1000)])
    submit = SubmitField('Save encrypted record')


class EmployeeForm(FlaskForm):
    name = StringField('Employee name (demo)', validators=[DataRequired(), Length(max=120)])
    department = StringField('Department', validators=[DataRequired(), Length(max=100)])
    phone = StringField('Phone (demo)', validators=[Length(max=50)])
    job_title = StringField('Job title', validators=[DataRequired(), Length(max=100)])
    submit = SubmitField('Save')


# ==========================================
# Ø§Ù„Ù…Ø³Ø§Ø±Ø§Øª (Routes)
# ==========================================
@app.route('/')
def index():
    return render_template('index.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()

    if form.validate_on_submit():
        username = form.username.data.strip()[:80]
        now = datetime.utcnow()

        attempt = LoginAttempt.query.filter_by(
            username=username
        ).first()

        # Check whether the account is temporarily locked
        if attempt and attempt.locked_until:
            if attempt.locked_until > now:
                log_event('Login blocked', username)
                flash('Account temporarily locked. Please try again after 15 minutes.', 'error')
                return render_template('login.html', form=form)

            # The lock has expired
            attempt.failed_attempts = 0
            attempt.locked_until = None
            db.session.commit()

        user = User.query.filter_by(username=username).first()

        if user and user.check_password(form.password.data):
            # Reset failed attempts after successful login
            if attempt:
                attempt.failed_attempts = 0
                attempt.locked_until = None
                attempt.updated_at = now
                db.session.commit()

            login_user(user)
            session.permanent = True
            session['last_activity'] = datetime.utcnow().timestamp()
            log_event('Login successful')

            role_pages = {
                'Admin': 'admin_dashboard',
                'Doctor': 'doctor_dashboard',
                'Nurse': 'nurse_dashboard',
                'HR': 'hr_dashboard',
                'Receptionist': 'reception_dashboard'
            }
            return redirect(url_for(role_pages.get(user.role, 'dashboard')))

        # Record failed login attempt
        if not attempt:
            attempt = LoginAttempt(
                username=username,
                failed_attempts=0
            )
            db.session.add(attempt)

        attempt.failed_attempts += 1
        attempt.updated_at = now

        if attempt.failed_attempts >= 5:
            attempt.locked_until = now + timedelta(minutes=15)

        db.session.commit()

        log_event('Login failed', username)

        if attempt.locked_until:
            log_event(
                'Account temporarily locked',
                f'Username: {username}; duration: 15 minutes'
            )

        if attempt.locked_until:
            flash('Account temporarily locked. Please try again after 15 minutes.', 'error')
        else:
            flash('Invalid username or password.', 'error')

    return render_template('login.html', form=form)


@app.route('/logout')
@login_required
def logout():
    log_event('Logout')
    logout_user()
    return redirect(url_for('index'))




# Department-specific dashboards
@app.route('/department/doctor')
@login_required
@roles_required('Doctor')
def doctor_dashboard():
    return render_template('department.html', department='Doctor',
                           description='Patient records, diagnoses and medical notes.',
                           icon='stethoscope')


@app.route('/department/nurse')
@login_required
@roles_required('Nurse')
def nurse_dashboard():
    return render_template('department.html', department='Nursing',
                           description='Patient care and permitted patient information.',
                           icon='heart-pulse')


@app.route('/department/hr')
@login_required
@roles_required('HR')
def hr_dashboard():
    return render_template('department.html', department='Human Resources',
                           description='Employee records and staff information.',
                           icon='users')


@app.route('/department/reception')
@login_required
@roles_required('Receptionist')
def reception_dashboard():
    return render_template('department.html', department='Reception',
                           description='Patient registration and reception tasks.',
                           icon='clipboard-list')

@app.route('/dashboard')
@login_required
def dashboard():
    log_event('Dashboard viewed')
    return render_template(
        'dashboard.html',
        patients=Patient.query.count(),
        employees=Employee.query.count(),
        logs=AuditLog.query.count(),
    )


@app.route('/patients')
@login_required
@roles_required('Admin', 'Doctor', 'Nurse', 'Receptionist')
def patients():
    records = Patient.query.order_by(Patient.id.desc()).all()
    log_event('Patient list viewed')
    can_medical = current_user.role in ['Admin', 'Doctor']

    rows = []
    for patient in records:
        row = {
            'id': patient.id,
            'name': decrypt(patient.name_enc),
            'phone': decrypt(patient.phone_enc),
        }
        if can_medical:
            row['diagnosis'] = decrypt(patient.diagnosis_enc)
            row['notes'] = decrypt(patient.notes_enc)
        rows.append(row)

    return render_template(
        'patients.html',
        rows=rows,
        can_medical=can_medical
    )


@app.route('/patients/add', methods=['GET', 'POST'])
@login_required
@roles_required('Admin', 'Doctor', 'Receptionist')
def add_patient():
    form = PatientForm()
    if form.validate_on_submit():
        can_view_medical = current_user.role in ['Admin', 'Doctor']
        patient = Patient(
            name_enc=encrypt(form.name.data),
            phone_enc=encrypt(form.phone.data),
            diagnosis_enc=encrypt(form.diagnosis.data if can_view_medical else 'Restricted'),
            notes_enc=encrypt(form.notes.data if can_view_medical else 'Restricted'),
        )
        db.session.add(patient)
        db.session.commit()
        log_event('Patient created', f'Patient record ID {patient.id}')
        flash('Demo patient saved with encrypted fields.', 'success')
        return redirect(url_for('patients'))

    return render_template('patient_form.html', form=form)


@app.route('/employees')
@login_required
@roles_required('Admin', 'HR')
def employees():
    rows = Employee.query.all()
    log_event('Employee list viewed')
    return render_template('employees.html', rows=rows, decrypt=decrypt)


@app.route('/employees/add', methods=['GET', 'POST'])
@login_required
@roles_required('Admin', 'HR')
def add_employee():
    form = EmployeeForm()
    if form.validate_on_submit():
        employee = Employee(
            name_enc=encrypt(form.name.data),
            department=form.department.data,
            phone_enc=encrypt(form.phone.data),
            job_title=form.job_title.data,
        )
        db.session.add(employee)
        db.session.commit()
        log_event('Employee created', f'Employee record ID {employee.id}')
        flash('Demo employee saved.', 'success')
        return redirect(url_for('employees'))

    return render_template('employee_form.html', form=form)



# ==========================================
# EMPLOYEE PERMISSIONS - DEMO
# ==========================================
@app.route('/admin/employee-permissions')
@login_required
@roles_required('Admin')
def employee_permissions():

    profiles = {
        'Admin': {
            'department_en': 'Administration',
            'department_ar': 'الإدارة',
            'job_en': 'System Administrator',
            'job_ar': 'مدير النظام',
            'allowed_en': [
                'View patient records and medical information',
                'Add patient records',
                'View and manage employee records',
                'Manage user accounts',
                'View audit logs and security monitoring',
                'Access the privacy center'
            ],
            'allowed_ar': [
                'عرض سجلات المرضى والمعلومات الطبية',
                'إضافة سجلات المرضى',
                'عرض وإدارة سجلات الموظفين',
                'إدارة حسابات المستخدمين',
                'عرض سجلات التدقيق ومراقبة الأمن',
                'الوصول إلى مركز الخصوصية'
            ],
            'denied_en': ['No additional role restriction in this demo'],
            'denied_ar': ['لا توجد قيود إضافية على مستوى الدور في هذا النموذج']
        },
        'Doctor': {
            'department_en': 'Cardiology',
            'department_ar': 'طب القلب',
            'job_en': 'Medical Doctor',
            'job_ar': 'طبيب',
            'allowed_en': [
                'View patient names and phone numbers',
                'View patient diagnoses and medical notes',
                'Add new patient records'
            ],
            'allowed_ar': [
                'عرض أسماء المرضى وأرقام هواتفهم',
                'عرض التشخيص والملاحظات الطبية',
                'إضافة سجلات مرضى جديدة'
            ],
            'denied_en': [
                'Manage employee records',
                'Create or delete user accounts',
                'Access admin monitoring and audit pages',
                'Edit existing patient records (not implemented)'
            ],
            'denied_ar': [
                'إدارة سجلات الموظفين',
                'إنشاء أو حذف حسابات المستخدمين',
                'الوصول إلى صفحات مراقبة المدير والتدقيق',
                'تعديل سجلات المرضى الحالية (غير مطبّق)'
            ]
        },
        'Nurse': {
            'department_en': 'Nursing',
            'department_ar': 'التمريض',
            'job_en': 'Registered Nurse',
            'job_ar': 'ممرض / ممرضة',
            'allowed_en': [
                'View patient names',
                'View patient phone numbers'
            ],
            'allowed_ar': [
                'عرض أسماء المرضى',
                'عرض أرقام هواتف المرضى'
            ],
            'denied_en': [
                'View diagnoses and medical notes',
                'Add or modify patient records',
                'Manage employee records or user accounts',
                'Access admin pages'
            ],
            'denied_ar': [
                'عرض التشخيص والملاحظات الطبية',
                'إضافة أو تعديل سجلات المرضى',
                'إدارة الموظفين أو حسابات المستخدمين',
                'الوصول إلى صفحات المدير'
            ]
        },
        'HR': {
            'department_en': 'Human Resources',
            'department_ar': 'الموارد البشرية',
            'job_en': 'HR Officer',
            'job_ar': 'مسؤول موارد بشرية',
            'allowed_en': [
                'View employee records',
                'Add employee records'
            ],
            'allowed_ar': [
                'عرض سجلات الموظفين',
                'إضافة سجلات الموظفين'
            ],
            'denied_en': [
                'View patient medical records',
                'View diagnoses and medical notes',
                'Manage admin accounts and security monitoring'
            ],
            'denied_ar': [
                'عرض السجلات الطبية للمرضى',
                'عرض التشخيص والملاحظات الطبية',
                'إدارة حسابات المدير ومراقبة الأمن'
            ]
        },
        'Receptionist': {
            'department_en': 'Reception',
            'department_ar': 'الاستقبال',
            'job_en': 'Reception Officer',
            'job_ar': 'موظف استقبال',
            'allowed_en': [
                'View patient names',
                'View patient phone numbers',
                'Add patient registration records'
            ],
            'allowed_ar': [
                'عرض أسماء المرضى',
                'عرض أرقام هواتف المرضى',
                'إضافة سجلات تسجيل المرضى'
            ],
            'denied_en': [
                'View diagnoses and medical notes',
                'Manage employee records',
                'Manage user accounts or access admin pages'
            ],
            'denied_ar': [
                'عرض التشخيص والملاحظات الطبية',
                'إدارة سجلات الموظفين',
                'إدارة حسابات المستخدمين أو الوصول إلى صفحات المدير'
            ]
        }
    }

    accounts = User.query.order_by(User.role.asc(), User.id.asc()).all()
    rows = []

    for account in accounts:
        profile = profiles.get(account.role)
        if not profile:
            continue

        rows.append({
            'code': f"MS-{account.id:04d}",
            'name': account.display_name,
            'username': account.username,
            'role': account.role,
            'department': profile['department_ar'] if session.get('language') == 'ar' else profile['department_en'],
            'job': profile['job_ar'] if session.get('language') == 'ar' else profile['job_en'],
            'allowed': profile['allowed_ar'] if session.get('language') == 'ar' else profile['allowed_en'],
            'denied': profile['denied_ar'] if session.get('language') == 'ar' else profile['denied_en']
        })

    log_event('Employee permissions viewed')
    return render_template('employee_permissions.html', rows=rows)

# ==========================================
# ADMIN DASHBOARD
# ==========================================
@app.route('/admin/dashboard')
@login_required
@roles_required('Admin')
def admin_dashboard():

    patients_count = Patient.query.count()

    employees_count = Employee.query.count()

    users_count = User.query.count()

    logs_count = AuditLog.query.count()

    recent_logs = AuditLog.query.order_by(
        AuditLog.timestamp.desc()
    ).limit(10).all()

    return render_template(
        'admin_dashboard.html',
        patients=patients_count,
        employees=employees_count,
        users=users_count,
        logs=logs_count,
        recent_logs=recent_logs
    )


@app.route('/admin/users')
@login_required
@roles_required('Admin')
def users():
    log_event('User management viewed')
    return render_template('users.html', users=User.query.order_by(User.id).all(), invite_url=session.pop('latest_invite_url', None))


@app.route('/admin/users/add', methods=['POST'])
@login_required
@roles_required('Admin')
def add_user():
    username = request.form.get('username', '').strip()
    name = request.form.get('display_name', '').strip()
    role = request.form.get('role', '')
    password = request.form.get('password', '')

    password_strong = (
        len(password) >= 8
        and any(ch.isupper() for ch in password)
        and any(ch.islower() for ch in password)
        and any(ch.isdigit() for ch in password)
        and any(not ch.isalnum() for ch in password)
    )

    is_valid = (
        bool(username)
        and bool(name)
        and role in ROLES
        and password_strong
        and not User.query.filter_by(username=username).first()
    )

    if is_valid:
        new_user = User(username=username, display_name=name, role=role)
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()
        log_event('User created', username)
        flash('User created', 'success')
    else:
        flash('Invalid input: password must be at least 8 characters and include uppercase, lowercase, number and special character. Username must be unique.', 'error')

    return redirect(url_for('users'))




@app.route('/admin/invitations/create', methods=['POST'])
@login_required
@roles_required('Admin')
def create_invite():
    username = request.form.get('username', '').strip()
    name = request.form.get('display_name', '').strip()
    role = request.form.get('role', '')

    if not username or not name or role not in ['Doctor', 'Nurse', 'HR', 'Receptionist']:
        flash('Invalid invitation details.', 'error')
        return redirect(url_for('users'))

    if User.query.filter_by(username=username).first():
        flash('Username already exists.', 'error')
        return redirect(url_for('users'))

    token = secrets.token_urlsafe(32)
    invitation = InviteToken(
        token_hash=hashlib.sha256(token.encode()).hexdigest(),
        username=username,
        display_name=name,
        role=role,
        expires_at=datetime.utcnow() + timedelta(hours=6)
    )
    db.session.add(invitation)
    db.session.commit()

    session['latest_invite_url'] = url_for('accept_invite', token=token, _external=True)
    log_event('Employee invitation created', username)
    flash('Invitation created. Copy the link below; it expires in 6 hours.', 'success')
    return redirect(url_for('users'))


@app.route('/invite/<token>', methods=['GET', 'POST'])
def accept_invite(token):
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    invitation = InviteToken.query.filter_by(token_hash=token_hash).first()

    if not invitation or invitation.used_at or invitation.expires_at < datetime.utcnow():
        return 'Invitation is invalid, expired, or already used.', 400

    if request.method == 'POST':
        password = request.form.get('password', '')
        strong = (
            len(password) >= 8
            and any(x.isupper() for x in password)
            and any(x.islower() for x in password)
            and any(x.isdigit() for x in password)
            and any(not x.isalnum() for x in password)
        )
        if not strong:
            flash('Password must contain uppercase, lowercase, number and symbol; minimum 8 characters.', 'error')
            return render_template('accept_invite.html', invitation=invitation)

        if User.query.filter_by(username=invitation.username).first():
            return 'Username is already registered.', 400

        user = User(
            username=invitation.username,
            display_name=invitation.display_name,
            role=invitation.role
        )
        user.set_password(password)
        invitation.used_at = datetime.utcnow()
        db.session.add(user)
        db.session.commit()
        log_event('Invitation accepted', invitation.username)
        flash('Account created. You can now log in.', 'success')
        return redirect(url_for('login'))

    return render_template('accept_invite.html', invitation=invitation)


@app.route('/admin/users/<int:user_id>/delete', methods=['POST'])
@login_required
@roles_required('Admin')
def delete_user(user_id):
    user = User.query.get_or_404(user_id)

    if user.id == current_user.id:
        flash('You cannot delete your own account.', 'error')
        return redirect(url_for('users'))

    if user.role == 'Admin' and User.query.filter_by(role='Admin').count() <= 1:
        flash('Cannot delete the last administrator account.', 'error')
        return redirect(url_for('users'))

    username = user.username

    LoginAttempt.query.filter_by(username=username).delete(
        synchronize_session=False
    )

    db.session.delete(user)
    db.session.commit()

    log_event('User account deleted', f'Deleted username: {username}')
    flash('User account deleted successfully.', 'success')
    return redirect(url_for('users'))

@app.route('/admin/security-monitoring')
@login_required
@roles_required('Admin')
def security_monitoring():
    cutoff = datetime.utcnow() - timedelta(hours=24)

    security_actions = [
        'Login failed',
        'Login successful',
        'Login blocked',
        'Account temporarily locked'
    ]

    events = AuditLog.query.filter(
        AuditLog.action.in_(security_actions)
    ).order_by(AuditLog.timestamp.desc()).limit(100).all()

    failed_events = AuditLog.query.filter(
        AuditLog.action == 'Login failed',
        AuditLog.timestamp >= cutoff
    ).order_by(AuditLog.timestamp.desc()).all()

    failure_counts = {}
    for event in failed_events:
        target = (event.detail or 'Unknown').split(' | IP:')[0]
        failure_counts[target] = failure_counts.get(target, 0) + 1

    alerts = [
        {'username': name, 'count': count}
        for name, count in failure_counts.items()
        if count >= 3
    ]

    log_event('Security monitoring viewed')
    return render_template(
        'security_monitoring.html',
        events=events,
        alerts=alerts,
        failed_count=len(failed_events)
    )


@app.route('/admin/audit')
@login_required
@roles_required('Admin')
def audit():
    log_event('Audit log viewed')
    logs = AuditLog.query.order_by(AuditLog.timestamp.desc()).limit(300).all()
    return render_template('audit.html', logs=logs)


@app.route('/privacy-demo', methods=['GET', 'POST'])
@login_required
@roles_required('Admin')
def privacy_demo():
    patient = Patient.query.first()

    encrypted_text = ''
    decrypted_text = ''
    input_text = ''
    operation_message = ''

    if request.method == 'POST':
        operation = request.form.get('operation', '')

        if operation == 'encrypt':
            input_text = request.form.get('plain_text', '')

            if not input_text.strip():
                operation_message = 'Please enter text to encrypt.'

            elif len(input_text) > 5000:
                operation_message = 'Text is too long. Maximum 5000 characters.'

            else:
                encrypted_text = encrypt(input_text)
                operation_message = 'Text encrypted successfully.'
                log_event('Text encrypted using Fernet')

        elif operation == 'decrypt':
            encrypted_input = request.form.get('encrypted_text', '').strip()

            if not encrypted_input:
                operation_message = 'Please enter encrypted text.'

            elif len(encrypted_input) > 10000:
                operation_message = 'Encrypted text is too long.'

            else:
                decrypted_text = decrypt(encrypted_input)

                if decrypted_text == '[Unable to decrypt]':
                    operation_message = 'Decryption failed. Invalid encrypted text or key.'
                    log_event('Text decryption failed')
                else:
                    operation_message = 'Text decrypted successfully.'
                    log_event('Text decrypted using Fernet')

    return render_template(
        'privacy_demo.html',
        p=patient,
        decrypt=decrypt,
        encrypted_text=encrypted_text,
        decrypted_text=decrypted_text,
        input_text=input_text,
        operation_message=operation_message
    )


# ==========================================
# Ù…Ø¹Ø§Ù„Ø¬Ø© Ø§Ù„Ø£Ø®Ø·Ø§Ø¡ (Error Handlers)
# ==========================================
@app.errorhandler(403)
def forbidden(e):
    return render_template('error.html', code=403, message='Access denied. Your role does not permit this action.'), 403


@app.errorhandler(404)
def not_found(e):
    return render_template('error.html', code=404, message='Page not found.'), 404


# ==========================================
# ØªÙ‡ÙŠØ¦Ø© Ø§Ù„Ø¨ÙŠØ§Ù†Ø§Øª Ø§Ù„ØªØ¬Ø±ÙŠØ¨ÙŠØ© ÙˆØªØ´ØºÙŠÙ„ Ø§Ù„ØªØ·Ø¨ÙŠÙ‚
# ==========================================
def seed_demo_data() -> None:
    db.create_all()

    if not User.query.first():
        demo_users = [
            ('admin', 'Admin', 'System Administrator', 'Admin'),
            ('doctor', 'Doctor', 'Demo Doctor', 'Doctor'),
            ('nurse', 'Nurse', 'Demo Nurse', 'Nurse'),
            ('hr', 'HR', 'Demo HR Staff', 'HR'),
            ('reception', 'Receptionist', 'Demo Reception', 'Receptionist'),
        ]
        for uname, pwd, name, role in demo_users:
            user = User(username=uname, display_name=name, role=role)
            user.set_password(pwd)
            db.session.add(user)
        db.session.commit()

    if not Patient.query.first():
        db.session.add(
            Patient(
                name_enc=encrypt('Demo Patient A'),
                phone_enc=encrypt('000-000-0000'),
                diagnosis_enc=encrypt('Sample diagnosis - fictional'),
                notes_enc=encrypt('Synthetic demo data only'),
            )
        )
        db.session.commit()

    first_names = [
        'Ahmed', 'Ali', 'Omar', 'Hassan', 'Hussein', 'Mustafa',
        'Mohammed', 'Yousef', 'Zainab', 'Fatima', 'Maryam',
        'Noor', 'Sara', 'Huda', 'Ruqayya', 'Mariam', 'Layla',
        'Amina', 'Karrar', 'Haider', 'Baqir', 'Alaa', 'Duaa',
        'Zahraa', 'Muntadhar'
    ]
    family_names = [
        'Al-Basri', 'Al-Tamimi', 'Al-Kinani', 'Al-Jubouri',
        'Al-Mousawi', 'Al-Hashemi', 'Al-Saadi', 'Al-Janabi',
        'Al-Rubaie', 'Al-Khafaji', 'Al-Dulaimi', 'Al-Obaidi',
        'Al-Maliki', 'Al-Hilli', 'Al-Amiri', 'Al-Shammari'
    ]
    diagnoses = [
        'Fictional case: seasonal allergy',
        'Fictional case: mild hypertension',
        'Fictional case: routine health check',
        'Fictional case: iron deficiency',
        'Fictional case: type 2 diabetes follow-up',
        'Fictional case: migraine',
        'Fictional case: respiratory infection',
        'Fictional case: vitamin D deficiency',
        'Fictional case: gastritis',
        'Fictional case: back pain assessment',
        'Fictional case: asthma follow-up',
        'Fictional case: general wellness review'
    ]
    departments = [
        'Outpatient Clinic', 'Internal Medicine', 'Cardiology',
        'Dermatology', 'Neurology', 'General Practice'
    ]

    existing = Patient.query.count()
    for number in range(existing, 150):
        first = first_names[number % len(first_names)]
        family = family_names[(number // len(first_names)) % len(family_names)]
        diagnosis = diagnoses[number % len(diagnoses)]
        notes = (
            'Fictional educational record. '
            f'Visit category: {departments[number % len(departments)]}. '
            'No real patient information.'
        )

        db.session.add(Patient(
            name_enc=encrypt(f'{first} {family}'),
            phone_enc=encrypt(f'000-000-{number + 1:04d}'),
            diagnosis_enc=encrypt(diagnosis),
            notes_enc=encrypt(notes)
        ))

    db.session.commit()

    if not Employee.query.first():
        db.session.add(
            Employee(
                name_enc=encrypt('Demo Employee A'),
                department='IT',
                phone_enc=encrypt('0000000000'),
                job_title='Security Analyst',
            )
        )
        db.session.commit()


with app.app_context():
    seed_demo_data()

if __name__ == '__main__':
    app.run(debug=False)


