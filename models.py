from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)

class Product(db.Model):
    __tablename__ = "products"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False, index=True)
    brand = db.Column(db.String(100), default="", index=True)
    code = db.Column(db.String(50), default="", index=True)  # ← YANGI: Kod
    category = db.Column(db.String(100), default="", index=True)  # ← YANGI: Kategoriya
    unit = db.Column(db.String(20), default="dona")
    price = db.Column(db.Float, default=0)
    stock_qty = db.Column(db.Float, default=0)
    is_active = db.Column(db.Boolean, default=True)

    entries = db.relationship('StockEntry', backref='product', lazy=True)
    sales = db.relationship('Sale', backref='product', lazy=True)

class StockEntry(db.Model):
    __tablename__ = "stock_entries"
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    qty = db.Column(db.Float, nullable=False)
    cost_price = db.Column(db.Float, default=0)
    supplier = db.Column(db.String(100))
    note = db.Column(db.String(200))
    entry_date = db.Column(db.DateTime, default=datetime.utcnow)

class Sale(db.Model):
    __tablename__ = "sales"
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    qty = db.Column(db.Float, nullable=False)
    unit_price = db.Column(db.Float, nullable=False)
    customer = db.Column(db.String(100))
    note = db.Column(db.String(200))
    sale_date = db.Column(db.DateTime, default=datetime.utcnow)