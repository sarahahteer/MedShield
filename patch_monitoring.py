from pathlib import Path

app_path = Path("app.py")
base_path = Path("templates/base.html")

app = app_path.read_text(encoding="utf-8-sig")
base = base_path.read_text(encoding="utf-8-sig")

old_log = """def log_event(action: str, detail: str = '') -> None:
    username = current_user.username if current_user.is_authenticated else 'anonymous'
    role = current_user.role if current_user.is_authenticated else 'none'
    entry = AuditLog(
        username=username,
        role=role,
        action=action,
        detail=detail[:300],
    )
    db.session.add(entry)
    db.session.commit()
"""

new_log = """def log_event(action: str, detail: str = '') -> None:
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
"""

if old_log not in app:
    raise SystemExit("STOP: log_event block not found. No app.py changes made.")

route_anchor = "@app.route('/admin/audit')"
monitor_route = """@app.route('/admin/security-monitoring')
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


"""

if route_anchor not in app:
    raise SystemExit("STOP: audit route anchor not found. No app.py changes made.")

if "def security_monitoring():" not in app:
    app = app.replace(old_log, new_log, 1)
    app = app.replace(route_anchor, monitor_route + route_anchor, 1)

nav_anchor = """        <a href="{{ url_for('privacy_demo') }}">"""
nav_link = """        <a href="{{ url_for('security_monitoring') }}">
            <i class="bi bi-shield-exclamation"></i>
            <span>{{ 'مراقبة الأمان' if is_arabic else 'Security Monitoring' }}</span>
        </a>

"""
if nav_anchor not in base:
    raise SystemExit("STOP: navigation anchor not found. app.py was not saved.")

if "url_for('security_monitoring')" not in base:
    base = base.replace(nav_anchor, nav_link + nav_anchor, 1)

template = """{% extends 'base.html' %}
{% block content %}

<div class="d-flex justify-content-between align-items-center flex-wrap gap-2 mb-4">
    <div>
        <h2><i class="bi bi-shield-check"></i> Security Monitoring</h2>
        <p class="text-muted mb-0">Login activity and suspicious access attempts</p>
    </div>
    <span class="badge bg-secondary">Last 100 events</span>
</div>

<div class="row g-3 mb-4">
    <div class="col-md-6">
        <div class="card p-3 h-100">
            <div class="text-muted">Failed login attempts (24 hours)</div>
            <h2 class="text-danger mb-0">{{ failed_count }}</h2>
        </div>
    </div>
    <div class="col-md-6">
        <div class="card p-3 h-100">
            <div class="text-muted">Accounts requiring attention</div>
            <h2 class="text-warning mb-0">{{ alerts|length }}</h2>
        </div>
    </div>
</div>

<div class="card p-3 mb-4">
    <h5 class="mb-3">Suspicious Activity Alerts</h5>
    {% for alert in alerts %}
        <div class="alert alert-warning mb-2">
            <strong>{{ alert.username }}</strong> had
            <strong>{{ alert.count }}</strong> failed login attempts in the last 24 hours.
        </div>
    {% else %}
        <div class="alert alert-success mb-0">
            No accounts reached the alert threshold in the last 24 hours.
        </div>
    {% endfor %}
</div>

<div class="card p-3">
    <h5 class="mb-3">Recent Login Events</h5>
    <div class="table-responsive">
        <table class="table table-hover align-middle">
            <thead>
                <tr>
                    <th>Time (UTC)</th>
                    <th>Account</th>
                    <th>Event</th>
                    <th>Details / IP Address</th>
                </tr>
            </thead>
            <tbody>
                {% for event in events %}
                <tr>
                    <td>{{ event.timestamp.strftime('%Y-%m-%d %H:%M:%S') if event.timestamp else '-' }}</td>
                    <td>{{ event.username or 'Unknown' }}</td>
                    <td>
                        {% if event.action == 'Login failed' %}
                            <span class="badge bg-danger">Login Failed</span>
                        {% elif event.action == 'Login successful' %}
                            <span class="badge bg-success">Login Successful</span>
                        {% elif event.action == 'Account temporarily locked' or event.action == 'Login blocked' %}
                            <span class="badge bg-warning text-dark">{{ event.action }}</span>
                        {% else %}
                            <span class="badge bg-secondary">{{ event.action }}</span>
                        {% endif %}
                    </td>
                    <td>{{ event.detail or '-' }}</td>
                </tr>
                {% else %}
                <tr><td colspan="4" class="text-center text-muted">No login events recorded yet.</td></tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</div>

{% endblock %}
"""

app_path.write_text(app, encoding="utf-8")
base_path.write_text(base, encoding="utf-8")
Path("templates/security_monitoring.html").write_text(template, encoding="utf-8")

print("SUCCESS: Security Monitoring installed.")
