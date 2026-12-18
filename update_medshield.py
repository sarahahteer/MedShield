from pathlib import Path

p = Path("app.py")
s = p.read_text(encoding="utf-8")

# Language selection
anchor = "login_manager.login_view = 'login'"
language_code = '''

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
'''

if 'def set_language(language):' not in s:
    assert anchor in s
    s = s.replace(anchor, anchor + language_code, 1)

# Secure patient presentation
old_route = '''def patients():
    rows = Patient.query.order_by(Patient.id.desc()).all()
    log_event('Patient list viewed')
    can_medical = current_user.role in ['Admin', 'Doctor']
    return render_template('patients.html', rows=rows, decrypt=decrypt, can_medical=can_medical)
'''

new_route = '''def patients():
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
'''

if new_route not in s:
    assert old_route in s
    s = s.replace(old_route, new_route, 1)

# Add fictional patients until the database contains at least 150
old_seed = '''    if not Patient.query.first():
        db.session.add(
            Patient(
                name_enc=encrypt('Demo Patient A'),
                phone_enc=encrypt('0000000000'),
                diagnosis_enc=encrypt('Sample diagnosis - fictional'),
                notes_enc=encrypt('Synthetic demo data only'),
            )
        )
        db.session.commit()
'''

new_seed = '''    if not Patient.query.first():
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
'''

if new_seed not in s:
    assert old_seed in s
    s = s.replace(old_seed, new_seed, 1)

p.write_text(s, encoding="utf-8")
print("MedShield app.py updated successfully.")
