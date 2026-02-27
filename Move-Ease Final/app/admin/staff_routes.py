from flask import render_template, request, redirect, flash, session, url_for, make_response
from app.models import Staff, Booking, BookingStaff, Customer, Review, db
from . import staff_bp

@staff_bp.route('/dashboard')
def dashboard():
    if 'staff_id' not in session:
        flash("Please log in first.", "warning")
        return redirect(url_for('auth.staff_login'))
    
    staff_id = session['staff_id']
    
    # Get bookings assigned to this staff member
    assigned_bookings = db.session.query(Booking).join(BookingStaff).join(Customer).filter(
        BookingStaff.StaffID == staff_id
    ).all()
    
    response = make_response(render_template('staff/dashboard.html', bookings=assigned_bookings))
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, post-check=0, pre-check=0, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '-1'
    return response

@staff_bp.route('/pending_task')
def pending_task():
    if 'staff_id' not in session:
        flash("Please log in first.", "warning")
        return redirect(url_for('auth.staff_login'))
    # Logic for pending tasks? Original code just rendered template.
    # Assuming pending takes from dashboard assigned bookings?
    return render_template('staff/pending_task.html')

@staff_bp.route('/complete_task')
def complete_task():
    if 'staff_id' not in session:
        flash("Please log in first.", "warning")
        return redirect(url_for('auth.staff_login'))
    return render_template('staff/complete_task.html')

@staff_bp.route('/staff_review')
def staff_review():
    if 'staff_id' not in session:
        flash("Please log in first.", "warning")
        return redirect(url_for('auth.staff_login'))
    
    staff_id = session['staff_id']
    
    # Get reviews for this staff member
    staff_reviews = db.session.query(Review).join(Booking).join(Customer).filter(
        Review.StaffID == staff_id
    ).order_by(Review.ReviewDate.desc()).all()
    
    return render_template('staff/staff_review.html', reviews=staff_reviews)

@staff_bp.route('/booking_reviews/<int:booking_id>')
def booking_reviews(booking_id):
    if 'staff_id' not in session:
        flash("Please log in first.", "warning")
        return redirect(url_for('auth.staff_login'))
    
    staff_id = session['staff_id']
    
    # Get only reviews for this staff member on this booking
    booking_reviews = db.session.query(Review).join(Booking).join(Customer).filter(
        Review.BookingID == booking_id,
        Review.StaffID == staff_id
    ).order_by(Review.ReviewType, Review.ReviewDate.desc()).all()
    
    booking = Booking.query.get_or_404(booking_id)
    
    return render_template('staff/booking_reviews.html', reviews=booking_reviews, booking=booking)
