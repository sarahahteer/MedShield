from pathlib import Path

path = Path("app.py")
source = path.read_text(encoding="utf-8")

old = """@app.route('/privacy-demo')
@login_required
@roles_required('Admin')
def privacy_demo():
    patient = Patient.query.first()
    return render_template('privacy_demo.html', p=patient, decrypt=decrypt)
"""

new = """@app.route('/privacy-demo', methods=['GET', 'POST'])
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
"""

if old not in source:
    raise SystemExit("ERROR: The original privacy-demo route was not found. No changes made.")

path.write_text(source.replace(old, new, 1), encoding="utf-8")
print("SUCCESS: Privacy encryption/decryption route updated.")
