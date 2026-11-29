import os
from decimal import Decimal, InvalidOperation
from flask import Flask, request, redirect, url_for, flash, render_template
import mysql.connector

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "development-only-change-before-deployment")
DB = dict(
    host="localhost",
    port=3306,
    user="root",
    password="Najiyya16",
    database="internship_business_db",
    charset="utf8mb4"
)

def connect(database=True):
    cfg = DB.copy()
    if not database: cfg.pop("database")
    return mysql.connector.connect(**cfg)

def run(sql, params=(), fetch=False, one=False):
    cn = connect()
    cur = cn.cursor(dictionary=True)
    try:
        cur.execute(sql, params)
        if fetch: return cur.fetchone() if one else cur.fetchall()
        cn.commit()
        return cur.lastrowid
    finally:
        cur.close(); cn.close()

def dec(value, label):
    try:
        n = Decimal(str(value))
        if not n.is_finite(): raise InvalidOperation
        return n
    except Exception:
        raise ValueError(f"{label} must be a valid number.")

def init_database():
    cn = connect(False); cur = cn.cursor()
    cur.execute(f"CREATE DATABASE IF NOT EXISTS `{DB['database']}` CHARACTER SET utf8mb4")
    cur.close(); cn.close()
    cn = connect(); cur = cn.cursor()
    statements = [
    """CREATE TABLE IF NOT EXISTS materials(
      material_id VARCHAR(20) PRIMARY KEY, material_name VARCHAR(120) NOT NULL,
      category VARCHAR(60) NOT NULL, colour_collection VARCHAR(80), unit VARCHAR(20) NOT NULL,
      unit_price DECIMAL(12,2) NOT NULL, current_stock DECIMAL(12,2) NOT NULL,
      reorder_level DECIMAL(12,2) NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""",
    """CREATE TABLE IF NOT EXISTS customers(
      customer_id INT AUTO_INCREMENT PRIMARY KEY, customer_name VARCHAR(120) NOT NULL,
      contact_number VARCHAR(30), email VARCHAR(120), created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""",
    """CREATE TABLE IF NOT EXISTS orders(
      order_id INT AUTO_INCREMENT PRIMARY KEY, customer_id INT NOT NULL,
      order_date DATETIME DEFAULT CURRENT_TIMESTAMP,
      status ENUM('Pending','Confirmed','Delivered','Cancelled') DEFAULT 'Pending',
      total_amount DECIMAL(14,2) DEFAULT 0, notes VARCHAR(500),
      stock_deducted TINYINT(1) DEFAULT 0,
      FOREIGN KEY(customer_id) REFERENCES customers(customer_id))""",
    """CREATE TABLE IF NOT EXISTS order_items(
      order_item_id INT AUTO_INCREMENT PRIMARY KEY, order_id INT NOT NULL,
      material_id VARCHAR(20) NOT NULL, quantity DECIMAL(12,2) NOT NULL,
      unit_price DECIMAL(12,2) NOT NULL, line_total DECIMAL(14,2) NOT NULL,
      FOREIGN KEY(order_id) REFERENCES orders(order_id) ON DELETE CASCADE,
      FOREIGN KEY(material_id) REFERENCES materials(material_id))""",
    """CREATE TABLE IF NOT EXISTS inventory_movements(
      movement_id INT AUTO_INCREMENT PRIMARY KEY, material_id VARCHAR(20) NOT NULL,
      movement_type ENUM('Stock In','Stock Out','Adjustment') NOT NULL,
      quantity DECIMAL(12,2) NOT NULL, movement_date DATETIME DEFAULT CURRENT_TIMESTAMP,
      notes VARCHAR(500), order_id INT NULL,
      FOREIGN KEY(material_id) REFERENCES materials(material_id),
      FOREIGN KEY(order_id) REFERENCES orders(order_id))"""
    ]
    for s in statements: cur.execute(s)
    cn.commit(); cur.close(); cn.close()

def seed():
    mats = [
    ("MAT001","Arctic White","Porcelain","Arctic Collection","boxes",42.5,520,100),
    ("MAT002","Desert Beige","Porcelain","Desert Collection","boxes",39,310,80),
    ("MAT003","Urban Grey","Porcelain","Urban Collection","boxes",45,75,90),
    ("MAT004","Stone Black","Porcelain","Stone Collection","boxes",48,0,60),
    ("MAT005","Pearl Cream","Ceramic","Pearl Collection","boxes",31.5,260,70),
    ("MAT006","Silver Mist","Porcelain","Silver Collection","boxes",44,190,75),
    ("MAT007","Oak Brown","Ceramic","Wood Collection","boxes",36,95,100),
    ("MAT008","Ivory Matt","Porcelain","Ivory Collection","boxes",46,410,100),
    ("MAT009","Graphite","Porcelain","Urban Collection","boxes",49,155,80),
    ("MAT010","Ocean Blue","Ceramic","Colour Collection","boxes",34,220,50),
    ("MAT011","Sandstone","Porcelain","Natural Collection","boxes",41,130,80),
    ("MAT012","Cloud White","Ceramic","Cloud Collection","boxes",29.5,340,90),
    ("MAT013","Marble Gold","Porcelain","Marble Collection","boxes",55,65,75),
    ("MAT014","Concrete Ash","Porcelain","Concrete Collection","boxes",43,280,80),
    ("MAT015","Terracotta","Ceramic","Earth Collection","boxes",33,180,60),
    ("MAT016","Limestone","Porcelain","Natural Collection","boxes",47,90,100),
    ("MAT017","Forest Green","Ceramic","Colour Collection","boxes",35,240,60),
    ("MAT018","Onyx Black","Porcelain","Onyx Collection","boxes",52,115,70),
    ("MAT019","Soft Grey","Ceramic","Soft Collection","boxes",30,390,100),
    ("MAT020","Calacatta","Porcelain","Marble Collection","boxes",58,145,80)]
    customers = [(f"Sample Customer {i:02}",f"+971500000{i:04}",f"customer{i:02}@example.com") for i in range(1,21)]
    cn=connect(); cur=cn.cursor()
    cur.execute("SELECT COUNT(*) FROM materials")
    if cur.fetchone()[0] == 0:
        cur.executemany("""INSERT INTO materials(material_id,material_name,category,colour_collection,unit,unit_price,current_stock,reorder_level)
        VALUES(%s,%s,%s,%s,%s,%s,%s,%s)""",mats)
        cur.executemany("""INSERT INTO inventory_movements(material_id,movement_type,quantity,notes)
        VALUES(%s,'Stock In',%s,'Opening stock')""",[(m[0],m[6]) for m in mats])
    cur.execute("SELECT COUNT(*) FROM customers")
    if cur.fetchone()[0] == 0:
        cur.executemany("INSERT INTO customers(customer_name,contact_number,email) VALUES(%s,%s,%s)",customers)
    cn.commit(); cur.close(); cn.close()

@app.template_filter("money")
def money(v): return f"{Decimal(str(v or 0)):,.2f}"
@app.template_filter("qty")
def qty(v): return f"{Decimal(str(v or 0)):,.2f}".rstrip("0").rstrip(".")

@app.route("/")
def dashboard():
    stats=run("""SELECT (SELECT COUNT(*) FROM materials) materials,
      (SELECT COUNT(*) FROM customers) customers,(SELECT COUNT(*) FROM orders) orders,
      (SELECT COALESCE(SUM(current_stock),0) FROM materials) stock,
      (SELECT COALESCE(SUM(total_amount),0) FROM orders WHERE status IN ('Confirmed','Delivered')) sales,
      (SELECT COUNT(*) FROM materials WHERE current_stock<=reorder_level) low""",fetch=True,one=True)
    low=run("""SELECT *,CASE WHEN current_stock=0 THEN 'Out of Stock' ELSE 'Low Stock' END availability
      FROM materials WHERE current_stock<=reorder_level ORDER BY current_stock LIMIT 8""",fetch=True)
    statuses=run("SELECT status,COUNT(*) total FROM orders GROUP BY status",fetch=True)
    top=run("""SELECT m.material_name,m.material_id,COALESCE(SUM(oi.quantity),0) quantity
      FROM materials m LEFT JOIN order_items oi ON oi.material_id=m.material_id
      LEFT JOIN orders o ON o.order_id=oi.order_id AND o.status IN ('Confirmed','Delivered')
      GROUP BY m.material_id,m.material_name ORDER BY quantity DESC LIMIT 5""",fetch=True)
    return render_template("dashboard.html",stats=stats,low=low,statuses=statuses,top=top)

@app.route("/materials")
def materials():
    q=request.args.get("q","").strip()
    like=f"%{q}%"
    rows=run("""SELECT *,CASE WHEN current_stock=0 THEN 'Out of Stock'
      WHEN current_stock<=reorder_level THEN 'Low Stock' ELSE 'In Stock' END availability
      FROM materials WHERE material_id LIKE %s OR material_name LIKE %s OR category LIKE %s OR colour_collection LIKE %s
      ORDER BY material_name""",(like,like,like,like),True)
    return render_template("materials.html",rows=rows,q=q)

@app.route("/materials/add",methods=["GET","POST"])
def material_add():
    if request.method=="POST":
        try:
            mid=request.form["material_id"].strip().upper(); name=request.form["material_name"].strip()
            cat=request.form["category"].strip(); colour=request.form.get("colour_collection","").strip()
            unit=request.form["unit"]; price=dec(request.form["unit_price"],"Price")
            stock=dec(request.form["current_stock"],"Stock"); reorder=dec(request.form["reorder_level"],"Reorder level")
            if not mid or not name or not cat or min(price,stock,reorder)<0: raise ValueError("Enter valid material details; numeric values cannot be negative.")
            cn=connect(); cur=cn.cursor()
            try:
                cur.execute("""INSERT INTO materials VALUES(%s,%s,%s,%s,%s,%s,%s,%s,CURRENT_TIMESTAMP)""",
                            (mid,name,cat,colour,unit,price,stock,reorder))
                if stock>0: cur.execute("INSERT INTO inventory_movements(material_id,movement_type,quantity,notes) VALUES(%s,'Stock In',%s,'Opening stock')",(mid,stock))
                cn.commit()
            except: cn.rollback(); raise
            finally: cur.close(); cn.close()
            flash("Material added.","success"); return redirect(url_for("materials"))
        except Exception as e: flash(str(e),"error")
    return render_template("material_form.html",m=None)

@app.route("/materials/<mid>/edit",methods=["GET","POST"])
def material_edit(mid):
    m=run("SELECT * FROM materials WHERE material_id=%s",(mid,),True,True)
    if not m: flash("Material not found.","error"); return redirect(url_for("materials"))
    if request.method=="POST":
        try:
            price=dec(request.form["unit_price"],"Price"); reorder=dec(request.form["reorder_level"],"Reorder level")
            if min(price,reorder)<0: raise ValueError("Values cannot be negative.")
            run("""UPDATE materials SET material_name=%s,category=%s,colour_collection=%s,unit=%s,unit_price=%s,reorder_level=%s WHERE material_id=%s""",
                (request.form["material_name"],request.form["category"],request.form.get("colour_collection",""),request.form["unit"],price,reorder,mid))
            flash("Material updated.","success"); return redirect(url_for("materials"))
        except Exception as e: flash(str(e),"error")
    return render_template("material_form.html",m=m)

@app.route("/customers")
def customers():
    q=f"%{request.args.get('q','').strip()}%"
    rows=run("SELECT * FROM customers WHERE customer_name LIKE %s OR contact_number LIKE %s OR email LIKE %s ORDER BY customer_name",(q,q,q),True)
    return render_template("customers.html",rows=rows)

@app.route("/customers/add",methods=["GET","POST"])
def customer_add():
    if request.method=="POST":
        name=request.form["customer_name"].strip()
        if not name: flash("Customer name is required.","error")
        else:
            run("INSERT INTO customers(customer_name,contact_number,email) VALUES(%s,%s,%s)",
                (name,request.form.get("contact_number",""),request.form.get("email","")))
            flash("Customer added.","success"); return redirect(url_for("customers"))
    return render_template("customer_form.html",c=None)

@app.route("/orders")
def orders():
    rows=run("""SELECT o.*,c.customer_name FROM orders o JOIN customers c ON c.customer_id=o.customer_id
      ORDER BY o.order_date DESC,o.order_id DESC""",fetch=True)
    return render_template("orders.html",rows=rows)

@app.route("/orders/new",methods=["GET","POST"])
def order_new():
    cs=run("SELECT * FROM customers ORDER BY customer_name",fetch=True)
    ms=run("SELECT * FROM materials ORDER BY material_name",fetch=True)
    if request.method=="POST":
        try:
            cid=int(request.form["customer_id"]); mids=request.form.getlist("material_id[]"); qs=request.form.getlist("quantity[]")
            items=[]; total=Decimal("0")
            for mid,q in zip(mids,qs):
                if not mid: continue
                n=dec(q,"Quantity")
                if n<=0: raise ValueError("Order quantity must be greater than zero.")
                m=run("SELECT * FROM materials WHERE material_id=%s",(mid,),True,True)
                if not m: raise ValueError("Material not found.")
                price=Decimal(str(m["unit_price"])); line=n*price; total+=line; items.append((mid,n,price,line))
            if not items: raise ValueError("Add at least one item.")
            cn=connect(); cur=cn.cursor()
            try:
                cur.execute("INSERT INTO orders(customer_id,total_amount,notes) VALUES(%s,%s,%s)",(cid,total,request.form.get("notes","")))
                oid=cur.lastrowid
                cur.executemany("INSERT INTO order_items(order_id,material_id,quantity,unit_price,line_total) VALUES(%s,%s,%s,%s,%s)",[(oid,*i) for i in items])
                cn.commit()
            except: cn.rollback(); raise
            finally: cur.close(); cn.close()
            flash(f"Order #{oid} created as Pending.","success"); return redirect(url_for("orders"))
        except Exception as e: flash(str(e),"error")
    return render_template("order_form.html",customers=cs,materials=ms)

@app.route("/orders/<int:oid>")
def order_detail(oid):
    o=run("""SELECT o.*,c.customer_name FROM orders o JOIN customers c ON c.customer_id=o.customer_id WHERE o.order_id=%s""",(oid,),True,True)
    if not o: flash("Order not found.","error"); return redirect(url_for("orders"))
    items=run("""SELECT i.*,m.material_name,m.unit FROM order_items i JOIN materials m ON m.material_id=i.material_id WHERE i.order_id=%s""",(oid,),True)
    return render_template("order_detail.html",o=o,items=items)

@app.route("/orders/<int:oid>/status",methods=["POST"])
def order_status(oid):
    target=request.form.get("status")
    cn=connect(); cur=cn.cursor(dictionary=True)
    try:
        cn.start_transaction()
        cur.execute("SELECT * FROM orders WHERE order_id=%s FOR UPDATE",(oid,)); o=cur.fetchone()
        if not o: raise ValueError("Order not found.")
        old=o["status"]
        if old=="Pending" and target=="Confirmed":
            cur.execute("SELECT material_id,quantity FROM order_items WHERE order_id=%s",(oid,)); items=cur.fetchall()
            for i in items:
                cur.execute("SELECT current_stock FROM materials WHERE material_id=%s FOR UPDATE",(i["material_id"],))
                stock=cur.fetchone()
                if not stock or Decimal(str(stock["current_stock"]))<Decimal(str(i["quantity"])):
                    raise ValueError(f"Insufficient stock for {i['material_id']}; no stock was deducted.")
            for i in items:
                cur.execute("UPDATE materials SET current_stock=current_stock-%s WHERE material_id=%s",(i["quantity"],i["material_id"]))
                cur.execute("INSERT INTO inventory_movements(material_id,movement_type,quantity,notes,order_id) VALUES(%s,'Stock Out',%s,%s,%s)",(i["material_id"],i["quantity"],f"Order #{oid} confirmed",oid))
            cur.execute("UPDATE orders SET status='Confirmed',stock_deducted=1 WHERE order_id=%s",(oid,))
        elif old=="Confirmed" and target=="Delivered":
            cur.execute("UPDATE orders SET status='Delivered' WHERE order_id=%s",(oid,))
        elif old in ("Pending","Confirmed") and target=="Cancelled":
            if old=="Confirmed" and o["stock_deducted"]:
                cur.execute("SELECT material_id,quantity FROM order_items WHERE order_id=%s",(oid,)); items=cur.fetchall()
                for i in items:
                    cur.execute("UPDATE materials SET current_stock=current_stock+%s WHERE material_id=%s",(i["quantity"],i["material_id"]))
                    cur.execute("INSERT INTO inventory_movements(material_id,movement_type,quantity,notes,order_id) VALUES(%s,'Stock In',%s,%s,%s)",(i["material_id"],i["quantity"],f"Restock after order #{oid} cancellation",oid))
            cur.execute("UPDATE orders SET status='Cancelled',stock_deducted=0 WHERE order_id=%s",(oid,))
        else: raise ValueError(f"Transition {old} to {target} is not allowed.")
        cn.commit(); flash("Order status updated.","success")
    except Exception as e: cn.rollback(); flash(str(e),"error")
    finally: cur.close(); cn.close()
    return redirect(url_for("order_detail",oid=oid))

@app.route("/inventory")
def inventory():
    ms=run("""SELECT *,CASE WHEN current_stock=0 THEN 'Out of Stock' WHEN current_stock<=reorder_level THEN 'Low Stock' ELSE 'In Stock' END availability FROM materials ORDER BY material_name""",fetch=True)
    moves=run("""SELECT x.*,m.material_name FROM inventory_movements x JOIN materials m ON m.material_id=x.material_id ORDER BY movement_date DESC,movement_id DESC LIMIT 40""",fetch=True)
    return render_template("inventory.html",materials=ms,moves=moves)

@app.route("/inventory/movement",methods=["POST"])
def movement():
    try:
        mid=request.form["material_id"]; typ=request.form["movement_type"]; n=dec(request.form["quantity"],"Quantity")
        if n<=0 or typ not in ("Stock In","Stock Out","Adjustment"): raise ValueError("Choose a movement type and enter a positive quantity.")
        cn=connect(); cur=cn.cursor()
        try:
            cn.start_transaction()
            cur.execute("SELECT current_stock FROM materials WHERE material_id=%s FOR UPDATE",(mid,)); row=cur.fetchone()
            if not row: raise ValueError("Material not found.")
            current=Decimal(str(row[0]))
            new=current+n if typ=="Stock In" else current-n if typ=="Stock Out" else n
            if new<0: raise ValueError("Insufficient stock. Stock cannot be negative.")
            cur.execute("UPDATE materials SET current_stock=%s WHERE material_id=%s",(new,mid))
            cur.execute("INSERT INTO inventory_movements(material_id,movement_type,quantity,notes) VALUES(%s,%s,%s,%s)",(mid,typ,n,request.form.get("notes","")))
            cn.commit()
        except: cn.rollback(); raise
        finally: cur.close(); cn.close()
        flash("Inventory updated.","success")
    except Exception as e: flash(str(e),"error")
    return redirect(url_for("inventory"))

if __name__=="__main__":
    init_database()
    seed()
    app.run(debug=True)
