from flask import render_template, request, redirect, flash, session, url_for
from werkzeug.security import generate_password_hash, check_password_hash
from app.models import Customer, Admin, TruckOwner, Staff, db
from app.utils import send_email
from app.token import generate_reset_token, verify_reset_token
from . import auth_bp
import random

# --- Customer Authentication ---

@auth_bp.route('/customer/signup', methods=['GET', 'POST'])
def customer_signup():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        phone = request.form.get('phone')
        address = request.form.get('address')
        cnic = request.form.get('cnic')

        if Customer.query.filter_by(Email=email).first():
            flash("Email already exists.", "danger")
            return render_template('auth/customer_signup.html')
        
        if Customer.query.filter_by(Phone=phone).first():
            flash("Phone number already exists.", "danger")
            return render_template('auth/customer_signup.html')

        if Customer.query.filter_by(Cnic=cnic).first():
            flash("CNIC already exists.", "danger")
            return render_template('auth/customer_signup.html')

        verification_code = str(random.randint(100000, 999999))
        session['temp_customer'] = {
            'name': name,
            'email': email,
            'password': generate_password_hash(password),
            'phone': phone,
            'address': address,
            'cnic': cnic,
            'code': verification_code
        }

        if send_email("Email Verification Code", [email], f"Your verification code is: {verification_code}"):
            flash("A verification code has been sent to your email.", "info")
            return redirect(url_for('auth.customer_verify_email'))
        else:
            flash("Failed to send email.", "danger")

    return render_template('auth/customer_signup.html')

@auth_bp.route('/customer/verify', methods=['GET', 'POST'])
def customer_verify_email():
    if request.method == 'POST':
        entered_code = request.form.get('code')
        temp_data = session.get('temp_customer')

        if not temp_data:
            flash("Session expired. Please sign up again.", "danger")
            return redirect(url_for('auth.customer_signup'))

        if entered_code == temp_data['code']:
            try:
                new_customer = Customer(
                    name=temp_data['name'],
                    email=temp_data['email'],
                    password=temp_data['password'],
                    phone=temp_data['phone'],
                    address=temp_data['address'],
                    cnic=temp_data['cnic']
                )
                db.session.add(new_customer)
                db.session.commit()
                session.pop('temp_customer')

                flash("Email verified! You have successfully signed up. Please log in.", "success")
                return redirect(url_for('auth.customer_login'))
            except Exception as e:
                db.session.rollback()
                flash(f"Database error: {str(e)}", "danger")
        else:
            flash("Invalid verification code.", "danger")

    return render_template('auth/verify_email.html', type='customer')

@auth_bp.route('/customer/login', methods=['GET', 'POST'])
def customer_login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        customer = Customer.query.filter_by(Email=email).first()
        if customer and check_password_hash(customer.Password, password):
            session['customer_id'] = customer.CustomerID
            session['customer_name'] = customer.Name
            return redirect(url_for('customer.dashboard')) 
        else:
            flash("Invalid email or password.", "danger")

    return render_template('auth/customer_login.html')

@auth_bp.route('/customer/logout')
def customer_logout():
    session.clear()
    return redirect(url_for('index'))

@auth_bp.route('/customer/forgot_password', methods=['GET', 'POST'])
def customer_forgot_password():
    if request.method == 'POST':
        email = request.form.get('email')
        user = Customer.query.filter_by(Email=email).first()
        if user:
            token = generate_reset_token(user.Email)
            reset_link = url_for('auth.customer_reset_password', token=token, _external=True)
            if send_email('Password Reset Link', [user.Email], f'Click the link to reset your password: {reset_link}'):
                flash('A reset link has been sent to your email.', 'success')
            else:
                flash('Failed to send email.', 'danger')
        else:
            flash('Email not found.', 'danger')
    return render_template('auth/customer_forgot_password.html', type='customer')

@auth_bp.route('/customer/reset_password/<token>', methods=['GET', 'POST'])
def customer_reset_password(token):
    email = verify_reset_token(token)
    if not email:
        flash('The reset link is invalid or has expired.', 'danger')
        return redirect(url_for('auth.customer_forgot_password'))

    if request.method == 'POST':
        password = request.form.get('password')
        confirm = request.form.get('confirm_password')

        if password != confirm:
            flash('Passwords do not match.', 'danger')
            return redirect(request.url)

        user = Customer.query.filter_by(Email=email).first()
        if user:
            user.Password = generate_password_hash(password)
            db.session.commit()
            flash('Password updated successfully. Please login.', 'success')
            return redirect(url_for('auth.customer_login'))

    return render_template('auth/customer_reset_password.html', type='customer')


# --- Admin Authentication ---

@auth_bp.route('/admin/signup', methods=['GET', 'POST'])
def admin_signup():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')

        if Admin.query.filter_by(Email=email).first():
            flash("Email already exists.", "danger")
            return render_template('auth/admin_signup.html')

        verification_code = str(random.randint(100000, 999999))
        session['temp_admin'] = {
            'name': name,
            'email': email,
            'password': generate_password_hash(password),
            'code': verification_code
        }

        if send_email("Admin Email Verification Code", [email], f"Your verification code is: {verification_code}"):
            flash("A verification code has been sent to your email.", "info")
            return redirect(url_for('auth.admin_verify_email'))
        else:
            flash("Failed to send email.", "danger")

    return render_template('auth/admin_signup.html')

@auth_bp.route('/admin/verify', methods=['GET', 'POST'])
def admin_verify_email():
    if request.method == 'POST':
        entered_code = request.form.get('code')
        temp_data = session.get('temp_admin')

        if not temp_data:
            flash("Session expired. Please sign up again.", "danger")
            return redirect(url_for('auth.admin_signup'))

        if entered_code == temp_data['code']:
            try:
                new_admin = Admin(
                    name=temp_data['name'],
                    email=temp_data['email'],
                    password=temp_data['password']
                )
                db.session.add(new_admin)
                db.session.commit()
                session.pop('temp_admin')

                flash("Email verified! Signup complete. Please login.", "success")
                return redirect(url_for('auth.admin_login'))
            except Exception as e:
                db.session.rollback()
                flash(f"Database error: {str(e)}", "danger")
        else:
            flash("Invalid verification code.", "danger")

    return render_template('auth/verify_email.html', type='admin')

@auth_bp.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        admin = Admin.query.filter_by(Email=email).first()
        if admin and check_password_hash(admin.Password, password):
            session['admin_id'] = admin.AdminID
            return redirect(url_for('admin.dashboard'))
        else:
            flash("Invalid email or password.", "danger")

    return render_template('auth/admin_login.html')

@auth_bp.route('/admin/logout')
def admin_logout():
    session.pop('admin_id', None)
    return redirect(url_for('auth.admin_login'))

@auth_bp.route('/admin/forgot_password', methods=['GET', 'POST'])
def admin_forgot_password():
    if request.method == 'POST':
        email = request.form.get('email')
        admin = Admin.query.filter_by(Email=email).first()
        if admin:
            token = generate_reset_token(admin.Email)
            reset_link = url_for('auth.admin_reset_password', token=token, _external=True)
            if send_email('Password Reset Link', [admin.Email], f'Click the link to reset your password: {reset_link}'):
                flash('A reset link has been sent to your email.', 'success')
            else:
                flash('Failed to send email.', 'danger')
        else:
            flash('Email not found.', 'danger')
    return render_template('auth/admin_forgot_password.html', type='admin')

@auth_bp.route('/admin/reset_password/<token>', methods=['GET', 'POST'])
def admin_reset_password(token):
    email = verify_reset_token(token)
    if not email:
        flash('The reset link is invalid or has expired.', 'danger')
        return redirect(url_for('auth.admin_forgot_password'))

    if request.method == 'POST':
        password = request.form.get('password')
        confirm = request.form.get('confirm_password')

        if password != confirm:
            flash('Passwords do not match.', 'danger')
            return redirect(request.url)

        admin = Admin.query.filter_by(Email=email).first()
        if admin:
            admin.Password = generate_password_hash(password)
            db.session.commit()
            flash('Password updated successfully. Please login.', 'success')
            return redirect(url_for('auth.admin_login'))

    return render_template('auth/admin_reset_password.html', type='admin')


# --- Truck Owner Authentication ---

@auth_bp.route('/truck_owner/signup', methods=['GET', 'POST'])
def truck_owner_signup():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        phone = request.form.get('phone')
        cnic = request.form.get('cnic')

        if TruckOwner.query.filter_by(Email=email).first():
            flash("Email already exists.", "danger")
            return render_template('auth/truck_owner_signup.html')
        
        if TruckOwner.query.filter_by(Phone=phone).first():
            flash("Phone number already exists.", "danger")
            return render_template('auth/truck_owner_signup.html')

        if TruckOwner.query.filter_by(CNIC=cnic).first():
            flash("CNIC already exists.", "danger")
            return render_template('auth/truck_owner_signup.html')

        verification_code = str(random.randint(100000, 999999))
        session['temp_truck_owner'] = {
            'name': name,
            'email': email,
            'password': generate_password_hash(password),
            'phone': phone,
            'cnic': cnic,
            'code': verification_code
        }

        if send_email("Email Verification Code", [email], f"Your verification code is: {verification_code}"):
            flash("A verification code has been sent to your email.", "info")
            return redirect(url_for('auth.truck_owner_verify_email'))
        else:
            flash("Failed to send email.", "danger")

    return render_template('auth/truck_owner_signup.html')

@auth_bp.route('/truck_owner/verify', methods=['GET', 'POST'])
def truck_owner_verify_email():
    if request.method == 'POST':
        entered_code = request.form.get('code')
        temp_data = session.get('temp_truck_owner')

        if not temp_data:
            flash("Session expired. Please sign up again.", "danger")
            return redirect(url_for('auth.truck_owner_signup'))

        if entered_code == temp_data['code']:
            try:
                new_owner = TruckOwner(
                    name=temp_data['name'],
                    email=temp_data['email'],
                    password=temp_data['password'],
                    phone=temp_data['phone'],
                    cnic=temp_data['cnic']
                )
                db.session.add(new_owner)
                db.session.commit()
                session.pop('temp_truck_owner')

                flash("Email verified! You have successfully signed up. Please log in.", "success")
                return redirect(url_for('auth.truck_owner_login'))
            except Exception as e:
                db.session.rollback()
                flash(f"Database error: {str(e)}", "danger")
        else:
            flash("Invalid verification code.", "danger")

    return render_template('auth/verify_email.html', type='truck_owner')

@auth_bp.route('/truck_owner/login', methods=['GET', 'POST'])
def truck_owner_login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        owner = TruckOwner.query.filter_by(Email=email).first()
        if owner and check_password_hash(owner.Password, password):
            session['truck_owner_id'] = owner.TruckOwnerID
            session['truck_owner_name'] = owner.Name
            return redirect(url_for('customer.truck_owner_dashboard'))
        else:
            flash("Invalid email or password.", "danger")

    return render_template('auth/truck_owner_login.html')

@auth_bp.route('/truck_owner/logout')
def truck_owner_logout():
    session.clear()
    return redirect(url_for('index'))

@auth_bp.route('/truck_owner/forgot_password', methods=['GET', 'POST'])
def truck_owner_forgot_password():
    if request.method == 'POST':
        email = request.form.get('email')
        owner = TruckOwner.query.filter_by(Email=email).first()
        if owner:
            token = generate_reset_token(owner.Email)
            reset_link = url_for('auth.truck_owner_reset_password', token=token, _external=True)
            if send_email('Password Reset Link', [owner.Email], f'Click the link to reset your password: {reset_link}'):
                flash('A reset link has been sent to your email.', 'success')
            else:
                flash('Failed to send email.', 'danger')
        else:
            flash('Email not found.', 'danger')
    return render_template('auth/truck_owner_forgot_password.html', type='truck_owner')

@auth_bp.route('/truck_owner/reset_password/<token>', methods=['GET', 'POST'])
def truck_owner_reset_password(token):
    email = verify_reset_token(token)
    if not email:
        flash('The reset link is invalid or has expired.', 'danger')
        return redirect(url_for('auth.truck_owner_forgot_password'))

    if request.method == 'POST':
        password = request.form.get('password')
        confirm = request.form.get('confirm_password')

        if password != confirm:
            flash('Passwords do not match.', 'danger')
            return redirect(request.url)

        owner = TruckOwner.query.filter_by(Email=email).first()
        if owner:
            owner.Password = generate_password_hash(password)
            db.session.commit()
            flash('Password updated successfully. Please login.', 'success')
            return redirect(url_for('auth.truck_owner_login'))

    return render_template('auth/truck_owner_reset_password.html', type='truck_owner')


# --- Staff Authentication ---

@auth_bp.route('/staff/signup', methods=['GET', 'POST'])
def staff_signup():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        phone = request.form.get('phone')
        cnic = request.form.get('cnic')

        if Staff.query.filter_by(Email=email).first():
            flash("Email already exists.", "danger")
            return render_template('auth/staff_signup.html')
        
        if Staff.query.filter_by(Phone=phone).first():
            flash("Phone number already exists.", "danger")
            return render_template('auth/staff_signup.html')

        if Staff.query.filter_by(CNIC=cnic).first():
            flash("CNIC already exists.", "danger")
            return render_template('auth/staff_signup.html')

        verification_code = str(random.randint(100000, 999999))
        session['temp_staff'] = {
            'name': name,
            'email': email,
            'password': generate_password_hash(password),
            'phone': phone,
            'cnic': cnic,
            'code': verification_code
        }

        if send_email("Email Verification Code", [email], f"Your verification code is: {verification_code}"):
            flash("A verification code has been sent to your email.", "info")
            return redirect(url_for('auth.staff_verify_email'))
        else:
            flash("Failed to send email.", "danger")

    return render_template('auth/staff_signup.html')

@auth_bp.route('/staff/verify', methods=['GET', 'POST'])
def staff_verify_email():
    if request.method == 'POST':
        entered_code = request.form.get('code')
        temp_data = session.get('temp_staff')

        if not temp_data:
            flash("Session expired. Please sign up again.", "danger")
            return redirect(url_for('auth.staff_signup'))

        if entered_code == temp_data['code']:
            try:
                new_staff = Staff(
                    name=temp_data['name'],
                    email=temp_data['email'],
                    password=temp_data['password'],
                    phone=temp_data['phone'],
                    cnic=temp_data['cnic']
                )
                db.session.add(new_staff)
                db.session.commit()
                session.pop('temp_staff')

                flash("Email verified! Signup complete. Please login.", "success")
                return redirect(url_for('auth.staff_login'))
            except Exception as e:
                db.session.rollback()
                flash(f"Database error: {str(e)}", "danger")
        else:
            flash("Invalid verification code.", "danger")

    return render_template('auth/verify_email.html', type='staff')

@auth_bp.route('/staff/login', methods=['GET', 'POST'])
def staff_login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        staff = Staff.query.filter_by(Email=email).first()
        if staff:
            if staff.Status != 'Active':
                flash("Admin approval required to proceed.", "danger")
            elif check_password_hash(staff.Password, password):
                session['staff_id'] = staff.StaffID
                return redirect(url_for('staff.dashboard')) # Pointing to staff bp (need to register)
            else:
                flash("Invalid email or password.", "danger")
        else:
            flash("Invalid email or password.", "danger")

    return render_template('auth/staff_login.html')

@auth_bp.route('/staff/logout')
def staff_logout():
    session.pop('staff_id', None)
    return redirect(url_for('auth.staff_login'))

@auth_bp.route('/staff/forgot_password', methods=['GET', 'POST'])
def staff_forgot_password():
    if request.method == 'POST':
        email = request.form.get('email')
        staff = Staff.query.filter_by(Email=email).first()
        if staff:
            token = generate_reset_token(staff.Email)
            reset_link = url_for('auth.staff_reset_password', token=token, _external=True)
            if send_email('Password Reset Link', [staff.Email], f'Click the link to reset your password: {reset_link}'):
                flash('A reset link has been sent to your email.', 'success')
            else:
                flash('Failed to send email.', 'danger')
        else:
            flash('Email not found.', 'danger')
    return render_template('auth/staff_forgot_password.html', type='staff')

@auth_bp.route('/staff/reset_password/<token>', methods=['GET', 'POST'])
def staff_reset_password(token):
    email = verify_reset_token(token)
    if not email:
        flash('The reset link is invalid or has expired.', 'danger')
        return redirect(url_for('auth.staff_forgot_password'))

    if request.method == 'POST':
        password = request.form.get('password')
        confirm = request.form.get('confirm_password')

        if password != confirm:
            flash('Passwords do not match.', 'danger')
            return redirect(request.url)

        staff = Staff.query.filter_by(Email=email).first()
        if staff:
            staff.Password = generate_password_hash(password)
            db.session.commit()
            flash('Password updated successfully. Please login.', 'success')
            return redirect(url_for('auth.staff_login'))

    return render_template('auth/staff_reset_password.html', type='staff')
