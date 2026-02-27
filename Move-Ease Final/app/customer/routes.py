from flask import render_template, request, redirect, flash, session, url_for, make_response, current_app, jsonify
from app.models import Customer, Booking, Payment, Admin, Review, BookingTruck, Truck, TruckAvailability, BookingTruckRequirement, TruckPricing, db
from app.utils import send_email
from . import customer_bp
from datetime import datetime, timedelta
import requests
import json
import stripe





def get_truck_rates():
    """Get truck rates from database or return defaults"""
    pricing_data = TruckPricing.query.all()
    if not pricing_data:
        # Return default rates if no data in database
        return {
            'Mazda': {'base': 2000, 'distance': 100},
            '6-Wheeler': {'base': 3500, 'distance': 100},
            '10-Wheeler': {'base': 5000, 'distance': 100},
            '22-Wheeler': {'base': 8000, 'distance': 100}
        }
    
    rates = {}
    for pricing in pricing_data:
        rates[pricing.TruckType] = {
            'base': float(pricing.BasePrice),
            'distance': float(pricing.PricePerKm)
        }
    return rates







def calculate_distance(pickup_coords, dropoff_coords):
    """Calculate distance using OSRM API"""
    try:
        url = f"http://router.project-osrm.org/route/v1/driving/{pickup_coords[1]},{pickup_coords[0]};{dropoff_coords[1]},{dropoff_coords[0]}?overview=false"
        response = requests.get(url, timeout=10)
        data = response.json()
        if data['code'] == 'Ok':
            distance_meters = data['routes'][0]['distance']
            return round(distance_meters / 1000, 2)  # Convert to km
    except:
        pass
    return None

@customer_bp.route('/dashboard')
def dashboard():
    if 'customer_id' not in session:
        flash("Please log in first.", "warning")
        return redirect(url_for('auth.customer_login'))

    bookings = Booking.query.filter_by(CustomerID=session['customer_id']).order_by(Booking.BookingDate.desc()).all()
    
    # Get payment amounts for each booking
    booking_payments = {}
    for booking in bookings:
        payment = Payment.query.filter_by(BookingID=booking.BookingID).first()
        booking_payments[booking.BookingID] = payment.Amount if payment else 0
    
    response = make_response(render_template('customer/dashboard.html', bookings=bookings, booking_payments=booking_payments, moment=datetime))
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, post-check=0, pre-check=0, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '-1'
    return response

# Import Planner Agent
from app.agents.planner_agent import plan_move




@customer_bp.route('/smart-move-planner', methods=['GET', 'POST'])
def smart_move_planner():
    if 'customer_id' not in session:
        flash("Please log in first.", "warning")
        return redirect(url_for('auth.customer_login'))
        
    result = None
    if request.method == 'POST':
        move_type = request.form.get('move_type')
        rooms = request.form.get('rooms')
        heavy_items = request.form.get('heavy_items')
        area = request.form.get('area')
        pickup_coords = request.form.get('pickupCoords')
        dropoff_coords = request.form.get('dropoffCoords')
        
        distance = 0
        if pickup_coords and dropoff_coords:
            try:
                pickup_lat_lng = json.loads(pickup_coords)
                dropoff_lat_lng = json.loads(dropoff_coords)
                distance = calculate_distance(pickup_lat_lng, dropoff_lat_lng)
            except Exception:
                distance = 0
        
        # Get Rates
        truck_rates = get_truck_rates()

        # Call Agent
        try:
            plan_json = plan_move(move_type, rooms, heavy_items, area, distance, truck_rates)
            result = json.loads(plan_json)
            
            if result.get('is_valid') is False:
                flash(result.get('validation_error', "Invalid input provided. Please check your details."), "danger")
                result = None
            else:
                # Add distance to result for display if not already there
                if distance:
                    result['distance'] = distance
        except Exception as e:
            flash(f"Error generating plan: {str(e)}", "danger")
            
    return render_template('customer/smart_move_planner.html', result=result)


@customer_bp.route('/booking', methods=['GET', 'POST'])
def booking():
    if 'customer_id' not in session:
        flash("Please log in first.", "warning")
        return redirect(url_for('auth.customer_login'))
    
    truck_rates = get_truck_rates()
    
    if request.method == 'POST':
        pickup_address = request.form.get('pickupAddress')
        dropoff_address = request.form.get('destinationAddress')
        service_date = request.form.get('serviceDate')
        service_time = request.form.get('serviceTime')
        number_of_trucks = request.form.get('numberOfTrucks')
        pickup_coords = request.form.get('pickupCoords')
        dropoff_coords = request.form.get('dropoffCoords')
        
        # Get truck types for each truck
        truck_types = []
        for i in range(1, int(number_of_trucks) + 1):
            truck_type = request.form.get(f'truckType_{i}')
            if truck_type:
                truck_types.append(truck_type)
        
        # Check truck availability
        from collections import Counter
        requested_trucks = Counter(truck_types)
        unavailable_trucks = []
        
        move_date_only = datetime.strptime(service_date, '%Y-%m-%d').date()
        
        for truck_type, count in requested_trucks.items():
            # Check trucks that are not booked on the move date
            booked_truck_ids = db.session.query(TruckAvailability.TruckID).filter(
                TruckAvailability.BookedDate == move_date_only,
                TruckAvailability.Status == 'Booked'
            ).subquery()
            
            # Check if IsActive column exists, if not treat all trucks as active
            try:
                available_count = Truck.query.filter(
                    Truck.TruckType == truck_type,
                    Truck.Status == 'Available',
                    (Truck.IsActive != False),  # This includes True and NULL
                    ~Truck.TruckID.in_(booked_truck_ids)
                ).count()
            except Exception:
                # Fallback if IsActive column doesn't exist
                available_count = Truck.query.filter(
                    Truck.TruckType == truck_type,
                    Truck.Status == 'Available',
                    ~Truck.TruckID.in_(booked_truck_ids)
                ).count()
            
            if available_count < count:
                unavailable_trucks.append(f"{truck_type}: Need {count}, Available {available_count}")
        
        if unavailable_trucks:
            flash(f"Sorry, insufficient trucks available: {', '.join(unavailable_trucks)}", "danger")
            return render_template('customer/booking.html', truck_rates=truck_rates)
        
        try:
            move_date = datetime.strptime(f"{service_date} {service_time}", '%Y-%m-%d %H:%M')
            
            new_booking = Booking(
                customer_id=session['customer_id'],
                move_date=move_date,
                pickup_address=pickup_address,
                dropoff_address=dropoff_address,
                number_of_trucks=int(number_of_trucks),
                truck_type=', '.join(truck_types)  # Store all truck types as comma-separated string
            )
            
            # Calculate distance if coordinates provided
            if pickup_coords and dropoff_coords:
                pickup_lat_lng = json.loads(pickup_coords)
                dropoff_lat_lng = json.loads(dropoff_coords)
                distance = calculate_distance(pickup_lat_lng, dropoff_lat_lng)
                if distance:
                    if distance > 400:
                        flash("Distance cannot exceed 400 km. Please select closer locations.", "danger")
                        return render_template('customer/booking.html', truck_rates=truck_rates)
                    new_booking.Distance = distance
            
            # Check 3 days advance booking requirement
            min_booking_date = datetime.utcnow() + timedelta(days=3)
            if move_date < min_booking_date:
                flash("Booking must be made at least 3 days in advance.", "danger")
                return render_template('customer/booking.html', truck_rates=truck_rates)
            
            db.session.add(new_booking)
            db.session.flush()  # Get booking ID
            
            # Store truck requirements
            for truck_type, count in requested_trucks.items():
                requirement = BookingTruckRequirement(
                    booking_id=new_booking.BookingID,
                    truck_type=truck_type,
                    quantity=count
                )
                db.session.add(requirement)
            
            # Calculate payment amount based on truck types
            truck_rates = get_truck_rates()
            
            total_amount = 0
            for truck_type in truck_types:
                rates = truck_rates.get(truck_type, truck_rates['Mazda'])
                base_rate = rates['base']
                distance_rate = rates['distance']
                distance_cost = float(new_booking.Distance or 0) * distance_rate
                total_amount += base_rate + distance_cost
            
            # Payment date is 48 hours before move date
            payment_date = move_date - timedelta(hours=48)
            
            # Create payment record
            payment = Payment(
                BookingID=new_booking.BookingID,
                Amount=total_amount,
                PaymentDate=payment_date,
                PaymentStatus='Pending'
            )
            db.session.add(payment)
            db.session.commit()
            
            # Send emails to customer and admin
            customer = Customer.query.get(session['customer_id'])
            
            # Email to customer
            body = f"""Dear {customer.Name},

Your booking has been successfully created!

Booking Details:
Reference: {new_booking.ReferenceNumber}
Move Date: {new_booking.MoveDate.strftime('%B %d, %Y at %I:%M %p')}
From: {new_booking.PickupAddress}
To: {new_booking.DropoffAddress}
Truck Type: {new_booking.TruckType}
Number of Trucks: {new_booking.NumberOfTrucks}
{f'Distance: {new_booking.Distance} km' if new_booking.Distance else ''}

We will review your booking and notify you shortly with approval and payment details.

Thank you for choosing MoveEase!"""
            send_email("Booking Confirmation - MoveEase", [customer.Email], body)
            
            # Email to admin
            admin = Admin.query.first()
            if admin:
                admin_body = f"""New booking received:

Reference: {new_booking.ReferenceNumber}
Customer: {customer.Name} ({customer.Email})
Move Date: {new_booking.MoveDate.strftime('%B %d, %Y at %I:%M %p')}
Route: {new_booking.PickupAddress} → {new_booking.DropoffAddress}
Truck Type: {new_booking.TruckType}
Number of Trucks: {new_booking.NumberOfTrucks}
{f'Distance: {new_booking.Distance} km' if new_booking.Distance else ''}

Please review and approve this booking."""
                send_email("New Booking - Requires Review", [admin.Email], admin_body)
            
            return redirect(url_for('customer.booking_confirmation', booking_id=new_booking.BookingID))
            
        except Exception as e:
            db.session.rollback()
            flash(f"Error creating booking: {str(e)}", "danger")
    
    return render_template('customer/booking.html', truck_rates=truck_rates)

@customer_bp.route('/terms')
def terms_conditions():
    current_date = datetime.now().strftime('%B %d, %Y')
    return render_template('customer/terms_conditions.html', current_date=current_date)




@customer_bp.route('/booking-confirmation/<int:booking_id>')
def booking_confirmation(booking_id):
    # Ensure customer is logged in before showing booking confirmation
    if 'customer_id' not in session:
        flash("Please log in first.", "warning")
        return redirect(url_for('auth.customer_login'))
    
    # Get booking details - ensure it belongs to the logged-in customer (security check)
    booking = Booking.query.filter_by(BookingID=booking_id, CustomerID=session['customer_id']).first()
    if not booking:
        flash("Booking not found.", "danger")
        return redirect(url_for('customer.dashboard'))
    
    # Get current truck pricing for cost calculations
    truck_rates = get_truck_rates()
    
    # Parse truck types from booking (handle both single and multiple trucks)
    # Example: "Mazda, 6-Wheeler" → ["Mazda", "6-Wheeler"]
    truck_types = booking.TruckType.split(', ') if ',' in booking.TruckType else [booking.TruckType]
    
    # Initialize cost calculation variables
    total_price = 0
    total_base_rate = 0      # Sum of all base rates for selected trucks
    total_distance_cost = 0  # Sum of all distance charges
    
    # STEP 1: Calculate total cost for all trucks in the booking
    for truck_type in truck_types:
        # Get pricing for this truck type (fallback to Mazda if type not found)
        rates = truck_rates.get(truck_type, truck_rates['Mazda'])
        
        # Add base rate for this truck
        total_base_rate += rates['base']
        
        # Calculate and add distance cost for this truck
        # Distance cost = booking distance × per-km rate for this truck type
        distance_km = float(booking.Distance or 0)  # Handle None distance
        total_distance_cost += distance_km * rates['distance']
    
    # Calculate final total price
    total_price = total_base_rate + total_distance_cost
    
    # STEP 2: Calculate required staff count based on truck types
    # Different truck types require different numbers of staff members
    staff_requirements = {
        'Mazda': 2,        # Mazda trucks need 2 staff members
        '6-Wheeler': 2,    # 6-Wheeler trucks need 2 staff members
        '10-Wheeler': 2,   # 10-Wheeler trucks need 2 staff members
        '22-Wheeler': 3    # 22-Wheeler trucks need 3 staff members (larger truck)
    }
    
    # Calculate total staff needed for all trucks in booking
    staff_count = sum(
        staff_requirements.get(truck_type, 2)  # Default to 2 staff if truck type not found
        for truck_type in truck_types
    )
    
    # Render confirmation page with all calculated data
    return render_template('customer/booking_confirmation.html', 
                         booking=booking,                    # Booking details
                         base_rate=total_base_rate,         # Total base rates
                         distance_rate=100,                 # Standard per-km rate (for display)
                         distance_cost=total_distance_cost, # Total distance charges
                         total_price=total_price,           # Final total cost
                         truck_rates=truck_rates,           # All current truck rates
                         staff_count=staff_count)           # Total staff members included

@customer_bp.route('/payment/<int:booking_id>')
def payment(booking_id):
    if 'customer_id' not in session:
        flash("Please log in first.", "warning")
        return redirect(url_for('auth.customer_login'))
    
    booking = Booking.query.filter_by(BookingID=booking_id, CustomerID=session['customer_id']).first()
    payment_record = Payment.query.filter_by(BookingID=booking_id).first()
    
    if not booking or not payment_record:
        flash("Booking or payment record not found.", "danger")
        return redirect(url_for('customer.dashboard'))
    
    # Set Stripe API key
    stripe.api_key = current_app.config['STRIPE_SECRET_KEY']
    
    return render_template('customer/payment.html', 
                         booking=booking, 
                         payment=payment_record,
                         stripe_publishable_key=current_app.config['STRIPE_PUBLISHABLE_KEY'])

@customer_bp.route('/booking-details/<int:booking_id>')
def booking_details(booking_id):
    if 'customer_id' not in session:
        flash("Please log in first.", "warning")
        return redirect(url_for('auth.customer_login'))
    
    booking = Booking.query.filter_by(BookingID=booking_id, CustomerID=session['customer_id']).first()
    if not booking:
        flash("Booking not found.", "danger")
        return redirect(url_for('customer.dashboard'))
    
    return render_template('customer/booking_details.html', booking=booking, moment=datetime)

@customer_bp.route('/confirm-cancel-booking/<int:booking_id>', methods=['POST'])
def confirm_cancel_booking(booking_id):
    if 'customer_id' not in session:
        return redirect(url_for('auth.customer_login'))
    
    booking = Booking.query.filter_by(BookingID=booking_id, CustomerID=session['customer_id']).first()
    if booking:
        booking.Status = 'Canceled'
        booking.CancellationStatus = 'Canceled'
        booking.CancellationDate = datetime.utcnow()
        
        TruckAvailability.query.filter_by(BookingID=booking_id).delete()
        BookingTruck.query.filter_by(BookingID=booking_id).delete()
        
        db.session.commit()
        
        # Send emails
        customer = Customer.query.get(session['customer_id'])
        body = f"""Dear {customer.Name},

Your booking has been successfully cancelled.

Booking Details:
Reference: {booking.ReferenceNumber}
Move Date: {booking.MoveDate.strftime('%B %d, %Y at %I:%M %p')}
Cancellation Date: {booking.CancellationDate.strftime('%B %d, %Y at %I:%M %p')}

If you have any questions, please contact our support team.

Thank you for using MoveEase!"""
        send_email("Booking Cancelled - MoveEase", [customer.Email], body)
        
        admin = Admin.query.first()
        if admin:
            admin_body = f"""Booking cancelled by customer:

Reference: {booking.ReferenceNumber}
Customer: {customer.Name} ({customer.Email})
Move Date: {booking.MoveDate.strftime('%B %d, %Y at %I:%M %p')}
Cancellation Date: {booking.CancellationDate.strftime('%B %d, %Y at %I:%M %p')}

Please update your records accordingly."""
            send_email("Booking Cancelled - Customer Notification", [admin.Email], admin_body)
        
        flash("Booking cancelled successfully. Confirmation emails have been sent.", "success")
    
    return redirect(url_for('customer.dashboard'))

@customer_bp.route('/process-payment', methods=['POST'])
def process_payment():
    if 'customer_id' not in session:
        return jsonify({'error': 'Please log in first'}), 401
    
    try:
        stripe.api_key = current_app.config['STRIPE_SECRET_KEY']
        
        booking_id = request.json.get('booking_id')
        payment_method_id = request.json.get('payment_method_id')
        
        booking = Booking.query.filter_by(BookingID=booking_id, CustomerID=session['customer_id']).first()
        payment_record = Payment.query.filter_by(BookingID=booking_id).first()
        
        if not booking or not payment_record:
            return jsonify({'error': 'Booking or payment record not found'}), 404
        
        intent = stripe.PaymentIntent.create(
            amount=int(float(payment_record.Amount) * 100),
            currency='pkr',
            payment_method=payment_method_id,
            confirmation_method='manual',
            confirm=True,
            return_url=url_for('customer.payment_success', booking_id=booking_id, _external=True)
        )
        
        if intent.status == 'succeeded':
            payment_record.PaymentStatus = 'Completed'
            booking.Status = 'Paid'
            db.session.commit()
            
            customer = Customer.query.get(session['customer_id'])
            
            body = f"""Dear {customer.Name},

Your payment has been successfully processed!

Booking Details:
Reference: {booking.ReferenceNumber}
Move Date: {booking.MoveDate.strftime('%B %d, %Y at %I:%M %p')}
Route: {booking.PickupAddress} → {booking.DropoffAddress}
Amount Paid: PKR {payment_record.Amount}
Payment Date: {datetime.now().strftime('%B %d, %Y at %I:%M %p')}

Your booking is now confirmed and we will assign a truck shortly.

Thank you for choosing MoveEase!"""
            send_email("Payment Confirmation - MoveEase", [customer.Email], body)
            
            admin = Admin.query.first()
            if admin:
                admin_body = f"""Payment received for booking:

Booking Reference: {booking.ReferenceNumber}
Customer: {customer.Name} ({customer.Email})
Phone: {customer.Phone}
Move Date: {booking.MoveDate.strftime('%B %d, %Y at %I:%M %p')}
Route: {booking.PickupAddress} → {booking.DropoffAddress}
Amount Paid: PKR {payment_record.Amount}
Payment Date: {datetime.now().strftime('%B %d, %Y at %I:%M %p')}

Please assign a truck for this confirmed booking."""
                send_email("Payment Received - Booking Confirmed", [admin.Email], admin_body)
            
            return jsonify({'success': True, 'message': 'Payment successful'})
        else:
            return jsonify({'error': 'Payment failed', 'status': intent.status}), 400
            
    except stripe.error.CardError as e:
        return jsonify({'error': f'Card error: {e.user_message}'}), 400
    except Exception as e:
        return jsonify({'error': f'Payment processing failed: {str(e)}'}), 500

@customer_bp.route('/payment-success/<int:booking_id>')
def payment_success(booking_id):
    if 'customer_id' not in session:
        flash("Please log in first.", "warning")
        return redirect(url_for('auth.customer_login'))
    
    booking = Booking.query.filter_by(BookingID=booking_id, CustomerID=session['customer_id']).first()
    if not booking:
        flash("Booking not found.", "danger")
        return redirect(url_for('customer.dashboard'))
    
    flash("Payment completed successfully!", "success")
    return redirect(url_for('customer.dashboard'))

@customer_bp.route('/view-booking-details/<int:booking_id>')
def view_booking_details(booking_id):
    if 'customer_id' not in session:
        flash("Please log in first.", "warning")
        return redirect(url_for('auth.customer_login'))
    
    booking = Booking.query.filter_by(BookingID=booking_id, CustomerID=session['customer_id']).first()
    if not booking:
        flash("Booking not found.", "danger")
        return redirect(url_for('customer.dashboard'))
    
    
    customer = Customer.query.get(session['customer_id'])
    payment = Payment.query.filter_by(BookingID=booking_id).first()
    
    return render_template('customer/view_booking_details.html', 
                         booking=booking, 
                         customer=customer, 
                         payment=payment, 
                         moment=datetime)

@customer_bp.route('/about')
def about():
    return render_template('customer/aboutus.html')

@customer_bp.route('/contact')
def contact():
    return render_template('customer/contactus.html')

@customer_bp.route('/check-availability', methods=['GET', 'POST'])
def check_availability():
    # Get current truck pricing from database (admin-set rates)
    truck_rates = get_truck_rates()
    
    # Handle form submission for availability check
    if request.method == 'POST':
        # Extract form data from customer's search
        selected_date = request.form.get('date')        # Date customer wants to move
        truck_type = request.form.get('truck_type', '') # Specific truck type filter (optional)
        
        try:
            # Convert string date to Python date object for database queries
            check_date = datetime.strptime(selected_date, '%Y-%m-%d').date()
            
            # STEP 1: Find trucks already booked on the selected date
            # This prevents showing trucks that are already assigned to other customers
            booked_truck_ids = db.session.query(TruckAvailability.TruckID).filter(
                TruckAvailability.BookedDate == check_date,
                TruckAvailability.Status == 'Booked'
            ).subquery()
            
            # STEP 2: Query available trucks with defensive programming
            # Try to use IsActive column if it exists, fallback if it doesn't
            try:
                # Primary query: Get trucks that are Available, Active, and not booked
                query = Truck.query.filter(
                    Truck.Status == 'Available',           # Truck is in service
                    (Truck.IsActive != False),             # Truck is active (includes True and NULL)
                    ~Truck.TruckID.in_(booked_truck_ids)   # Truck is not booked on selected date
                )
            except Exception:
                # Fallback query if IsActive column doesn't exist in database
                query = Truck.query.filter(
                    Truck.Status == 'Available',
                    ~Truck.TruckID.in_(booked_truck_ids)
                )
            
            # STEP 3: Apply truck type filter if customer specified one
            if truck_type:
                query = query.filter(Truck.TruckType == truck_type)
            
            # Execute the query to get all available trucks
            available_trucks = query.all()
            
            # STEP 4: Count trucks by type for summary display
            # Creates dictionary like {'Mazda': 5, '6-Wheeler': 3, '10-Wheeler': 2}
            truck_counts = {}
            for truck in available_trucks:
                # Get current count for this truck type (0 if first occurrence)
                current_count = truck_counts.get(truck.TruckType, 0)
                # Increment count by 1
                truck_counts[truck.TruckType] = current_count + 1
            
            # Return results page with availability data
            return render_template('customer/check_availability.html', 
                                 selected_date=selected_date,      # Date customer searched for
                                 truck_type=truck_type,            # Truck type filter applied
                                 available_trucks=available_trucks, # List of available truck objects
                                 truck_counts=truck_counts,        # Summary count by truck type
                                 truck_rates=truck_rates,          # Current pricing information
                                 searched=True)                    # Flag to show results section
                                 
        except ValueError:
            # Handle invalid date format from form submission
            flash("Invalid date format", "danger")
    
    # GET request: Show initial availability check form
    return render_template('customer/check_availability.html', 
                         truck_rates=truck_rates,  # Show current rates on form
                         searched=False)           # Hide results section
