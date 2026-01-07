from flask import Flask, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import random, os, uuid

# ---------------- Setup ----------------
app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

UPLOAD_FOLDER = 'static/logos'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

db = SQLAlchemy(app)

# ---------------- Models ----------------
class Invoice(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    invoice_number = db.Column(db.String(20), unique=True, nullable=False)
    sender_name = db.Column(db.String(100), nullable=False)
    client_name = db.Column(db.String(100), nullable=False)
    invoice_date = db.Column(db.Date, nullable=False)
    logo = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    items = db.relationship('InvoiceItem', backref='invoice', lazy=True)

class InvoiceItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey('invoice.id'), nullable=False)
    item_name = db.Column(db.String(100), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Float, nullable=False)

# ---------------- Helpers ----------------
def generate_unique_invoice_number():
    while True:
        number = f"INV-{random.randint(100000, 999999)}"
        if not Invoice.query.filter_by(invoice_number=number).first():
            return number

# ---------------- Routes ----------------
@app.route('/')
def home():
    return redirect(url_for('create_invoice'))

@app.route('/create-invoice', methods=['GET','POST'])
def create_invoice():
    if request.method == 'POST':
        invoice_number = generate_unique_invoice_number()
        sender = request.form['sender']
        client = request.form['client']
        date = datetime.strptime(request.form['date'], '%Y-%m-%d')

        # ---- Handle Logo Upload ----
        logo_file = request.files['logo']
        logo_name = None
        if logo_file and logo_file.filename != '':
            ext = os.path.splitext(logo_file.filename)[1]
            logo_name = f"{uuid.uuid4().hex}{ext}"
            logo_path = os.path.join(app.config['UPLOAD_FOLDER'], logo_name)
            logo_file.save(logo_path)

        # ---- Save Invoice ----
        invoice = Invoice(
            invoice_number=invoice_number,
            sender_name=sender,
            client_name=client,
            invoice_date=date,
            logo=logo_name
        )
        db.session.add(invoice)
        db.session.commit()

        # ---- Save Items ----
        item_names = request.form.getlist('item_name')
        quantities = request.form.getlist('quantity')
        prices = request.form.getlist('price')

        for n,q,p in zip(item_names, quantities, prices):
            item = InvoiceItem(
                invoice_id=invoice.id,
                item_name=n,
                quantity=int(q),
                price=float(p)
            )
            db.session.add(item)

        db.session.commit()

        # ---- Redirect to Invoice Preview ----
        return redirect(url_for('view_invoice', invoice_id=invoice.id))

    return render_template('create_invoice.html')

@app.route('/invoice/<int:invoice_id>')
def view_invoice(invoice_id):
    invoice = Invoice.query.get_or_404(invoice_id)
    total = sum(item.quantity * item.price for item in invoice.items)
    return render_template('view_invoice.html', invoice=invoice, total=total)

# ---------------- Run App ----------------
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
