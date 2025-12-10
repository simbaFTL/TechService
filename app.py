from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, make_response
from flask_sqlalchemy import SQLAlchemy
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from io import BytesIO

app = Flask(__name__, static_folder='static')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///mydatabase.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['FLASK_DEBUG'] = True

db = SQLAlchemy(app)

# Models
class Client(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    phone = db.Column(db.String(50))
    email = db.Column(db.String(200))

    objects = db.relationship('Object', backref='client', cascade="all, delete-orphan")
    orders = db.relationship('Order', backref='client', cascade="all, delete-orphan")

class Object(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'), nullable=False)
    address = db.Column(db.String(300), nullable=False)

    orders = db.relationship('Order', backref='object', cascade="all, delete-orphan")

class Service(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    base_cost = db.Column(db.Numeric(10,2), default=0.0)

    orders = db.relationship('Order', backref='service')

class Employee(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(100))

    orders = db.relationship('Order', backref='employee')

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'), nullable=False)
    object_id = db.Column(db.Integer, db.ForeignKey('object.id'), nullable=False)
    service_id = db.Column(db.Integer, db.ForeignKey('service.id'), nullable=False)
    employee_id = db.Column(db.Integer, db.ForeignKey('employee.id'))
    order_date = db.Column(db.Date, default=datetime.utcnow)
    status = db.Column(db.String(50), default='Запланирован')
    cost = db.Column(db.Numeric(10,2), default=0.0)

class Invoice(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    amount = db.Column(db.Numeric(10,2), nullable=False)
    paid = db.Column(db.Boolean, default=False)

    order = db.relationship('Order')

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(300), nullable=False)
    role = db.Column(db.String(50), default='manager')

    def set_password(self, pwd):
        self.password_hash = generate_password_hash(pwd)
    def check_password(self, pwd):
        return check_password_hash(self.password_hash, pwd)

# Simple routes (list and create)
@app.route('/')
def index():
    clients = Client.query.all()
    services = Service.query.all()
    orders = Order.query.order_by(Order.order_date.desc()).all()
    return render_template('index.html', clients=clients, services=services, orders=orders)

@app.route('/clients/new', methods=['GET','POST'])
def new_client():
    if request.method == 'POST':
        name = request.form['name']
        phone = request.form.get('phone')
        email = request.form.get('email')
        c = Client(name=name, phone=phone, email=email)
        db.session.add(c)
        db.session.commit()
        return redirect(url_for('index'))
    return render_template('new_client.html')

@app.route('/orders/new', methods=['GET','POST'])
def new_order():
    clients = Client.query.all()
    services = Service.query.all()
    employees = Employee.query.all()
    objects = Object.query.all()
    if request.method == 'POST':
        client_id = int(request.form['client_id'])
        object_id = int(request.form['object_id'])
        service_id = int(request.form['service_id'])
        employee_id = int(request.form.get('employee_id') or 0) or None
        cost = request.form.get('cost') or 0
        order = Order(client_id=client_id, object_id=object_id, service_id=service_id,
                      employee_id=employee_id, cost=cost, status='В работе')
        db.session.add(order)
        db.session.commit()
        return redirect(url_for('index'))
    return render_template('new_order.html', clients=clients, services=services, employees=employees, objects=objects)

@app.route('/invoice/create/<int:order_id>', methods=['POST'])
def create_invoice(order_id):
    order = Order.query.get_or_404(order_id)
    invoice = Invoice(order_id=order.id, amount=order.cost, paid=False)
    db.session.add(invoice)
    db.session.commit()
    return jsonify({"id": invoice.id})



@app.route('/invoice/<int:invoice_id>/pdf')
def invoice_pdf(invoice_id):
    invoice = Invoice.query.get_or_404(invoice_id)
    order = invoice.order
    client = order.client

    # Регистрируем шрифт для кириллицы
    pdfmetrics.registerFont(TTFont('DejaVu', 'static/fonts/DejaVuSans.ttf'))

    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)

    x = 50
    y = 800

    p.setFont("DejaVu", 16)
    p.drawString(x, y, "Счёт на оплату")
    y -= 40

    p.setFont("DejaVu", 12)
    p.drawString(x, y, f"Номер счёта: {invoice.id}")
    y -= 20
    p.drawString(x, y, f"Дата создания: {invoice.created_at if hasattr(invoice,'created_at') else '—'}")
    y -= 40

    p.drawString(x, y, "Клиент:")
    y -= 20
    p.drawString(x+20, y, f"{client.name}")
    y -= 20
    p.drawString(x+20, y, f"Телефон: {client.phone}")
    y -= 20
    p.drawString(x+20, y, f"Email: {client.email}")
    y -= 40

    p.drawString(x, y, "Информация о заказе:")
    y -= 20
    p.drawString(x+20, y, f"Услуга: {order.service.name}")
    y -= 20
    p.drawString(x+20, y, f"Объект: {order.object.address}")
    y -= 20
    p.drawString(x+20, y, f"Исполнитель: {order.employee.full_name if order.employee else '—'}")
    y -= 40

    p.setFont("DejaVu", 14)
    p.drawString(x, y, f"Сумма к оплате: {invoice.amount} ₽")

    p.showPage()
    p.save()

    pdf = buffer.getvalue()
    buffer.close()

    response = make_response(pdf)
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = f'attachment; filename=invoice_{invoice_id}.pdf'
    return response

@app.route('/api/orders')
def api_orders():
    orders = Order.query.all()
    result = []
    for o in orders:
        result.append({
            'id': o.id,
            'client': o.client.name,
            'address': o.object.address,
            'service': o.service.name,
            'employee': o.employee.full_name if o.employee else None,
            'date': o.order_date.isoformat(),
            'status': o.status,
            'cost': float(o.cost)
        })
    return jsonify(result)

if __name__ == '__main__':
    app.run(debug=True)
