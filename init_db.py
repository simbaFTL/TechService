from app import app, db, Client, Object, Service, Employee, Order, User
from datetime import date

with app.app_context():
    db.create_all()

    # Seed data only if empty
    if not Client.query.first():
        c1 = Client(name="ООО АльфаСтрой", phone="222-33-44", email="alpha@example.com")
        c2 = Client(name="ЧОП Гарант", phone="555-66-77", email="garant@example.com")
        db.session.add_all([c1, c2])
        db.session.commit()

        o1 = Object(client_id=c1.id, address="ул. Ленина, 10")
        o2 = Object(client_id=c2.id, address="ул. Советская, 25")
        s1 = Service(name="Генеральная уборка", base_cost=5000)
        s2 = Service(name="Поставка воды", base_cost=1200)
        s3 = Service(name="Мелкий ремонт", base_cost=3000)
        e1 = Employee(full_name="Иванов И.И.", role="Уборщик")
        e2 = Employee(full_name="Петров П.П.", role="Водитель")

        db.session.add_all([o1, o2, s1, s2, s3, e1, e2])
        db.session.commit()

        ord1 = Order(client_id=c1.id, object_id=o1.id, service_id=s1.id,
                     employee_id=e1.id, order_date=date(2025, 3, 1),
                     status="Выполнен", cost=5000)
        ord2 = Order(client_id=c1.id, object_id=o1.id, service_id=s2.id,
                     employee_id=e2.id, order_date=date(2025, 3, 2),
                     status="Выполнен", cost=1200)

        db.session.add_all([ord1, ord2])
        db.session.commit()

    if not User.query.first():
        u = User(username="admin")
        u.set_password("password")
        db.session.add(u)
        db.session.commit()
        print("Created default user 'admin' with password 'password'")
    else:
        print("Users already exist")