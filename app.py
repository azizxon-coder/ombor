from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from models import db, Product, StockEntry, Sale, User
from sqlalchemy import func
import pandas as pd
import os

app = Flask(__name__, template_folder='templates')
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///ombor.db"
app.config["SECRET_KEY"] = "maxfiy-kalit-123"

db.init_app(app)

# Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

with app.app_context():
    db.create_all()
    if not User.query.filter_by(username='admin').first():
        admin = User(username='admin', password='admin123')
        db.session.add(admin)
        db.session.commit()

# ---- LOGIN / LOGOUT ----
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = User.query.filter_by(username=request.form["username"], password=request.form["password"]).first()
        if user:
            login_user(user)
            return redirect(url_for("home"))
        flash("Login yoki parol xato!", "danger")
    return render_template("login.html")

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))

# ---- DASHBOARD ----
@app.route("/")
@login_required
def home():
    total_products = Product.query.filter_by(is_active=True).count()
    total_value = db.session.query(func.sum(Product.stock_qty * Product.price)).filter_by(is_active=True).scalar() or 0
    recent_sales = Sale.query.order_by(Sale.sale_date.desc()).limit(5).all()
    return render_template("home.html", total_products=total_products, total_value=total_value, recent_sales=recent_sales)

# ---- MAHSULOTLAR ----
@app.route("/mahsulotlar")
@login_required
def products_list():
    items = Product.query.filter_by(is_active=True).order_by(Product.name).all()
    return render_template("products.html", items=items)

@app.route("/mahsulot/qoshish", methods=["GET", "POST"])
@login_required
def product_add():
    if request.method == "POST":
        name = request.form["name"].strip()
        brand = request.form.get("brand", "").strip()
        code = request.form.get("code", "").strip()  # ← YANGI
        category = request.form.get("category", "").strip()  # ← YANGI
        unit = request.form.get("unit", "dona")
        price = float(request.form.get("price", 0) or 0)
        stock_qty = float(request.form.get("stock_qty", 0) or 0)

        if Product.query.filter_by(name=name, brand=brand).first():
            flash(f"'{name}' ({brand}) allaqachon bor", "danger")
            return redirect(url_for("product_add"))

        p = Product(name=name, brand=brand, code=code, category=category, unit=unit, price=price, stock_qty=stock_qty)
        db.session.add(p); db.session.commit()
        flash(f"'{name}' qo'shildi ✅", "success")
        return redirect(url_for("products_list"))
    return render_template("product_form.html", product=None)

@app.route("/mahsulot/<int:id>/tahrirlash", methods=["GET", "POST"])
@login_required
def product_edit(id):
    p = Product.query.get_or_404(id)
    if request.method == "POST":
        p.name = request.form["name"].strip()
        p.brand = request.form.get("brand", "").strip()
        p.code = request.form.get("code", "").strip()  # ← YANGI
        p.category = request.form.get("category", "").strip()  # ← YANGI
        p.unit = request.form.get("unit", "dona")
        p.price = float(request.form.get("price", 0) or 0)
        db.session.commit()
        flash("Saqlandi ✅", "success")
        return redirect(url_for("products_list"))
    return render_template("product_form.html", product=p)

@app.route("/mahsulot/<int:id>/arxivlash", methods=["POST"])
@login_required
def product_archive(id):
    p = Product.query.get_or_404(id)
    p.is_active = False
    db.session.commit()
    flash("Arxivlandi", "warning")
    return redirect(url_for("products_list"))

# ---- ARXIV ----
@app.route("/arxiv")
@login_required
def archive_list():
    items = Product.query.filter_by(is_active=False).order_by(Product.name).all()
    return render_template("archive.html", items=items)

@app.route("/mahsulot/<int:id>/tiklash", methods=["POST"])
@login_required
def product_restore(id):
    p = Product.query.get_or_404(id)
    p.is_active = True
    db.session.commit()
    flash("Tiklandi ✅", "success")
    return redirect(url_for("archive_list"))

# ---- KIRIM ----
@app.route("/kirim", methods=["GET", "POST"])
@login_required
def kirim():
    if request.method == "POST":
        product_id = int(request.form["product_id"])
        qty = float(request.form["qty"])
        cost_price = float(request.form.get("cost_price", 0) or 0)
        supplier = request.form.get("supplier", "")
        note = request.form.get("note", "")

        entry = StockEntry(product_id=product_id, qty=qty, cost_price=cost_price, supplier=supplier, note=note)
        db.session.add(entry)
        
        product = Product.query.get(product_id)
        product.stock_qty += qty
        db.session.commit()
        flash(f"{qty} {product.unit} '{product.name}' kiritildi ✅", "success")
        return redirect(url_for("kirim"))

    products = Product.query.filter_by(is_active=True).order_by(Product.name).all()
    recent = StockEntry.query.order_by(StockEntry.entry_date.desc()).limit(10).all()
    return render_template("kirim.html", products=products, recent=recent)

# ---- CHIQIM ----
@app.route("/chiqim", methods=["GET", "POST"])
@login_required
def chiqim():
    if request.method == "POST":
        product_id = int(request.form["product_id"])
        qty = float(request.form["qty"])
        unit_price = float(request.form.get("unit_price", 0) or 0)
        customer = request.form.get("customer", "")
        note = request.form.get("note", "")

        product = Product.query.get(product_id)
        if product.stock_qty < qty:
            flash(f"Xato! Omborda faqat {product.stock_qty} {product.unit} bor.", "danger")
            return redirect(url_for("chiqim"))

        sale = Sale(product_id=product_id, qty=qty, unit_price=unit_price, customer=customer, note=note)
        db.session.add(sale)
        product.stock_qty -= qty
        db.session.commit()
        flash(f"{qty} {product.unit} sotildi ✅", "success")
        return redirect(url_for("chiqim"))

    products = Product.query.filter_by(is_active=True).order_by(Product.name).all()
    recent = Sale.query.order_by(Sale.sale_date.desc()).limit(10).all()
    return render_template("chiqim.html", products=products, recent=recent)

# ---- HISOBOT ----
@app.route("/hisobot")
@login_required
def report():
    monthly_sales = db.session.query(
        func.strftime('%Y-%m', Sale.sale_date).label('month'),
        func.sum(Sale.qty * Sale.unit_price).label('total')
    ).group_by('month').order_by(func.strftime('%Y-%m', Sale.sale_date).desc()).all()

    top_products = db.session.query(
        Product.name, Product.brand,
        func.sum(Sale.qty).label('total_qty'),
        func.sum(Sale.qty * Sale.unit_price).label('total_sum')
    ).join(Sale).group_by(Product.name).order_by(func.sum(Sale.qty).desc()).limit(10).all()

    return render_template("report.html", monthly_sales=monthly_sales, top_products=top_products)

# ---- EXCEL IMPORT ----
@app.route("/import", methods=["GET", "POST"])
@login_required
def import_excel():
    if request.method == "POST":
        file = request.files.get("file")
        if not file or file.filename == "":
            flash("Fayl tanlanmadi", "danger")
            return redirect(url_for("import_excel"))

        if not file.filename.endswith(('.xlsx', '.xls')):
            flash("Faqat .xlsx yoki .xls fayl yuklash mumkin", "danger")
            return redirect(url_for("import_excel"))

        try:
            filepath = os.path.join(app.root_path, "temp_import.xlsx")
            file.save(filepath)
            df = pd.read_excel(filepath)
            os.remove(filepath)

            # Ustun nomlarini tozalash
            df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

            # Kerakli ustunlar (yangilangan)
            required = ["mahsulot_nomi", "brend", "kod", "miqdori", "kategoriya", "birligi"]
            missing = [c for c in required if c not in df.columns]
            if missing:
                flash(f"Excel'da quyidagi ustunlar yo'q: {missing}. Kerak: mahsulot_nomi, brend, kod, miqdori, kategoriya, birligi", "danger")
                return redirect(url_for("import_excel"))

            qoshildi = 0
            for _, row in df.iterrows():
                name = str(row["mahsulot_nomi"]).strip()
                if not name or name == "nan":
                    continue
                
                brand = str(row.get("brend", "")).strip() or ""
                code = str(row.get("kod", "")).strip() or ""
                category = str(row.get("kategoriya", "")).strip() or ""
                unit = str(row.get("birligi", "dona")).strip() or "dona"
                
                try:
                    stock_qty = float(row.get("miqdori", 0) or 0)
                except (ValueError, TypeError):
                    continue

                p = Product.query.filter_by(name=name, brand=brand).first()
                if p:
                    p.code = code
                    p.category = category
                    p.unit = unit
                    p.stock_qty = stock_qty
                else:
                    db.session.add(Product(name=name, brand=brand, code=code, category=category, unit=unit, stock_qty=stock_qty))
                qoshildi += 1

            db.session.commit()
            flash(f"✅ {qoshildi} ta mahsulot import qilindi", "success")
            return redirect(url_for("products_list"))

        except Exception as e:
            flash(f"Xato: {e}", "danger")
            return redirect(url_for("import_excel"))

    return render_template("import.html")

if __name__ == "__main__":
    app.run(debug=True)