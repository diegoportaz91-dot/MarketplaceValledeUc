import os
import json
from flask import render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename
from app import app, db
from models import Vehicle, Admin, Click, VehicleView, ClientRequest
from datetime import datetime
import urllib.parse

def allowed_file(filename):
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    vehicles = Vehicle.query.filter_by(is_active=True).order_by(Vehicle.created_at.desc()).all()
    
    # Get most viewed vehicles for the carousel
    from sqlalchemy import func
    most_viewed_vehicles = db.session.query(
        Vehicle
    ).outerjoin(VehicleView).filter(
        Vehicle.is_active == True
    ).group_by(Vehicle.id).order_by(
        func.count(VehicleView.id).desc()
    ).limit(10).all()
    
    return render_template('index.html', vehicles=vehicles, most_viewed_vehicles=most_viewed_vehicles)

@app.route('/vehicle/<int:id>')
def vehicle_detail(id):
    vehicle = Vehicle.query.get_or_404(id)
    
    # Track view
    view = VehicleView(
        vehicle_id=vehicle.id,
        ip_address=request.remote_addr,
        user_agent=request.headers.get('User-Agent', '')[:500]
    )
    db.session.add(view)
    db.session.commit()
    
    return render_template('vehicle_detail.html', vehicle=vehicle)

@app.route('/track_click/<int:vehicle_id>/<click_type>')
def track_click(vehicle_id, click_type):
    vehicle = Vehicle.query.get_or_404(vehicle_id)
    
    # Track click
    click = Click(
        vehicle_id=vehicle_id,
        click_type=click_type,
        ip_address=request.remote_addr,
        user_agent=request.headers.get('User-Agent', '')[:500]
    )
    db.session.add(click)
    db.session.commit()
    
    # Generate WhatsApp URL
    if click_type == 'whatsapp':
        message = vehicle.get_whatsapp_contact_message()
    elif click_type == 'offer':
        offer_amount = request.args.get('offer', '0')
        try:
            offer_amount = int(offer_amount.replace('.', '').replace(',', ''))
        except:
            offer_amount = 0
        message = vehicle.get_whatsapp_offer_message(offer_amount)
    else:
        message = f"Consulta sobre: {vehicle.title}"
    
    whatsapp_url = f"https://wa.me/{vehicle.whatsapp_number.replace('+', '')}?text={urllib.parse.quote(message)}"
    return redirect(whatsapp_url)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        admin = Admin.query.filter_by(username=username).first()
        
        if admin and check_password_hash(admin.password_hash, password):
            session.permanent = True  # Enable session timeout
            session['admin_logged_in'] = True
            session['admin_id'] = admin.id
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Credenciales inválidas', 'error')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('admin_logged_in', None)
    session.pop('admin_id', None)
    return redirect(url_for('index'))

@app.route('/admin')
@app.route('/panel')
def admin_dashboard():
    if not session.get('admin_logged_in'):
        return redirect(url_for('login'))
    
    # Get statistics
    total_vehicles = Vehicle.query.filter_by(is_active=True).count()
    total_whatsapp_clicks = Click.query.filter_by(click_type='whatsapp').count()
    total_offer_clicks = Click.query.filter_by(click_type='offer').count()
    total_views = VehicleView.query.count()
    
    # Most viewed vehicles
    from sqlalchemy import func
    most_viewed = db.session.query(
        Vehicle.id,
        Vehicle.title,
        Vehicle.price,
        func.count(VehicleView.id).label('view_count'),
        func.count(Click.id).label('click_count')
    ).outerjoin(VehicleView).outerjoin(Click).filter(
        Vehicle.is_active == True
    ).group_by(Vehicle.id).order_by(
        func.count(VehicleView.id).desc()
    ).limit(10).all()
    
    vehicles = Vehicle.query.filter_by(is_active=True).order_by(Vehicle.created_at.desc()).all()
    
    stats = {
        'total_vehicles': total_vehicles,
        'total_whatsapp_clicks': total_whatsapp_clicks,
        'total_offer_clicks': total_offer_clicks,
        'total_views': total_views,
        'most_viewed': most_viewed
    }
    
    return render_template('admin_dashboard.html', stats=stats, vehicles=vehicles)

@app.route('/admin/add_vehicle', methods=['GET', 'POST'])
def add_vehicle():
    if not session.get('admin_logged_in'):
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        # Handle form submission
        # Clean price input (remove dots, commas, and spaces)
        price_str = request.form['price'].replace('.', '').replace(',', '').replace(' ', '')
        
        vehicle = Vehicle(
            title=request.form['title'],
            description=request.form['description'],
            price=int(price_str),
            currency=request.form.get('currency', 'ARS'),
            year=int(request.form['year']) if request.form['year'] else None,
            brand=request.form['brand'],
            model=request.form['model'],
            kilometers=int(request.form['kilometers'].replace('.', '').replace(',', '').replace(' ', '')) if request.form['kilometers'] else None,
            fuel_type=request.form['fuel_type'],
            transmission=request.form['transmission'],
            color=request.form['color'],
            whatsapp_number=request.form['whatsapp_number']
        )
        
        # Handle uploaded images
        image_urls = []
        if 'vehicle_images' in request.files:
            files = request.files.getlist('vehicle_images')
            for file in files:
                if file and file.filename and allowed_file(file.filename):
                    # Generate unique filename
                    filename = secure_filename(file.filename)
                    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
                    filename = f"{timestamp}_{filename}"
                    
                    # Save file
                    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                    file.save(file_path)
                    
                    # Store relative URL
                    image_urls.append(f"uploads/{filename}")
        
        vehicle.images = json.dumps(image_urls)
        
        db.session.add(vehicle)
        db.session.commit()
        
        flash('Vehículo agregado exitosamente', 'success')
        return redirect(url_for('admin_dashboard'))
    
    return render_template('add_vehicle.html')

@app.route('/admin/edit_vehicle/<int:id>', methods=['GET', 'POST'])
def edit_vehicle(id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('login'))
    
    vehicle = Vehicle.query.get_or_404(id)
    
    if request.method == 'POST':
        # Update vehicle data
        price_str = request.form['price'].replace('.', '').replace(',', '').replace(' ', '')
        
        vehicle.title = request.form['title']
        vehicle.description = request.form['description']
        vehicle.price = int(price_str)
        vehicle.currency = request.form.get('currency', 'ARS')
        vehicle.year = int(request.form['year']) if request.form['year'] else None
        vehicle.brand = request.form['brand']
        vehicle.model = request.form['model']
        vehicle.kilometers = int(request.form['kilometers'].replace('.', '').replace(',', '').replace(' ', '')) if request.form['kilometers'] else None
        vehicle.fuel_type = request.form['fuel_type']
        vehicle.transmission = request.form['transmission']
        vehicle.color = request.form['color']
        vehicle.whatsapp_number = request.form['whatsapp_number']
        
        # Handle new uploaded images
        if 'vehicle_images' in request.files:
            files = request.files.getlist('vehicle_images')
            if any(file.filename for file in files):  # If new images are uploaded
                new_image_urls = []
                for file in files:
                    if file and file.filename and allowed_file(file.filename):
                        filename = secure_filename(file.filename)
                        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
                        filename = f"{timestamp}_{filename}"
                        
                        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                        file.save(file_path)
                        
                        new_image_urls.append(f"uploads/{filename}")
                
                if new_image_urls:  # Replace images only if new ones were uploaded
                    vehicle.images = json.dumps(new_image_urls)
        
        db.session.commit()
        flash('Vehículo actualizado exitosamente', 'success')
        return redirect(url_for('admin_dashboard'))
    
    return render_template('edit_vehicle.html', vehicle=vehicle)

@app.route('/admin/delete_vehicle/<int:id>', methods=['POST'])
def delete_vehicle(id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('login'))
    
    vehicle = Vehicle.query.get_or_404(id)
    
    # Delete associated images from filesystem
    if vehicle.images:
        image_urls = json.loads(vehicle.images)
        for image_url in image_urls:
            if image_url.startswith('uploads/'):
                image_path = os.path.join('static', image_url)
                if os.path.exists(image_path):
                    try:
                        os.remove(image_path)
                    except OSError:
                        pass  # Ignore if file can't be deleted
    
    # Delete vehicle from database
    db.session.delete(vehicle)
    db.session.commit()
    
    flash('Vehículo eliminado exitosamente', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/solicitar-publicacion', methods=['GET', 'POST'])
def client_request():
    if request.method == 'POST':
        # Handle form submission
        price_str = request.form['price'].replace('.', '').replace(',', '').replace(' ', '')
        
        client_request = ClientRequest(
            full_name=request.form['full_name'],
            dni=request.form['dni'],
            phone_number=request.form['phone_number'],
            location=request.form['location'],
            address=request.form.get('address', ''),
            title=request.form['title'],
            description=request.form['description'],
            price=int(price_str),
            currency=request.form['currency'],
            year=int(request.form['year']) if request.form['year'] else None,
            brand=request.form['brand'],
            model=request.form['model'],
            kilometers=int(request.form['kilometers'].replace('.', '').replace(',', '').replace(' ', '')) if request.form['kilometers'] else None,
            fuel_type=request.form['fuel_type'],
            transmission=request.form['transmission'],
            color=request.form['color']
        )
        
        # Handle uploaded images
        image_urls = []
        if 'vehicle_images' in request.files:
            files = request.files.getlist('vehicle_images')
            for file in files:
                if file and file.filename and allowed_file(file.filename):
                    # Generate unique filename
                    filename = secure_filename(file.filename)
                    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
                    filename = f"client_{timestamp}_{filename}"
                    
                    # Save file
                    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                    file.save(file_path)
                    
                    # Store relative URL
                    image_urls.append(f"uploads/{filename}")
        
        client_request.images = json.dumps(image_urls)
        
        db.session.add(client_request)
        db.session.commit()
        
        flash('Tu solicitud ha sido enviada exitosamente. La revisaremos y te contactaremos pronto.', 'success')
        return redirect(url_for('index'))
    
    return render_template('client_request.html')

@app.route('/admin/solicitudes-pendientes')
def admin_pending_requests():
    if not session.get('admin_logged_in'):
        return redirect(url_for('login'))
    
    pending_requests = ClientRequest.query.filter_by(status='pending').order_by(ClientRequest.created_at.desc()).all()
    
    return render_template('admin_pending_requests.html', requests=pending_requests)

@app.route('/admin/procesar-solicitud/<int:request_id>/<action>')
def process_client_request(request_id, action):
    if not session.get('admin_logged_in'):
        return redirect(url_for('login'))
    
    client_request = ClientRequest.query.get_or_404(request_id)
    admin_id = session.get('admin_id')
    
    if action == 'approve':
        # Create vehicle from client request
        vehicle = Vehicle(
            title=client_request.title,
            description=client_request.description,
            price=client_request.price,
            currency=client_request.currency,
            year=client_request.year,
            brand=client_request.brand,
            model=client_request.model,
            kilometers=client_request.kilometers,
            fuel_type=client_request.fuel_type,
            transmission=client_request.transmission,
            color=client_request.color,
            images=client_request.images,
            whatsapp_number=client_request.phone_number,
            client_request_id=client_request.id
        )
        
        db.session.add(vehicle)
        client_request.status = 'approved'
        client_request.processed_at = datetime.utcnow()
        client_request.processed_by_admin_id = admin_id
        
        flash(f'Solicitud aprobada y vehículo publicado: {vehicle.title}', 'success')
    
    elif action == 'reject':
        client_request.status = 'rejected'
        client_request.processed_at = datetime.utcnow()
        client_request.processed_by_admin_id = admin_id
        
        flash(f'Solicitud rechazada: {client_request.title}', 'warning')
    
    db.session.commit()
    return redirect(url_for('admin_pending_requests'))

@app.route('/admin/editar-solicitud/<int:request_id>', methods=['GET', 'POST'])
def edit_client_request(request_id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('login'))
    
    client_request = ClientRequest.query.get_or_404(request_id)
    
    if request.method == 'POST':
        # Update client request data
        price_str = request.form['price'].replace('.', '').replace(',', '').replace(' ', '')
        
        client_request.full_name = request.form['full_name']
        client_request.dni = request.form['dni']
        client_request.phone_number = request.form['phone_number']
        client_request.location = request.form['location']
        client_request.address = request.form.get('address', '')
        client_request.title = request.form['title']
        client_request.description = request.form['description']
        client_request.price = int(price_str)
        client_request.currency = request.form['currency']
        client_request.year = int(request.form['year']) if request.form['year'] else None
        client_request.brand = request.form['brand']
        client_request.model = request.form['model']
        client_request.kilometers = int(request.form['kilometers'].replace('.', '').replace(',', '').replace(' ', '')) if request.form['kilometers'] else None
        client_request.fuel_type = request.form['fuel_type']
        client_request.transmission = request.form['transmission']
        client_request.color = request.form['color']
        client_request.admin_notes = request.form.get('admin_notes', '')
        
        # Handle new uploaded images
        if 'vehicle_images' in request.files:
            files = request.files.getlist('vehicle_images')
            if any(file.filename for file in files):  # If new images are uploaded
                new_image_urls = []
                for file in files:
                    if file and file.filename and allowed_file(file.filename):
                        filename = secure_filename(file.filename)
                        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
                        filename = f"client_{timestamp}_{filename}"
                        
                        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                        file.save(file_path)
                        
                        new_image_urls.append(f"uploads/{filename}")
                
                if new_image_urls:  # Replace images only if new ones were uploaded
                    client_request.images = json.dumps(new_image_urls)
        
        db.session.commit()
        flash('Solicitud actualizada exitosamente', 'success')
        return redirect(url_for('admin_pending_requests'))
    
    return render_template('edit_client_request.html', client_request=client_request)


# Error handlers
@app.errorhandler(404)
def not_found_error(error):
    return render_template('base.html'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('base.html'), 500
