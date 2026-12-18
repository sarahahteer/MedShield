from pathlib import Path

p = Path("templates/admin_dashboard.html")
s = p.read_text(encoding="utf-8")

s = s.replace(
    '<canvas id="hospitalChart"></canvas>',
    '<canvas id="hospitalChart" data-stats="{{ [patients, employees, users, logs]|tojson }}"></canvas>'
)

s = s.replace(
    '''            labels: [
                "Patients",
                "Employees",
                "Accounts",
                "Security Events"
            ],
            datasets: [{
                label: "System Records",''',
    '''            labels: {{ (["المرضى", "الموظفون", "الحسابات", "الأحداث الأمنية"] if is_arabic else ["Patients", "Employees", "Accounts", "Security Events"])|tojson }},
            datasets: [{
                label: {{ ("سجلات النظام" if is_arabic else "System Records")|tojson }},'''
)

p.write_text(s, encoding="utf-8")
print("Statistics chart connected to database values.")
