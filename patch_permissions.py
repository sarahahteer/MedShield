from pathlib import Path
import shutil
import py_compile
from datetime import datetime

app_path = Path("app.py")
base_path = Path("templates/base.html")
template_path = Path("templates/employee_permissions.html")

# Backups
stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
shutil.copy2(app_path, Path(f"app.py.backup_permissions_{stamp}"))
shutil.copy2(base_path, Path(f"templates/base.html.backup_permissions_{stamp}"))

app = app_path.read_text(encoding="utf-8")

if "def employee_permissions():" in app:
    raise SystemExit("STOP: Employee Permissions route already exists.")

marker = "# ==========================================\n# ADMIN DASHBOARD"
if marker not in app:
    raise SystemExit("STOP: Admin Dashboard marker not found. No changes made.")

route = r'''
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
'''

app = app.replace(marker, route + "\n" + marker, 1)
app_path.write_text(app, encoding="utf-8")

# Add admin-only sidebar link
base = base_path.read_text(encoding="utf-8")
if "url_for('employee_permissions')" not in base:
    start = base.find('<a href="{{ url_for(\'privacy_demo\') }}">')
    if start == -1:
        raise SystemExit("STOP: Privacy Center sidebar link not found.")
    end = base.find('</a>', start)
    if end == -1:
        raise SystemExit("STOP: Privacy Center link closing tag not found.")
    end += len('</a>')

    new_link = '''
        
        <a href="{{ url_for('employee_permissions') }}">
            <i class="bi bi-person-lock"></i>
            <span>{{ 'صلاحيات الموظفين' if is_arabic else 'Employee Permissions' }}</span>
        </a>'''
    base = base[:end] + new_link + base[end:]
    base_path.write_text(base, encoding="utf-8")

template = r'''{% extends 'base.html' %}

{% block heading %}
{{ 'صلاحيات الموظفين' if is_arabic else 'Employee Permissions' }}
{% endblock %}

{% block content %}

<div class="surface mb-4">
    <div class="d-flex align-items-center gap-3 mb-3">
        <div class="stat-icon mb-0">
            <i class="bi bi-shield-lock"></i>
        </div>
        <div>
            <h4 class="section-title mb-1">
                {{ 'إدارة صلاحيات الوصول' if is_arabic else 'Access Permissions Overview' }}
            </h4>
            <p class="text-muted small mb-0">
                {{ 'عرض الحسابات التجريبية والصلاحيات المرتبطة بكل دور وظيفي.' if is_arabic else 'Demo accounts and permissions assigned to each role.' }}
            </p>
        </div>
    </div>

    <div class="alert alert-info mb-0">
        <i class="bi bi-info-circle"></i>
        {{ 'هذه بيانات تجريبية. الصلاحيات المعروضة مرتبطة بالدور الوظيفي في النظام، وليست صلاحيات منفصلة لكل شخص.' if is_arabic else 'Demo data. Permissions are assigned by role, not individually to each employee.' }}
    </div>
</div>

<div class="surface">
    <div class="d-flex justify-content-between align-items-center mb-3">
        <h5 class="section-title mb-0">
            {{ 'حسابات الموظفين' if is_arabic else 'Employee Accounts' }}
        </h5>
        <span class="role-pill">{{ rows|length }} {{ 'حساب' if is_arabic else 'accounts' }}</span>
    </div>

    {% for item in rows %}
    <div class="border rounded-3 p-3 mb-3">
        <div class="d-flex flex-wrap justify-content-between gap-2 mb-3">
            <div>
                <h5 class="mb-1">{{ item.name }}</h5>
                <div class="small text-muted">
                    {{ item.code }} · @{{ item.username }}
                </div>
            </div>
            <span class="role-pill">{{ item.role }}</span>
        </div>

        <div class="row g-2 mb-3">
            <div class="col-md-6">
                <div class="small text-muted">
                    {{ 'القسم' if is_arabic else 'Department' }}
                </div>
                <strong>{{ item.department }}</strong>
            </div>
            <div class="col-md-6">
                <div class="small text-muted">
                    {{ 'المسمى الوظيفي' if is_arabic else 'Job Title' }}
                </div>
                <strong>{{ item.job }}</strong>
            </div>
        </div>

        <div class="row g-3">
            <div class="col-md-6">
                <div class="p-3 rounded-3 h-100" style="background:#EAF7F2">
                    <h6 class="text-success">
                        <i class="bi bi-check-circle"></i>
                        {{ 'الصلاحيات المسموحة' if is_arabic else 'Allowed Permissions' }}
                    </h6>
                    <ul class="small mb-0">
                        {% for permission in item.allowed %}
                        <li class="mb-1">{{ permission }}</li>
                        {% endfor %}
                    </ul>
                </div>
            </div>

            <div class="col-md-6">
                <div class="p-3 rounded-3 h-100" style="background:#FFF1F0">
                    <h6 class="text-danger">
                        <i class="bi bi-x-circle"></i>
                        {{ 'الصلاحيات الممنوعة' if is_arabic else 'Restricted Permissions' }}
                    </h6>
                    <ul class="small mb-0">
                        {% for permission in item.denied %}
                        <li class="mb-1">{{ permission }}</li>
                        {% endfor %}
                    </ul>
                </div>
            </div>
        </div>
    </div>
    {% else %}
    <p class="text-muted text-center py-4">
        {{ 'لا توجد حسابات وظيفية لعرضها.' if is_arabic else 'No employee accounts found.' }}
    </p>
    {% endfor %}
</div>

{% endblock %}
'''

template_path.write_text(template, encoding="utf-8")

py_compile.compile(str(app_path), doraise=True)
print("SUCCESS: Employee Permissions page created.")
print("SUCCESS: Admin sidebar link added.")
print("SUCCESS: app.py syntax check passed.")
print("Existing database and encryption key were not modified.")
print("Restart Flask and sign in as Admin.")
