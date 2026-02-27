from flask import render_template, request, redirect, flash, session, url_for, make_response, current_app, jsonify
import os
from app.models import Customer, TruckOwner, Staff, Admin, Truck, Booking, Payment, BookingStaff, BookingTruck, Tracking, Review, TruckAvailability, BookingTruckRequirement, TruckPricing, db
from app.utils import send_email
from . import admin_bp
from datetime import datetime, timedelta
import uuid

@admin_bp.route('/dashboard')
def dashboard():
    if 'admin_id' not in session:
        flash("Please log in first.", "warning")
        return redirect(url_for('auth.admin_login'))

    # Get counts for dashboard stats
    customer_count = Customer.query.count()
    truckowner_count = TruckOwner.query.count()
    booking_count = Booking.query.count()
    
    # Calculate total revenue
    total_revenue = db.session.query(db.func.sum(Payment.Amount)).scalar() or 0
    total_revenue = f"{total_revenue:.1f}k" if total_revenue >= 1000 else str(int(total_revenue))
    
    # Chart data
    pending_count = Booking.query.filter_by(Status='Pending').count()
    completed_count = Booking.query.filter_by(Status='Completed').count()
    avg_rating = db.session.query(db.func.avg(Review.Rating)).scalar() or 0
    avg_rating = round(float(avg_rating), 1) if avg_rating else 0
    
    # Get recent reviews
    recent_reviews = db.session.query(Review, Customer, Booking).join(
        Customer, Review.CustomerID == Customer.CustomerID
    ).join(
        Booking, Review.BookingID == Booking.BookingID
    ).order_by(Review.ReviewDate.desc()).limit(5).all()

    response = make_response(render_template('admin/dashboard.html',
                                           customer_count=customer_count,
                                           truckowner_count=truckowner_count,
                                           booking_count=booking_count,
                                           total_revenue=total_revenue,
                                           pending_count=pending_count,
                                           completed_count=completed_count,
                                           avg_rating=avg_rating,
                                           recent_reviews=recent_reviews))
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, post-check=0, pre-check=0, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '-1'
    return response

# --- Staff Management ---
@admin_bp.route('/staff')
def staff_list():
    if 'admin_id' not in session:
        return redirect(url_for('auth.admin_login'))
    staff_members = Staff.query.filter(Staff.Status.in_(['Active', 'On Leave'])).all()
    return render_template('admin/staff_list.html', staff=staff_members)

@admin_bp.route('/staff/inactive')
def staff_inactive_list():
    if 'admin_id' not in session:
        return redirect(url_for('auth.admin_login'))
    inactive_staff = Staff.query.filter_by(Status='Inactive').all()
    return render_template('admin/staff_inactive_list.html', staff=inactive_staff)

@admin_bp.route('/staff/approve/<int:staff_id>', methods=['POST'])
def approve_staff(staff_id):
    if 'admin_id' not in session:
        return redirect(url_for('auth.admin_login'))
    staff = Staff.query.get_or_404(staff_id)
    if staff.Status == 'Inactive':
        staff.Status = 'Active'
        db.session.commit()
        flash(f'Staff member {staff.Name} approved successfully.', 'success')
    else:
        flash('Staff member is already active or not eligible for approval.', 'warning')
    return redirect(url_for('admin.staff_inactive_list'))

@admin_bp.route('/staff/<int:id>')
def staff_detail(id):
    if 'admin_id' not in session:
        return redirect(url_for('auth.admin_login'))
    staff_member = Staff.query.get_or_404(id)
    return render_template('admin/staff_detail.html', staff=staff_member)

@admin_bp.route('/staff/delete/<int:staff_id>', methods=['POST'])
def delete_staff(staff_id):
    if 'admin_id' not in session:
        return redirect(url_for('auth.admin_login'))
    staff = Staff.query.get_or_404(staff_id)
    try:
        db.session.delete(staff)
        db.session.commit()
        flash(f'Staff member {staff.Name} has been deleted.', 'success')
    except Exception as e:
        db.session.rollback()
        flash('An error occurred while deleting the staff member.', 'danger')
    return redirect(url_for('admin.staff_list'))

# --- Customer Management ---
@admin_bp.route('/customers')
def customer_list():
    if 'admin_id' not in session:
        return redirect(url_for('auth.admin_login'))
    customers = Customer.query.all()
    return render_template('admin/customer_list.html', customers=customers)

@admin_bp.route('/customers/<int:id>')
def customer_detail(id):
    if 'admin_id' not in session:
        return redirect(url_for('auth.admin_login'))
    customer = Customer.query.get_or_404(id)
    return render_template('admin/customer_detail.html', customer=customer)

@admin_bp.route('/customer/delete/<int:customer_id>', methods=['POST'])
def delete_customer(customer_id):
    if 'admin_id' not in session:
        return redirect(url_for('auth.admin_login'))
    customer = Customer.query.get_or_404(customer_id)
    try:
        db.session.delete(customer)
        db.session.commit()
        flash(f'Customer {customer.Name} has been deleted.', 'success')
    except Exception as e:
        db.session.rollback()
        flash('An error occurred while deleting the customer.', 'danger')
    return redirect(url_for('admin.customer_list'))

# --- TruckOwner Management ---
@admin_bp.route('/truckowners')
def truckowner_list():
    if 'admin_id' not in session:
        return redirect(url_for('auth.admin_login'))
    truckowners = TruckOwner.query.all()
    return render_template('admin/truckowner_list.html', truckowners=truckowners)

@admin_bp.route('/truckowners/<int:id>')
def truckowner_detail(id):
    if 'admin_id' not in session:
        return redirect(url_for('auth.admin_login'))
    truckowner = TruckOwner.query.get_or_404(id)
    return render_template('admin/truckowner_detail.html', truckowner=truckowner)

@admin_bp.route('/truckowner/delete/<int:truckowner_id>', methods=['POST'])
def delete_truckowner(truckowner_id):
    if 'admin_id' not in session:
        return redirect(url_for('auth.admin_login'))
    truckowner = TruckOwner.query.get_or_404(truckowner_id)
    try:
        db.session.delete(truckowner)
        db.session.commit()
        flash(f'Truck Owner {truckowner.Name} has been deleted.', 'success')
    except Exception as e:
        db.session.rollback()
        flash('An error occurred while deleting the truck owner.', 'danger')
    return redirect(url_for('admin.truckowner_list'))

# --- Truck Management ---
@admin_bp.route('/trucks')
def truck_list():
    if 'admin_id' not in session:
        return redirect(url_for('auth.admin_login'))
    trucks = Truck.query.join(TruckOwner).all()
    return render_template('admin/truck_list.html', trucks=trucks)

@admin_bp.route('/trucks/<int:id>')
def truck_detail(id):
    if 'admin_id' not in session:
        return redirect(url_for('auth.admin_login'))
    truck = Truck.query.get_or_404(id)
    return render_template('admin/truck_detail.html', truck=truck)

@admin_bp.route('/truck/delete/<int:truck_id>', methods=['POST'])
def delete_truck(truck_id):
    if 'admin_id' not in session:
        return redirect(url_for('auth.admin_login'))
    truck = Truck.query.get_or_404(truck_id)
    try:
        db.session.delete(truck)
        db.session.commit()
        flash(f'Truck {truck.TruckNumber} has been deleted.', 'success')
    except Exception as e:
        db.session.rollback()
        flash('An error occurred while deleting the truck.', 'danger')
    return redirect(url_for('admin.truck_list'))

@admin_bp.route('/truck/approve/<int:truck_id>', methods=['POST'])
def approve_truck(truck_id):
    if 'admin_id' not in session:
        return redirect(url_for('auth.admin_login'))
    truck = Truck.query.get_or_404(truck_id)
    if truck.Status == 'Pending':
        truck.Status = 'Available'
        db.session.commit()
        flash(f'Truck {truck.TruckNumber} approved and set to Available.', 'success')
    else:
        flash('Truck is not in Pending status.', 'warning')
    return redirect(url_for('admin.truck_list'))

# --- Booking Management ---
@admin_bp.route('/bookings')
def booking_list():
    if 'admin_id' not in session:
        return redirect(url_for('auth.admin_login'))
    bookings = Booking.query.join(Customer).all()
    return render_template('admin/booking_list.html', bookings=bookings)

def calculate_required_staff(truck_types):
    """Calculate required staff based on truck types"""
    staff_requirements = {'Mazda': 2, '6-Wheeler': 2, '10-Wheeler': 2, '22-Wheeler': 3}
    return sum(staff_requirements.get(truck_type, 2) for truck_type in truck_types)

@admin_bp.route('/bookings/<int:id>')
def booking_detail(id):
    if 'admin_id' not in session:
        return redirect(url_for('auth.admin_login'))
    booking = Booking.query.get_or_404(id)
    available_staff = Staff.query.filter_by(Status='Active').all()
    
    move_date = booking.MoveDate.date()
    booked_truck_ids = db.session.query(TruckAvailability.TruckID).filter(
        TruckAvailability.BookedDate == move_date,
        TruckAvailability.Status == 'Booked'
    ).subquery()
    
    required_truck_types = []
    if booking.truck_requirements:
        required_truck_types = [req.TruckType for req in booking.truck_requirements]
    else:
        truck_types_str = booking.TruckType or 'Mazda'
        required_truck_types = [t.strip() for t in truck_types_str.split(',')]
    
    try:
        available_trucks = Truck.query.filter(
            Truck.Status == 'Available',
            (Truck.IsActive != False),
            Truck.TruckType.in_(required_truck_types),
            ~Truck.TruckID.in_(booked_truck_ids)
        ).all()
    except Exception:
        available_trucks = Truck.query.filter(
            Truck.Status == 'Available',
            Truck.TruckType.in_(required_truck_types),
            ~Truck.TruckID.in_(booked_truck_ids)
        ).all()
    
    required_staff_count = calculate_required_staff(required_truck_types)
    
    return render_template('admin/booking_detail.html', 
                         booking=booking, 
                         available_staff=available_staff,
                         available_trucks=available_trucks,
                         required_staff_count=required_staff_count)

@admin_bp.route('/booking/assign/<int:booking_id>', methods=['POST'])
def assign_resources(booking_id):
    # Ensure only logged-in admins can assign resources
    if 'admin_id' not in session:
        return redirect(url_for('auth.admin_login'))
        
    # Get the booking that needs resource assignment
    booking = Booking.query.get_or_404(booking_id)
    
    # Extract selected staff and truck IDs from admin form submission
    staff_ids = request.form.getlist('staff_ids')  # ['1', '3', '7', '9']
    truck_ids = request.form.getlist('truck_ids')  # ['12', '25']
    
    # VALIDATION 1: Check if admin selected correct number of trucks
    if len(truck_ids) != booking.NumberOfTrucks:
        session['admin_error'] = f'Customer requested {booking.NumberOfTrucks} trucks, but you selected {len(truck_ids)}.'
        return redirect(url_for('admin.booking_detail', id=booking_id))
    
    # Get the actual truck objects that admin selected
    selected_trucks = Truck.query.filter(Truck.TruckID.in_(truck_ids)).all()
    
    # Build list of required truck types based on customer's original request
    required_truck_types = []
    if booking.truck_requirements:
        # NEW SYSTEM: Use structured BookingTruckRequirement table
        for req in booking.truck_requirements:
            # If customer wants 2 Mazda trucks, this adds ["Mazda", "Mazda"] to list
            required_truck_types.extend([req.TruckType] * req.Quantity)
    else:
        # LEGACY SYSTEM: Parse comma-separated string from Booking.TruckType
        truck_types_str = booking.TruckType or 'Mazda'  # Default to Mazda if None
        # "Mazda, 6-Wheeler, Mazda" → ["Mazda", "6-Wheeler", "Mazda"]
        required_truck_types = [t.strip() for t in truck_types_str.split(',')]
    
    # Extract truck types from admin's selection
    selected_truck_types = [truck.TruckType for truck in selected_trucks]
    
    # VALIDATION 2: Check if admin selected correct truck types and quantities
    from collections import Counter
    required_counts = Counter(required_truck_types)  # Counter({'Mazda': 2, '6-Wheeler': 1})
    selected_counts = Counter(selected_truck_types)  # Counter({'Mazda': 1, '6-Wheeler': 1})
    
    if required_counts != selected_counts:
        # Build detailed error message showing what's missing/extra
        missing = []  # Truck types we need more of
        extra = []    # Truck types we selected too many of
        
        # Check all truck types that appear in either required or selected
        for truck_type in set(list(required_counts.keys()) + list(selected_counts.keys())):
            req = required_counts.get(truck_type, 0)  # How many customer wants
            sel = selected_counts.get(truck_type, 0)  # How many admin selected
            
            if sel < req:
                # Admin selected fewer than required
                missing.append(f"{truck_type}: need {req}, selected {sel}")
            elif sel > req:
                # Admin selected more than required
                extra.append(f"{truck_type}: need {req}, selected {sel}")
        
        # Create comprehensive error message
        error_msg = "Truck type mismatch. "
        if missing:
            error_msg += f"Missing: {', '.join(missing)}. "
        if extra:
            error_msg += f"Extra: {', '.join(extra)}."
        
        session['admin_error'] = error_msg
        return redirect(url_for('admin.booking_detail', id=booking_id))
    
    # VALIDATION 3: Check if admin selected correct number of staff
    # Calculate required staff based on truck types (Mazda=2, 6-Wheeler=2, 22-Wheeler=3, etc.)
    required_staff_count = calculate_required_staff(selected_truck_types)
    if len(staff_ids) != required_staff_count:
        session['admin_error'] = f'System requires exactly {required_staff_count} staff for selected trucks, but you selected {len(staff_ids)}.'
        return redirect(url_for('admin.booking_detail', id=booking_id))
    
    # ALL VALIDATIONS PASSED - Proceed with assignment
    
    # Clear any existing assignments for this booking (allows re-assignment)
    BookingStaff.query.filter_by(BookingID=booking_id).delete()      # Remove old staff assignments
    BookingTruck.query.filter_by(BookingID=booking_id).delete()      # Remove old truck assignments
    TruckAvailability.query.filter_by(BookingID=booking_id).delete() # Remove old availability blocks
    
    # Assign selected staff to this booking
    for staff_id in staff_ids:
        booking_staff = BookingStaff(BookingID=booking_id, StaffID=int(staff_id))
        db.session.add(booking_staff)
    
    # Assign selected trucks to this booking
    move_date = booking.MoveDate.date()  # Extract date part for availability tracking
    for truck_id in truck_ids:
        # Link truck to booking
        booking_truck = BookingTruck(BookingID=booking_id, TruckID=int(truck_id))
        db.session.add(booking_truck)
        
        # Mark truck as unavailable on move date (prevents double-booking)
        truck_availability = TruckAvailability(
            truck_id=int(truck_id),
            booking_id=booking_id,
            booked_date=move_date
        )
        db.session.add(truck_availability)
    
    # Save all changes to database
    db.session.commit()
    
    # Show success message and return to booking detail
    flash('Resources assigned successfully.', 'success')
    return redirect(url_for('admin.booking_detail', id=booking_id))

@admin_bp.route('/booking/reject/<int:booking_id>', methods=['POST'])
def reject_booking(booking_id):
    if 'admin_id' not in session:
        return redirect(url_for('auth.admin_login'))
        
    booking = Booking.query.get_or_404(booking_id)
    
    if datetime.now() >= booking.MoveDate - timedelta(hours=48):
        flash('Cannot reject within 48 hours of move date.', 'warning')
        return redirect(url_for('admin.booking_list'))
    
    if booking.Status in ['Completed', 'Paid']:
        flash('Cannot reject completed or paid bookings.', 'warning')
        return redirect(url_for('admin.booking_list'))
    
    booking.Status = 'Rejected'
    booking.CancellationStatus = 'Rejected'
    booking.CancellationDate = datetime.now()
    
    TruckAvailability.query.filter_by(BookingID=booking_id).delete()
    BookingTruck.query.filter_by(BookingID=booking_id).delete()
    
    db.session.commit()
    
    body = f'''Dear {booking.customer.Name},

We regret to inform you that your booking has been rejected.

Booking Reference: {booking.ReferenceNumber}
Move Date: {booking.MoveDate.strftime('%Y-%m-%d %H:%M')}

If you have any questions, please contact our support team.

Best regards,
MoveEase Team'''
    send_email('Booking Rejected - MoveEase', [booking.customer.Email], body)
    
    flash('Booking rejected successfully and customer notified.', 'success')
    return redirect(url_for('admin.booking_list'))

@admin_bp.route('/booking/approve/<int:booking_id>', methods=['POST'])
def approve_booking(booking_id):
    if 'admin_id' not in session:
        return redirect(url_for('auth.admin_login'))
        
    booking = Booking.query.get_or_404(booking_id)
    
    if booking.Status == 'Pending':
        # Check if resources are assigned
        assigned_staff = BookingStaff.query.filter_by(BookingID=booking_id).count()
        assigned_trucks = BookingTruck.query.filter_by(BookingID=booking_id).count()
        
        if assigned_staff == 0 or assigned_trucks == 0:
            flash('Error: First assign resources (staff and trucks) before approving this booking.', 'danger')
            return redirect(url_for('admin.booking_list'))
        
        booking.Status = 'Approved'
        booking.ApprovalDate = datetime.now()  # Set approval timestamp
        db.session.commit()
        
        body = f'''Dear {booking.customer.Name},

Your booking (Reference: {booking.ReferenceNumber}) has been approved.

Move Date: {booking.MoveDate.strftime('%Y-%m-%d %H:%M')}
Pickup: {booking.PickupAddress}
Dropoff: {booking.DropoffAddress}

IMPORTANT: You must complete payment within 24 hours of this approval, or your booking will be automatically cancelled and resources will be released.

Payment Link: {url_for('customer.payment', booking_id=booking_id, _external=True)}

Thank you for choosing our service.

Best regards,
MoveEase Team'''
        
        if send_email('Booking Approved - MoveEase', [booking.customer.Email], body):
            flash(f'Booking approved and email sent to {booking.customer.Email}.', 'success')
        else:
            flash(f'Booking approved but email failed.', 'warning')
    else:
        flash('Booking is not in Pending status.', 'warning')
    
    return redirect(url_for('admin.booking_list'))

# --- Tracking Routes ---
@admin_bp.route('/booking/enable_tracking/<int:booking_id>', methods=['POST'])
def enable_tracking(booking_id):
    if 'admin_id' not in session:
        return redirect(url_for('auth.admin_login'))
        
    booking = Booking.query.get_or_404(booking_id)
    
    if booking.Status != 'Paid':
        flash('Tracking can only be enabled for paid bookings.', 'warning')
        return redirect(url_for('admin.booking_list'))
    
    if Tracking.query.filter_by(BookingID=booking_id).first():
        flash('Tracking is already enabled.', 'warning')
        return redirect(url_for('admin.booking_list'))
    
    tracking_code = str(uuid.uuid4())[:8].upper()
    tracking = Tracking(
        BookingID=booking_id,
        TrackingCode=tracking_code,
        CreatedDate=datetime.now()
    )
    db.session.add(tracking)
    
    booking.Status = 'Shifting'
    db.session.commit()
    
    customer_url = url_for('admin.track_booking', code=tracking_code, _external=True)
    customer_body = f'''Dear {booking.customer.Name},

Your move is now trackable!

Reference: {booking.ReferenceNumber}
Tracking Code: {tracking_code}
Link: {customer_url}

Best regards,
MoveEase Team'''
    send_email("Track Your Move - MoveEase", [booking.customer.Email], customer_body)
    
    truck_url = url_for('admin.staff_location', code=tracking_code, _external=True)
    for truck in booking.trucks:
        truck_body = f'''Dear {truck.truck_owner.Name},

Your truck ({truck.TruckNumber}) is assigned to a move.
Reference: {booking.ReferenceNumber}
Share Location: {truck_url}

Best regards,
MoveEase Team'''
        send_email("Share Your Location - MoveEase Driver", [truck.truck_owner.Email], truck_body)
    
    flash(f'Tracking enabled! Code: {tracking_code}', 'success')
    return redirect(url_for('admin.booking_list'))

@admin_bp.route('/track/<code>')
def track_booking(code):
    tracking = Tracking.query.filter_by(TrackingCode=code).first_or_404()
    if tracking.booking.Status == 'Completed':
        return render_template('admin/tracking_disabled.html', tracking=tracking)
    return render_template('admin/track_booking.html', tracking=tracking)

@admin_bp.route('/staff_location/<code>')
def staff_location(code):
    tracking = Tracking.query.filter_by(TrackingCode=code).first_or_404()
    if tracking.booking.Status == 'Completed':
        return render_template('admin/tracking_disabled.html', tracking=tracking)
    return render_template('admin/staff_location.html', tracking=tracking)

@admin_bp.route('/update_location/<code>', methods=['POST'])
def update_location(code):
    tracking = Tracking.query.filter_by(TrackingCode=code).first_or_404()
    if tracking.booking.Status == 'Completed':
        return jsonify({'status': 'error', 'message': 'Booking completed'})
    
    data = request.get_json()
    tracking.Latitude = data.get('latitude')
    tracking.Longitude = data.get('longitude')
    tracking.LastUpdated = datetime.now()
    db.session.commit()
    return jsonify({'status': 'success'})

@admin_bp.route('/api/location/<code>', methods=['GET'])
def get_location(code):
    tracking = Tracking.query.filter_by(TrackingCode=code).first_or_404()
    return jsonify({
        'latitude': tracking.Latitude,
        'longitude': tracking.Longitude,
        'lastUpdated': tracking.LastUpdated.isoformat() if tracking.LastUpdated else None,
        'isActive': tracking.IsActive
    })

@admin_bp.route('/booking/complete/<int:booking_id>', methods=['POST'])
def complete_booking(booking_id):
    if 'admin_id' not in session:
        return redirect(url_for('auth.admin_login'))
        
    booking = Booking.query.get_or_404(booking_id)
    
    if booking.Status == 'Shifting':
        booking.Status = 'Completed'
        if booking.tracking:
            for track in booking.tracking:
                track.IsActive = False
        db.session.commit()
        
        review_url = url_for('admin.review_form', booking_id=booking_id, _external=True)
        body = f'''Dear {booking.customer.Name},

Your move has been completed!
Please rate our service: {review_url}

Thank you,
MoveEase Team'''
        send_email("Rate Your Moving Experience", [booking.customer.Email], body)
        
        flash('Booking completed and review email sent.', 'success')
    else:
        flash('Only shifting bookings can be completed.', 'warning')
    
    return redirect(url_for('admin.booking_list'))

@admin_bp.route('/review/<int:booking_id>', methods=['GET', 'POST'])
def review_form(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    if booking.Status != 'Completed':
        flash('Reviews only for completed bookings.', 'warning')
        return redirect(url_for('admin.dashboard')) # Redirect home
    
    existing_reviews = Review.query.filter_by(BookingID=booking_id).all()
    if existing_reviews:
        return render_template('admin/review_submitted.html', booking=booking, review=existing_reviews[0])
    
    assigned_staff = booking.staff
    assigned_trucks = booking.trucks
    
    if request.method == 'POST':
        service_rating = int(request.form.get('service_rating'))
        service_comment = request.form.get('service_comment')
        
        service_review = Review(
            booking_id=booking_id,
            customer_id=booking.CustomerID,
            review_type='Service',
            rating=service_rating,
            comment=service_comment
        )
        db.session.add(service_review)
        
        # Truck Reviews
        for truck in assigned_trucks:
            truck_rating = request.form.get(f'truck_rating_{truck.TruckID}')
            truck_comment = request.form.get(f'truck_comment_{truck.TruckID}')
            if truck_rating:
                db.session.add(Review(
                    booking_id=booking_id,
                    customer_id=booking.CustomerID,
                    review_type='Truck',
                    rating=int(truck_rating),
                    comment=truck_comment,
                    truck_id=truck.TruckID
                ))

        # Staff Reviews
        for staff in assigned_staff:
            staff_rating = request.form.get(f'staff_rating_{staff.StaffID}')
            staff_comment = request.form.get(f'staff_comment_{staff.StaffID}')
            if staff_rating:
                db.session.add(Review(
                    booking_id=booking_id,
                    customer_id=booking.CustomerID,
                    review_type='Staff',
                    rating=int(staff_rating),
                    comment=staff_comment,
                    staff_id=staff.StaffID
                ))
        
        db.session.commit()
        return render_template('admin/review_submitted.html', booking=booking, review=service_review)

    return render_template('admin/review_form.html', booking=booking, assigned_staff=assigned_staff, assigned_trucks=assigned_trucks)

@admin_bp.route('/pricing', methods=['GET', 'POST'])
def pricing_management():
    if 'admin_id' not in session:
        return redirect(url_for('auth.admin_login'))
    
    if request.method == 'POST':
        truck_type = request.form.get('truck_type')
        base_price = float(request.form.get('base_price'))
        price_per_km = float(request.form.get('price_per_km'))
        
        existing = TruckPricing.query.filter_by(TruckType=truck_type).first()
        if existing:
            existing.BasePrice = base_price
            existing.PricePerKm = price_per_km
            existing.LastUpdated = datetime.utcnow()
        else:
            new_pricing = TruckPricing(truck_type, base_price, price_per_km)
            db.session.add(new_pricing)
        
        db.session.commit()
        flash(f'Pricing updated for {truck_type}', 'success')
        return redirect(url_for('admin.pricing_management'))
    
    pricing_data = TruckPricing.query.all()
    truck_types = ['Mazda', '6-Wheeler', '10-Wheeler', '22-Wheeler']
    
    # Initialize default pricing if not exists
    if not pricing_data:
        defaults = [
            ('Mazda', 2000, 100),
            ('6-Wheeler', 3500, 100),
            ('10-Wheeler', 5000, 100),
            ('22-Wheeler', 8000, 100)
        ]
        for truck_type, base, per_km in defaults:
            db.session.add(TruckPricing(truck_type, base, per_km))
        db.session.commit()
        pricing_data = TruckPricing.query.all()
    
    return render_template('admin/pricing_management.html', pricing_data=pricing_data, truck_types=truck_types)

# --- RAG Management ---
@admin_bp.route('/cleanup-unpaid-bookings', methods=['POST'])
def cleanup_unpaid_bookings():
    """Automatically cancel unpaid bookings after 24 hours"""
    if 'admin_id' not in session:
        return redirect(url_for('auth.admin_login'))
    
    # Find approved bookings older than 24 hours that are not paid
    cutoff_time = datetime.now() - timedelta(hours=24)
    print(f"DEBUG: Looking for bookings approved before {cutoff_time}")
    
    unpaid_bookings = Booking.query.filter(
        Booking.Status == 'Approved',
        Booking.ApprovalDate < cutoff_time,
        Booking.ApprovalDate.isnot(None)
    ).all()
    
    print(f"DEBUG: Found {len(unpaid_bookings)} unpaid bookings")
    for booking in unpaid_bookings:
        print(f"DEBUG: Booking {booking.ReferenceNumber} approved at {booking.ApprovalDate}")
    
    cancelled_count = 0
    for booking in unpaid_bookings:
        print(f"DEBUG: Cancelling booking {booking.ReferenceNumber}")
        # Cancel booking
        booking.Status = 'Canceled'
        booking.CancellationStatus = 'Auto-Cancelled'
        booking.CancellationDate = datetime.now()
        
        # Release resources
        TruckAvailability.query.filter_by(BookingID=booking.BookingID).delete()
        BookingTruck.query.filter_by(BookingID=booking.BookingID).delete()
        BookingStaff.query.filter_by(BookingID=booking.BookingID).delete()
        
        # Notify customer
        customer_body = f'''Dear {booking.customer.Name},

Your booking has been automatically cancelled due to non-payment within 24 hours.

Booking Reference: {booking.ReferenceNumber}
Move Date: {booking.MoveDate.strftime('%Y-%m-%d %H:%M')}
Cancellation Date: {datetime.now().strftime('%Y-%m-%d %H:%M')}

You can create a new booking if needed.

Best regards,
MoveEase Team'''
        send_email('Booking Auto-Cancelled - Payment Overdue', [booking.customer.Email], customer_body)
        
        # Notify admin
        admin = Admin.query.first()
        if admin:
            admin_body = f'''Booking auto-cancelled due to non-payment:

Reference: {booking.ReferenceNumber}
Customer: {booking.customer.Name} ({booking.customer.Email})
Move Date: {booking.MoveDate.strftime('%Y-%m-%d %H:%M')}
Approval Date: {booking.ApprovalDate.strftime('%Y-%m-%d %H:%M')}
Cancellation Date: {datetime.now().strftime('%Y-%m-%d %H:%M')}

Resources have been released.'''
            send_email('Auto-Cancellation - Payment Overdue', [admin.Email], admin_body)
        
        cancelled_count += 1
    
    db.session.commit()
    
    if cancelled_count > 0:
        flash(f'{cancelled_count} unpaid bookings automatically cancelled and resources released.', 'info')
    else:
        flash('No unpaid bookings found to cancel.', 'info')
    
    return redirect(url_for('admin.booking_list'))

# --- RAG Management ---
@admin_bp.route('/rag', methods=['GET'])
def rag_dashboard():
    if 'admin_id' not in session:
        return redirect(url_for('auth.admin_login'))
    return render_template('admin/rag_dashboard.html')

@admin_bp.route('/rag/upload', methods=['POST'])
def rag_upload():
    if 'admin_id' not in session:
        return redirect(url_for('auth.admin_login'))
    
    if 'files' not in request.files:
        flash('No file part', 'danger')
        return redirect(url_for('admin.rag_dashboard'))
    
    files = request.files.getlist('files')
    saved_paths = []
    
    # Ensure upload directory exists
    upload_dir = os.path.join(current_app.root_path, 'static', 'uploads')
    if not os.path.exists(upload_dir):
        os.makedirs(upload_dir)
    
    from werkzeug.utils import secure_filename
    
    for file in files:
        if file.filename == '':
            continue
        if file:
            filename = secure_filename(file.filename)
            filepath = os.path.join(upload_dir, filename)
            file.save(filepath)
            saved_paths.append(filepath)
            
    if not saved_paths:
        flash('No valid files uploaded.', 'warning')
    else:
        try:
            from app.rag.ingest import ingest_documents
            result = ingest_documents(saved_paths)
            flash(f'Documents processed successfully. {result}', 'success')
        except Exception as e:
            flash(f'Error processing documents: {str(e)}', 'danger')
            
    return redirect(url_for('admin.rag_dashboard'))

@admin_bp.route('/rag/clear', methods=['POST'])
def rag_clear():
    if 'admin_id' not in session:
        return redirect(url_for('auth.admin_login'))
        
    try:
        from app.rag.ingest import clear_vector_store, clear_all_uploads
        res_vec = clear_vector_store()
        res_files = clear_all_uploads()
        flash(f'Knowledge base cleared. {res_vec} {res_files}', 'info')
    except Exception as e:
        flash(f'Error clearing knowledge base: {str(e)}', 'danger')
        
    return redirect(url_for('admin.rag_dashboard'))

@admin_bp.route('/reviews')
def reviews_list():
    if 'admin_id' not in session:
        return redirect(url_for('auth.admin_login'))
    
    # Get bookings that have reviews, grouped by booking
    bookings_with_reviews = db.session.query(
        Booking, Customer, db.func.count(Review.ReviewID).label('review_count'),
        db.func.avg(Review.Rating).label('avg_rating')
    ).join(
        Customer, Booking.CustomerID == Customer.CustomerID
    ).join(
        Review, Booking.BookingID == Review.BookingID
    ).group_by(Booking.BookingID).order_by(Booking.MoveDate.desc()).all()
    
    return render_template('admin/reviews_list.html', bookings_with_reviews=bookings_with_reviews)

@admin_bp.route('/reviews/booking/<int:booking_id>')
def booking_reviews(booking_id):
    if 'admin_id' not in session:
        return redirect(url_for('auth.admin_login'))
    
    booking = Booking.query.get_or_404(booking_id)
    reviews = db.session.query(Review, Customer).join(
        Customer, Review.CustomerID == Customer.CustomerID
    ).filter(Review.BookingID == booking_id).order_by(Review.ReviewDate.desc()).all()
    
    return render_template('admin/booking_reviews.html', booking=booking, reviews=reviews)

