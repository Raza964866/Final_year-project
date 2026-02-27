from app import db
from sqlalchemy.dialects.mysql import ENUM
from datetime import datetime
import uuid

class Admin(db.Model):
    __tablename__ = 'Admin'

    AdminID = db.Column(db.Integer, primary_key=True)
    Name = db.Column(db.String(255), nullable=False)
    Email = db.Column(db.String(255), nullable=False, unique=True)
    Password = db.Column(db.String(255), nullable=False)

    def __init__(self, name, email, password):
        self.Name = name
        self.Email = email
        self.Password = password
        
        

class Staff(db.Model):
    __tablename__ = 'Staff'

    StaffID = db.Column(db.Integer, primary_key=True)
    Name = db.Column(db.String(255), nullable=False)
    Email = db.Column(db.String(255), nullable=False, unique=True)
    Password = db.Column(db.String(255), nullable=False)
    Phone = db.Column(db.String(20))
    CNIC = db.Column(db.String(25), nullable=False, unique=True)
    Status = db.Column(ENUM('Active', 'Inactive', 'On Leave'), default='Inactive')

    def __init__(self, name, email, password, phone, cnic, status='Inactive'):
        self.Name = name
        self.Email = email
        self.Password = password
        self.Phone = phone
        self.CNIC = cnic 
        self.Status = status


        

class Customer(db.Model):
    __tablename__ = 'Customer'

    CustomerID = db.Column(db.Integer, primary_key=True)
    Name = db.Column(db.String(255), nullable=False)
    Email = db.Column(db.String(255), nullable=False, unique=True) # Indexed by unique constraint
    Password = db.Column(db.String(255), nullable=False)
    Phone = db.Column(db.String(20), nullable=False)
    Address = db.Column(db.Text, nullable=False)
    Cnic = db.Column(db.String(25), nullable=False, unique=True)

    def __init__(self, name, email, password, phone, address, cnic):
        self.Name = name
        self.Email = email
        self.Password = password
        self.Phone = phone
        self.Address = address
        self.Cnic = cnic

class TruckOwner(db.Model):
    __tablename__ = 'TruckOwner'

    TruckOwnerID = db.Column(db.Integer, primary_key=True)
    Name = db.Column(db.String(255), nullable=False)
    Email = db.Column(db.String(255), nullable=False, unique=True)
    Password = db.Column(db.String(255), nullable=False)
    Phone = db.Column(db.String(20), unique=True)
    CNIC = db.Column(db.String(25), unique=True)

    def __init__(self, name, email, password, phone, cnic):
        self.Name = name
        self.Email = email
        self.Password = password
        self.Phone = phone
        self.CNIC = cnic

class Truck(db.Model):
    __tablename__ = 'truck'

    TruckID = db.Column(db.Integer, primary_key=True, autoincrement=True)
    TruckOwnerID = db.Column(db.Integer, db.ForeignKey('TruckOwner.TruckOwnerID'), nullable=False)
    TruckNumber = db.Column(db.String(50), nullable=False)
    TruckType = db.Column(db.String(50), nullable=False, default='Mazda')
    Status = db.Column(db.String(50), nullable=False, default='Pending')
    IsActive = db.Column(db.Boolean, nullable=False, default=True)

    truck_owner = db.relationship('TruckOwner', backref='trucks')

    def __init__(self, truck_owner_id, truck_number, truck_type='Mazda', status='Pending', is_active=True):
        self.TruckOwnerID = truck_owner_id
        self.TruckNumber = truck_number
        self.TruckType = truck_type
        self.Status = status
        self.IsActive = is_active

class Booking(db.Model):
    __tablename__ = 'Booking'

    BookingID = db.Column(db.Integer, primary_key=True, autoincrement=True)
    CustomerID = db.Column(db.Integer, db.ForeignKey('Customer.CustomerID'), nullable=False)
    BookingDate = db.Column(db.DateTime, nullable=False)
    MoveDate = db.Column(db.DateTime, nullable=False)
    PickupAddress = db.Column(db.String(255), nullable=False)
    DropoffAddress = db.Column(db.String(255), nullable=False)
    NumberOfTrucks = db.Column(db.Integer, nullable=False, default=1)
    TruckType = db.Column(db.String(50), nullable=False, default='Mazda')
    Distance = db.Column(db.Numeric(10, 2))
    Status = db.Column(db.String(50), index=True) # Added index for performance
    ReferenceNumber = db.Column(db.String(100), nullable=False, unique=True)
    ApprovalDate = db.Column(db.DateTime)  # Track when booking was approved
    CancellationDate = db.Column(db.DateTime)
    CancellationFee = db.Column(db.Numeric(10, 2))
    CancellationStatus = db.Column(ENUM('Canceled', 'Pending', 'Completed', 'Rejected', 'Auto-Cancelled'), default='Pending')

    customer = db.relationship('Customer', backref='bookings')

    def __init__(self, customer_id, move_date, pickup_address, dropoff_address, number_of_trucks=1, truck_type='Mazda'):
        from datetime import timedelta
        self.CustomerID = customer_id
        self.BookingDate = datetime.utcnow()
        self.MoveDate = move_date
        self.PickupAddress = pickup_address
        self.DropoffAddress = dropoff_address
        self.NumberOfTrucks = number_of_trucks
        self.TruckType = truck_type
        self.Status = 'Pending'
        self.CancellationDate = move_date - timedelta(hours=48)
        self.ReferenceNumber = f"BK{datetime.now().strftime('%Y%m%d')}{str(uuid.uuid4())[:8].upper()}"
    
    @property
    def staff(self):
        if hasattr(self, 'staff_assignments') and self.staff_assignments:
            return [assignment.staff for assignment in self.staff_assignments]
        return []
    
    @property
    def trucks(self):
        if hasattr(self, 'truck_assignments') and self.truck_assignments:
            return [assignment.truck for assignment in self.truck_assignments]
        return []

class Payment(db.Model):
    __tablename__ = 'payment'

    PaymentID = db.Column(db.Integer, primary_key=True, autoincrement=True)
    BookingID = db.Column(db.Integer, db.ForeignKey('Booking.BookingID'), nullable=False)
    Amount = db.Column(db.Numeric(10, 2), nullable=False)
    PaymentDate = db.Column(db.DateTime, nullable=False)
    PaymentStatus = db.Column(db.String(50), nullable=False)
    RefundStatus = db.Column(ENUM('Pending', 'Refunded', 'Not Applicable'), default='Not Applicable')
    RefundAmount = db.Column(db.Numeric(10, 2))

    booking = db.relationship('Booking', backref='payments')

class BookingStaff(db.Model):
    __tablename__ = 'booking_staff'

    BookingID = db.Column(db.Integer, db.ForeignKey('Booking.BookingID'), primary_key=True)
    StaffID = db.Column(db.Integer, db.ForeignKey('Staff.StaffID'), primary_key=True)

    staff = db.relationship('Staff', backref='booking_assignments')
    booking = db.relationship('Booking', backref='staff_assignments')

class BookingTruck(db.Model):
    __tablename__ = 'booking_truck'

    BookingID = db.Column(db.Integer, db.ForeignKey('Booking.BookingID'), primary_key=True)
    TruckID = db.Column(db.Integer, db.ForeignKey('truck.TruckID'), primary_key=True)

    truck = db.relationship('Truck', backref='booking_assignments')
    booking = db.relationship('Booking', backref='truck_assignments')

class BookingTruckRequirement(db.Model):
    __tablename__ = 'booking_truck_requirement'

    RequirementID = db.Column(db.Integer, primary_key=True, autoincrement=True)
    BookingID = db.Column(db.Integer, db.ForeignKey('Booking.BookingID'), nullable=False)
    TruckType = db.Column(db.String(50), nullable=False)
    Quantity = db.Column(db.Integer, nullable=False)

    booking = db.relationship('Booking', backref='truck_requirements')

    def __init__(self, booking_id, truck_type, quantity):
        self.BookingID = booking_id
        self.TruckType = truck_type
        self.Quantity = quantity

class TruckAvailability(db.Model):
    __tablename__ = 'truck_availability'

    AvailabilityID = db.Column(db.Integer, primary_key=True, autoincrement=True)
    TruckID = db.Column(db.Integer, db.ForeignKey('truck.TruckID'), nullable=False)
    BookingID = db.Column(db.Integer, db.ForeignKey('Booking.BookingID'), nullable=False)
    BookedDate = db.Column(db.Date, nullable=False)
    Status = db.Column(db.String(20), nullable=False, default='Booked')

    truck = db.relationship('Truck', backref='availability_records')
    booking = db.relationship('Booking', backref='truck_availability')

    def __init__(self, truck_id, booking_id, booked_date, status='Booked'):
        self.TruckID = truck_id
        self.BookingID = booking_id
        self.BookedDate = booked_date
        self.Status = status

class Tracking(db.Model):
    __tablename__ = 'tracking'

    TrackingID = db.Column(db.Integer, primary_key=True, autoincrement=True)
    BookingID = db.Column(db.Integer, db.ForeignKey('Booking.BookingID'), nullable=False)
    TrackingCode = db.Column(db.String(100), nullable=False, unique=True)
    IsActive = db.Column(db.Boolean, default=True)
    CreatedDate = db.Column(db.DateTime, nullable=False)
    Latitude = db.Column(db.Float)
    Longitude = db.Column(db.Float)
    LastUpdated = db.Column(db.DateTime)

    booking = db.relationship('Booking', backref='tracking')

class TruckPricing(db.Model):
    __tablename__ = 'truck_pricing'

    PricingID = db.Column(db.Integer, primary_key=True, autoincrement=True)
    TruckType = db.Column(db.String(50), nullable=False, unique=True)
    BasePrice = db.Column(db.Numeric(10, 2), nullable=False)
    PricePerKm = db.Column(db.Numeric(10, 2), nullable=False)
    LastUpdated = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    def __init__(self, truck_type, base_price, price_per_km):
        self.TruckType = truck_type
        self.BasePrice = base_price
        self.PricePerKm = price_per_km

class Review(db.Model):
    __tablename__ = 'review'

    ReviewID = db.Column(db.Integer, primary_key=True, autoincrement=True)
    BookingID = db.Column(db.Integer, db.ForeignKey('Booking.BookingID'), nullable=False)
    CustomerID = db.Column(db.Integer, db.ForeignKey('Customer.CustomerID'), nullable=False)
    ReviewType = db.Column(ENUM('Service', 'Truck', 'Staff'), nullable=False)
    TruckID = db.Column(db.Integer, db.ForeignKey('truck.TruckID'), nullable=True)
    StaffID = db.Column(db.Integer, db.ForeignKey('Staff.StaffID'), nullable=True)
    Rating = db.Column(db.Integer, nullable=False)
    Comment = db.Column(db.Text)
    ReviewDate = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    booking = db.relationship('Booking', backref='reviews')
    customer = db.relationship('Customer', backref='reviews')
    truck = db.relationship('Truck', backref='reviews')
    staff = db.relationship('Staff', backref='reviews')

    def __init__(self, booking_id, customer_id, review_type, rating, comment=None, truck_id=None, staff_id=None):
        self.BookingID = booking_id
        self.CustomerID = customer_id
        self.ReviewType = review_type
        self.Rating = rating
        self.Comment = comment
        self.TruckID = truck_id
        self.StaffID = staff_id
