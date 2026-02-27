from flask import render_template, request, redirect, flash, session, url_for, make_response, jsonify
from app.models import TruckOwner, Truck, Review, Booking, Customer, Payment, BookingTruck, db
from . import customer_bp

@customer_bp.route('/truck_owner/dashboard')
def truck_owner_dashboard():
    # Ensure only logged-in truck owners can access their dashboard
    if 'truck_owner_id' not in session:
        flash("Please log in first.", "warning")
        return redirect(url_for('auth.truck_owner_login'))

    # Get the current truck owner's ID from session
    truck_owner_id = session['truck_owner_id']
    
    # STEP 1: Get truck owner's personal details for dashboard header
    truck_owner = TruckOwner.query.get(truck_owner_id)
    
    # STEP 2: Get all trucks owned by this truck owner (fleet management)
    trucks = Truck.query.filter_by(TruckOwnerID=truck_owner_id).all()
    
    # STEP 3: Get all bookings assigned to this truck owner's trucks
    # This is a complex query that joins multiple tables to get complete booking information
    assigned_bookings = []
    if trucks:  # Only query if truck owner has trucks
        # Complex join to get: Booking + Customer + Payment + Truck data in one query
        assigned_bookings = db.session.query(Booking, Customer, Payment, Truck).join(
            # Join Booking with BookingTruck (which truck is assigned to which booking)
            BookingTruck, Booking.BookingID == BookingTruck.BookingID
        ).join(
            # Join BookingTruck with Truck (get truck details)
            Truck, BookingTruck.TruckID == Truck.TruckID
        ).join(
            # Join Booking with Customer (get customer details)
            Customer, Booking.CustomerID == Customer.CustomerID
        ).outerjoin(
            # LEFT JOIN with Payment (payment may not exist yet)
            Payment, Booking.BookingID == Payment.BookingID
        ).filter(
            # Filter to only show bookings for trucks owned by current truck owner
            Truck.TruckOwnerID == truck_owner_id
        ).all()
        
        # Result: List of tuples like [(booking1, customer1, payment1, truck1), ...]
    
    # STEP 4: Identify which bookings have customer reviews
    # This helps truck owner see which jobs have feedback
    booking_ids_with_reviews = []
    if assigned_bookings:
        # Extract booking IDs from the complex query results
        # assigned_bookings contains tuples, booking is the first element [0]
        booking_ids = [booking_data[0].BookingID for booking_data in assigned_bookings]
        
        # Query to find which of these bookings have truck reviews
        booking_ids_with_reviews = db.session.query(Review.BookingID).filter(
            Review.BookingID.in_(booking_ids),    # Only check our bookings
            Review.ReviewType == 'Truck'          # Only truck reviews (not service reviews)
        ).distinct().all()
        
        # Convert query result tuples to simple list of booking IDs
        # [(123,), (125,)] → [123, 125]
        booking_ids_with_reviews = [row[0] for row in booking_ids_with_reviews]
    
    # STEP 5: Prepare response with cache prevention for real-time data
    response = make_response(render_template('customer/truck_owner_dashboard.html', 
                                           truck_owner=truck_owner,                    # Owner details
                                           trucks=trucks,                              # Fleet list
                                           assigned_bookings=assigned_bookings,       # All assigned jobs
                                           booking_ids_with_reviews=booking_ids_with_reviews))  # Jobs with reviews
    
    # Prevent browser caching to ensure real-time booking/payment updates
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, post-check=0, pre-check=0, max-age=0'
    response.headers['Pragma'] = 'no-cache'           # Legacy cache prevention
    response.headers['Expires'] = '-1'                # Force immediate expiration
    
    return response




@customer_bp.route('/truck_owner/toggle_truck_status/<int:truck_id>', methods=['POST'])
def toggle_truck_status(truck_id):
    if 'truck_owner_id' not in session:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    
    truck = Truck.query.filter_by(TruckID=truck_id, TruckOwnerID=session['truck_owner_id']).first()
    if not truck:
        return jsonify({'success': False, 'message': 'Truck not found'}), 404
    
    try:
        truck.IsActive = not truck.IsActive
        db.session.commit()
        status = 'Active' if truck.IsActive else 'Inactive'
        return jsonify({'success': True, 'status': status, 'isActive': truck.IsActive})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500



@customer_bp.route('/truck_owner/add_truck', methods=['POST'])
def add_truck():
    if 'truck_owner_id' not in session:
        flash("Please log in first.", "warning")
        return redirect(url_for('auth.truck_owner_login'))

    truck_number = request.form.get('truckNumber')
    truck_type = request.form.get('truckType')
    truck_owner_id = session['truck_owner_id']

    if not truck_number or not truck_type:
        flash("All fields are required.", "danger")
        return redirect(url_for('customer.truck_owner_dashboard'))

    # Check if truck number already exists
    existing_truck = Truck.query.filter_by(TruckNumber=truck_number).first()
    if existing_truck:
        flash("Truck number already exists. Please use a different number.", "danger")
        return redirect(url_for('customer.truck_owner_dashboard'))

    try:
        new_truck = Truck(
            truck_owner_id=truck_owner_id,
            truck_number=truck_number,
            truck_type=truck_type
        )
        db.session.add(new_truck)
        db.session.commit()
        flash("Truck added successfully!", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Error adding truck: {str(e)}", "danger")

    return redirect(url_for('customer.truck_owner_dashboard'))

@customer_bp.route('/truck_owner/booking-review/<int:booking_id>')
def booking_review(booking_id):
    if 'truck_owner_id' not in session:
        flash("Please log in first.", "warning")
        return redirect(url_for('auth.truck_owner_login'))
    
    # Get only truck reviews for this booking
    reviews = db.session.query(Review, Customer).join(
        Customer, Review.CustomerID == Customer.CustomerID
    ).filter(Review.BookingID == booking_id, Review.ReviewType == 'Truck').all()
    
    booking = Booking.query.get(booking_id)
    
    return render_template('customer/truck_owner_booking_review.html', reviews=reviews, booking=booking)



@customer_bp.route('/truck_owner/all-reviews')
def all_reviews():
    if 'truck_owner_id' not in session:
        flash("Please log in first.", "warning")
        return redirect(url_for('auth.truck_owner_login'))
    
    truck_owner_id = session['truck_owner_id']
    
    # Get only truck reviews for this truck owner's trucks
    reviews = db.session.query(Review, Customer, Booking, Truck).join(
        Customer, Review.CustomerID == Customer.CustomerID
    ).join(
        Booking, Review.BookingID == Booking.BookingID
    ).join(
        BookingTruck, Booking.BookingID == BookingTruck.BookingID
    ).join(
        Truck, BookingTruck.TruckID == Truck.TruckID
    ).filter(Truck.TruckOwnerID == truck_owner_id, Review.ReviewType == 'Truck').all()
    
    return render_template('customer/truck_owner_all_reviews.html', reviews=reviews)
