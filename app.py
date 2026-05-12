from flask import Flask, render_template, request, redirect, url_for, flash, make_response, session, jsonify
from functools import wraps
import uuid, os, qrcode
from utils.aws_helpers import (upload_photo, get_all_concerts, add_concert, get_concert, 
                               delete_concert, book_ticket, get_ticket, register_user, 
                               verify_login, get_user_by_email, get_tickets_by_email,
                               get_all_promotions, add_promotion, delete_promotion, update_concert,
                               update_user, update_ticket_status, validate_ticket, get_all_tickets)

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.secret_key = 'supersecretkey'

os.makedirs('static/qris', exist_ok=True)

@app.before_request
def check_user_sync():
    if 'user_email' in session:
        user = get_user_by_email(session['user_email'])
        if not user:
            session.clear()

# Context processor to inject user session info globally
@app.context_processor
def inject_user():
    user = None
    if 'user_email' in session:
        user = get_user_by_email(session['user_email'])
    return dict(current_user=user)

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_email' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login_route'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_email' not in session or session.get('user_role') != 'admin':
            flash('Admin access required.', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

@app.template_filter('currency')
def currency_format(value):
    try:
        return f"Rp {int(float(value)):,}".replace(',', '.')
    except (ValueError, TypeError):
        return "Rp 0"

# --- AUTH ROUTES ---

@app.route('/login', methods=['GET', 'POST'])
def login_route():
    if 'user_email' in session:
        if session.get('user_role') == 'admin':
            return redirect(url_for('dashboard_admin'))
        return redirect(url_for('dashboard_member'))

    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        user = verify_login(email, password)
        if user:
            session['user_email'] = user['email']
            session['user_role'] = user.get('role', 'member')
            flash('Welcome back!', 'success')
            if session['user_role'] == 'admin':
                return redirect(url_for('dashboard_admin'))
            return redirect(url_for('dashboard_member'))
        else:
            flash('Invalid email or password.', 'danger')
            
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register_route():
    if 'user_email' in session:
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        whatsapp = request.form.get('whatsapp', '')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password', '')
        
        if password != confirm_password:
            flash('Password dan Konfirmasi Password tidak cocok!', 'danger')
            return redirect(url_for('register_route'))
        
        # Hardcode initial admin for testing purposes
        role = 'admin' if email == 'admin@tixketz.com' else 'member'
        
        success = register_user(email, password, name, whatsapp, role)
        if success:
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('login_route'))
        else:
            flash('Email is already registered.', 'danger')
            
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login_route'))

@app.route('/tentang')
def tentang():
    return render_template('tentang.html')

@app.route('/hubungi')
def hubungi():
    return render_template('hubungi.html')

# --- CORE ROUTES ---

@app.route('/api/search')
def api_search():
    search_query = request.args.get('q', '')
    if not search_query:
        return jsonify([])
    # Limit results to 5 to avoid overflowing the modal
    concerts = get_all_concerts(search_query)[:5]
    return jsonify(concerts)

@app.route('/')
def index():
    search_query = request.args.get('q', '')
    concerts = get_all_concerts(search_query)
    promotions = get_all_promotions()
    # Limit concerts on homepage to 5 for "Rekomendasi Event"
    recommended = concerts[:5] if concerts else []
    return render_template('index.html', concerts=recommended, promotions=promotions, search_query=search_query)

@app.route('/jelajah')
def jelajah_route():
    search_query = request.args.get('q', '')
    concerts = get_all_concerts(search_query)
    return render_template('jelajah.html', concerts=concerts, search_query=search_query)

@app.route('/concert/<concert_id>')
def concert_detail(concert_id):
    concert = get_concert(concert_id)
    if not concert:
        flash('Concert not found!', 'danger')
        return redirect(url_for('index'))
    return render_template('detail.html', concert=concert)

@app.route('/dashboard')
@login_required
def dashboard_member():
    if session.get('user_role') == 'admin':
        return redirect(url_for('dashboard_admin'))
    return redirect(url_for('member_tiket_transaksi'))

def _build_tickets(email):
    """Helper: fetch tickets and attach concert info."""
    tickets = get_tickets_by_email(email)
    for t in tickets:
        concert = get_concert(t['concert_id'])
        # Ensure status is preserved for filtering in templates
        t.setdefault('status', 'pending_payment')
        
        if concert:
            t['concert_title'] = concert.get('title', '')
            t['concert_date'] = concert.get('date', '')
            t['concert_time'] = concert.get('time', '')
            t['concert_location'] = concert.get('location', '')
            t['concert_photo'] = concert.get('photo_url', '')
        else:
            t.setdefault('concert_title', 'Unknown')
            t.setdefault('concert_date', '')
            t.setdefault('concert_time', '')
            t.setdefault('concert_location', '')
            t.setdefault('concert_photo', '')
    return tickets

@app.route('/member/tiket-transaksi')
@login_required
def member_tiket_transaksi():
    if session.get('user_role') == 'admin':
        return redirect(url_for('dashboard_admin'))
    tickets = _build_tickets(session['user_email'])
    return render_template('member/tiket_transaksi.html', tickets=tickets, active='tiket-transaksi')

@app.route('/member/tiket-personal')
@login_required
def member_tiket_personal():
    if session.get('user_role') == 'admin':
        return redirect(url_for('dashboard_admin'))
    tickets = _build_tickets(session['user_email'])
    return render_template('member/tiket_personal.html', tickets=tickets, active='tiket-personal')

@app.route('/member/transaksi')
@login_required
def member_transaksi():
    if session.get('user_role') == 'admin':
        return redirect(url_for('dashboard_admin'))
    tickets = _build_tickets(session['user_email'])
    return render_template('member/transaksi.html', tickets=tickets, active='transaksi')

@app.route('/member/profil', methods=['GET', 'POST'])
@login_required
def member_profil():
    if session.get('user_role') == 'admin':
        return redirect(url_for('dashboard_admin'))
    
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        whatsapp = request.form.get('whatsapp', '').strip()
        avatar_url = None

        # Handle avatar upload
        if 'avatar' in request.files and request.files['avatar'].filename != '':
            file = request.files['avatar']
            key = f"avatar_{session['user_email']}_{uuid.uuid4()}_{file.filename}"
            avatar_url = upload_photo(file, key)

        update_user(session['user_email'], name=name, whatsapp=whatsapp, avatar_url=avatar_url)
        flash('Profil berhasil diperbarui!', 'success')
        return redirect(url_for('member_profil'))

    return render_template('member/profil.html', active='profil')

@app.route('/admin')
@admin_required
def dashboard_admin():
    concerts = get_all_concerts()
    promotions = get_all_promotions()
    
    # Get ticket data for the validation tab
    all_tickets = get_all_tickets()
    for t in all_tickets:
        c = get_concert(t['concert_id'])
        t['concert_title'] = c['title'] if c else 'Unknown'
        
    total_active = len([t for t in all_tickets if t.get('status') == 'active'])
    total_used = len([t for t in all_tickets if t.get('status') == 'used'])
    
    return render_template('dashboard_admin.html', 
                           concerts=concerts, 
                           promotions=promotions, 
                           tickets=all_tickets,
                           total_active=total_active,
                           total_used=total_used)

@app.route('/admin/gate')
@admin_required
def admin_gate():
    concerts = get_all_concerts()
    # For simplicity, we scan all tickets and filter. In production, we'd use GSI.
    all_tickets = get_all_tickets()
    
    # Enrichment
    for t in all_tickets:
        c = get_concert(t['concert_id'])
        t['concert_title'] = c['title'] if c else 'Unknown'
    
    # Calculate counters
    total_active = len([t for t in all_tickets if t.get('status') == 'active'])
    total_used = len([t for t in all_tickets if t.get('status') == 'used'])
    
    return render_template('admin/gate.html', tickets=all_tickets, total_active=total_active, total_used=total_used)

@app.route('/api/admin/validate-ticket', methods=['POST'])
@admin_required
def api_validate_ticket():
    ticket_id = request.json.get('ticket_id')
    if not ticket_id:
        return jsonify({'success': False, 'message': 'Ticket ID missing'}), 400
    
    success, message = validate_ticket(ticket_id, session['user_email'])
    return jsonify({'success': success, 'message': message})

@app.route('/payment/confirm/<ticket_id>')
@login_required
def payment_confirm_simulation(ticket_id):
    # Simulate a successful payment callback
    update_ticket_status(ticket_id, 'active')
    flash('Pembayaran berhasil! Tiket Anda sekarang aktif.', 'success')
    return redirect(url_for('ticket_success', ticket_id=ticket_id))

@app.route('/admin/add', methods=['GET','POST'])
@admin_required
def add_concert_route():
    if request.method == 'POST':
        file = request.files['photo']
        key = f"{uuid.uuid4()}_{file.filename}"
        url = upload_photo(file, key)
        add_concert(request.form, photo_url=url)
        flash('Event created successfully!', 'success')
        return redirect(url_for('dashboard_admin'))
    return render_template('konser_form.html')

@app.route('/admin/delete/<concert_id>')
@admin_required
def delete_concert_route(concert_id):
    delete_concert(concert_id)
    flash('Event deleted successfully!', 'success')
    return redirect(url_for('dashboard_admin'))

@app.route('/admin/edit/<concert_id>', methods=['GET', 'POST'])
@admin_required
def edit_concert_route(concert_id):
    concert = get_concert(concert_id)
    if not concert:
        flash('Concert not found!', 'danger')
        return redirect(url_for('dashboard_admin'))
        
    if request.method == 'POST':
        url = None
        if 'photo' in request.files and request.files['photo'].filename != '':
            file = request.files['photo']
            key = f"{uuid.uuid4()}_{file.filename}"
            url = upload_photo(file, key)
            
        update_concert(concert_id, request.form, photo_url=url)
        flash('Event updated successfully!', 'success')
        return redirect(url_for('dashboard_admin'))
        
    return render_template('konser_edit.html', concert=concert)

@app.route('/admin/promotions/add', methods=['POST'])
@admin_required
def add_promotion_route():
    file = request.files.get('photo')
    if not file or file.filename == '':
        flash('No image provided.', 'danger')
        return redirect(url_for('dashboard_admin'))
    title = request.form.get('title', 'Promo')
    key = f"promo_{uuid.uuid4()}_{file.filename}"
    url = upload_photo(file, key)
    add_promotion(title, url)
    flash('Promotion banner added successfully!', 'success')
    # Detect if this is a fetch/XHR request (from Cropper.js submit)
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or 'application/json' in request.headers.get('Accept', ''):
        return jsonify({'redirect': url_for('dashboard_admin')})
    return redirect(url_for('dashboard_admin'))

@app.route('/admin/promotions/delete/<promo_id>')
@admin_required
def delete_promotion_route(promo_id):
    delete_promotion(promo_id)
    flash('Promotion banner deleted successfully!', 'success')
    return redirect(url_for('dashboard_admin'))

@app.route('/book/<concert_id>', methods=['GET', 'POST'])
@login_required
def book_route(concert_id):
    concert = get_concert(concert_id)
    if not concert:
        flash('Concert not found!', 'danger')
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        ticket_id = book_ticket(concert_id, request.form)
        
        # Generate QRIS
        qr = qrcode.make(f"PAYMENT-QRIS-{ticket_id}")
        qr_path = os.path.join('static', 'qris', f"{ticket_id}.png")
        qr.save(qr_path)
        
        return redirect(url_for('ticket_success', ticket_id=ticket_id))
    return render_template('book.html', concert=concert)

@app.route('/ticket_success/<ticket_id>')
@login_required
def ticket_success(ticket_id):
    ticket = get_ticket(ticket_id)
    if not ticket or ticket.get('email') != session['user_email']:
        flash('Unauthorized access to ticket.', 'danger')
        return redirect(url_for('index'))
    concert = get_concert(ticket['concert_id'])
    return render_template('ticket_success.html', ticket=ticket, concert=concert)

@app.route('/ticket/<ticket_id>/pdf')
def download_pdf(ticket_id):
    ticket = get_ticket(ticket_id)
    if not ticket:
        return redirect(url_for('index'))
    
    concert = get_concert(ticket['concert_id'])
    
    html = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <title>E-Ticket: {concert['title']}</title>
        <style>
            body {{ font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif; padding: 40px; color: #333; }}
            .ticket-box {{ border: 2px dashed #666; padding: 30px; max-width: 800px; margin: 0 auto; border-radius: 10px; }}
            .header {{ text-align: center; border-bottom: 2px solid #333; padding-bottom: 20px; margin-bottom: 20px; }}
            .header h1 {{ margin: 0; color: #000; text-transform: uppercase; }}
            .row {{ display: flex; justify-content: space-between; margin-bottom: 10px; }}
            .label {{ color: #777; font-size: 0.9em; text-transform: uppercase; }}
            .val {{ font-size: 1.2em; font-weight: bold; color: #000; }}
            .footer {{ margin-top: 30px; text-align: center; font-style: italic; color: #555; }}
            
            @media print {{
                body {{ padding: 0; }}
                .ticket-box {{ border: none; }}
            }}
        </style>
    </head>
    <body>
        <div class="ticket-box">
            <div class="header">
                <h1>{concert['title']}</h1>
                <p>OFFICIAL E-TICKET</p>
            </div>
            
            <div class="row">
                <div>
                    <div class="label">Ticket Holder</div>
                    <div class="val">{ticket['name']}</div>
                </div>
                <div style="text-align: right;">
                    <div class="label">Ticket ID</div>
                    <div class="val" style="letter-spacing: 1px;">{ticket['ticket_id']}</div>
                </div>
            </div>
            
            <div class="row" style="margin-top: 20px;">
                <div>
                    <div class="label">Date & Time</div>
                    <div class="val">{concert['date']} • {concert.get('time', 'TBA')}</div>
                </div>
                <div style="text-align: right;">
                    <div class="label">Venue</div>
                    <div class="val">{concert.get('location', 'TBA')}</div>
                </div>
            </div>
            
            <div class="row" style="margin-top: 20px; border-top: 1px solid #ccc; padding-top: 20px;">
                <div>
                    <div class="label">Type</div>
                    <div class="val">{ticket['ticket_type']}</div>
                </div>
                <div style="text-align: center;">
                    <div class="label">Qty</div>
                    <div class="val">{ticket['qty']}</div>
                </div>
                <div style="text-align: right;">
                    <div class="label">Total Paid</div>
                    <div class="val">Rp {int(float(ticket['total_price'])):,}</div>
                </div>
            </div>
            
            <div class="footer">
                Please present this E-Ticket at the entrance.<br>
                Valid for {ticket['qty']} person(s).
            </div>
        </div>
        
        <script>
            window.onload = function() {{
                window.print();
            }};
        </script>
    </body>
    </html>
    """
    return html

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
