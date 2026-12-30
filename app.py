import os, sqlite3, uuid
from functools import wraps
from pathlib import Path
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, abort
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-before-production")
DB = Path(__file__).with_name("freshcart.db")

def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    return c

def init_db():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS Categories(Id TEXT PRIMARY KEY, Name TEXT UNIQUE NOT NULL);
        CREATE TABLE IF NOT EXISTS Products(
          Id TEXT PRIMARY KEY, Name TEXT NOT NULL, CategoryId TEXT NOT NULL,
          Price REAL NOT NULL CHECK(Price>=0), UnitOfMeasure TEXT NOT NULL DEFAULT 'Piece',
          Description TEXT NOT NULL DEFAULT '', Stock INTEGER NOT NULL DEFAULT 0 CHECK(Stock>=0),
          IsActive INTEGER NOT NULL DEFAULT 1, LowStockThreshold INTEGER NOT NULL DEFAULT 5,
          FOREIGN KEY(CategoryId) REFERENCES Categories(Id));
        CREATE TABLE IF NOT EXISTS Customers(
          Id INTEGER PRIMARY KEY AUTOINCREMENT, Name TEXT NOT NULL, PhoneNumber TEXT DEFAULT '',
          Address TEXT DEFAULT '', Email TEXT UNIQUE NOT NULL, PasswordHash TEXT NOT NULL,
          Role TEXT NOT NULL DEFAULT 'Customer', IsActive INTEGER NOT NULL DEFAULT 1);
        CREATE TABLE IF NOT EXISTS CustomerCarts(
          Id INTEGER PRIMARY KEY AUTOINCREMENT, CustomerId INTEGER UNIQUE NOT NULL,
          FOREIGN KEY(CustomerId) REFERENCES Customers(Id) ON DELETE CASCADE);
        CREATE TABLE IF NOT EXISTS CustomerCartItems(
          Id INTEGER PRIMARY KEY AUTOINCREMENT, CartId INTEGER NOT NULL, ProductId TEXT NOT NULL,
          Quantity INTEGER NOT NULL CHECK(Quantity>0), UNIQUE(CartId,ProductId),
          FOREIGN KEY(CartId) REFERENCES CustomerCarts(Id) ON DELETE CASCADE,
          FOREIGN KEY(ProductId) REFERENCES Products(Id));
        CREATE TABLE IF NOT EXISTS Orders(
          Id TEXT PRIMARY KEY, CustomerId INTEGER NOT NULL, DeliveryAddress TEXT NOT NULL,
          PaymentMethod TEXT NOT NULL, Status TEXT NOT NULL DEFAULT 'Pending',
          CreatedAt TEXT NOT NULL, Total REAL NOT NULL,
          FOREIGN KEY(CustomerId) REFERENCES Customers(Id));
        CREATE TABLE IF NOT EXISTS OrderItems(
          Id INTEGER PRIMARY KEY AUTOINCREMENT, OrderId TEXT NOT NULL, ProductId TEXT NOT NULL,
          ProductName TEXT NOT NULL, UnitPrice REAL NOT NULL, Quantity INTEGER NOT NULL,
          LineTotal REAL NOT NULL,
          FOREIGN KEY(OrderId) REFERENCES Orders(Id) ON DELETE CASCADE);
        CREATE TABLE IF NOT EXISTS Payments(
          Id INTEGER PRIMARY KEY AUTOINCREMENT, OrderId TEXT NOT NULL, PaymentMethod TEXT NOT NULL,
          Amount REAL NOT NULL, Status TEXT NOT NULL DEFAULT 'Pending',
          TransactionReference TEXT, PaidAt TEXT,
          FOREIGN KEY(OrderId) REFERENCES Orders(Id) ON DELETE CASCADE);
        """)
        if c.execute("SELECT COUNT(*) FROM Categories").fetchone()[0] == 0:
            cats = [("produce","Fruits & Vegetables"),("dairy","Dairy & Eggs"),("dry","Rice & Grocery"),
                    ("meat","Meat & Fish"),("bakery","Bakery"),("beverages","Beverages"),("home","Household")]
            c.executemany("INSERT INTO Categories VALUES(?,?)", cats)
        if c.execute("SELECT COUNT(*) FROM Products").fetchone()[0] == 0:
            seed = [
            ("P001","Rice","dry",75,"Kg","Premium quality rice",60),("P002","Lentils (Masoor)","dry",140,"Kg","Red lentils",35),
            ("P003","Beef","meat",780,"Kg","Fresh beef",25),("P004","Milk","dairy",90,"Litre","Pasteurized milk",40),
            ("P005","Sugar","dry",130,"Kg","Refined sugar",50),("P006","Chicken","meat",260,"Kg","Fresh chicken",30),
            ("P007","Chinigura Rice","dry",95,"Kg","Aromatic short-grain rice",45),("P008","Wheat Flour (Atta)","dry",55,"Kg","Whole wheat flour",70),
            ("P009","Soybean Oil","dry",175,"Litre","Refined cooking oil",80),("P010","Chickpeas","dry",115,"Kg","Dried chickpeas",35),
            ("P011","Iodized Salt","dry",38,"Kg","Iodized table salt",90),("P012","Semolina (Suji)","dry",75,"Kg","Fine semolina",40),
            ("P013","Broiler Chicken","meat",220,"Kg","Fresh broiler chicken",28),("P014","Rui Fish","meat",350,"Kg","Freshwater rohu fish",18),
            ("P015","Prawns","meat",650,"Kg","Fresh river prawns",12),("P016","Eggs","dairy",150,"Dozen","Farm fresh eggs",55),
            ("P017","Butter","dairy",220,"Pack","Salted dairy butter",20),("P018","Yogurt","dairy",100,"Kg","Plain sweet yogurt",24),
            ("P019","Cheese","dairy",280,"Pack","Processed cheese slices",16),("P020","Potato","produce",35,"Kg","Fresh local potatoes",100),
            ("P021","Onion","produce",60,"Kg","Local red onion",85),("P022","Tomato","produce",45,"Kg","Fresh ripe tomatoes",45),
            ("P023","Banana","produce",80,"Dozen","Ripe bananas",30),("P024","Apple","produce",280,"Kg","Fresh red apples",22),
            ("P025","Green Chili","produce",90,"Kg","Fresh green chilies",25),("P026","White Bread","bakery",55,"Loaf","Fresh sandwich bread",30),
            ("P027","Biscuits","bakery",50,"Pack","Tea-time biscuits",40),("P028","Orange Juice","beverages",120,"Litre","Orange juice",20),
            ("P029","Tea Leaves","beverages",220,"Pack","Black tea leaves",32),("P030","Dishwashing Liquid","home",95,"Bottle","Liquid dish cleaner",26),
            ("P031","Laundry Detergent","home",160,"Pack","Laundry detergent",34)]
            c.executemany("INSERT INTO Products(Id,Name,CategoryId,Price,UnitOfMeasure,Description,Stock) VALUES(?,?,?,?,?,?,?)", seed)
        if not c.execute("SELECT 1 FROM Customers WHERE Role='Admin'").fetchone():
            c.execute("INSERT INTO Customers(Name,Email,PasswordHash,Role) VALUES(?,?,?,?)",
                      ("FreshCart Administrator","admin@freshcart.local",generate_password_hash("Admin@123"),"Admin"))

def user():
    if "uid" not in session: return None
    with db() as c: return c.execute("SELECT * FROM Customers WHERE Id=? AND IsActive=1",(session["uid"],)).fetchone()

def login_required(fn):
    @wraps(fn)
    def wrapped(*a,**kw):
        if not user(): flash("Please sign in first.","warning"); return redirect(url_for("login"))
        return fn(*a,**kw)
    return wrapped

def admin_required(fn):
    @wraps(fn)
    def wrapped(*a,**kw):
        u=user()
        if not u or u["Role"]!="Admin": abort(403)
        return fn(*a,**kw)
    return wrapped

def cart_rows(uid):
    with db() as c:
        return c.execute("""SELECT p.*, ci.Quantity, p.Price*ci.Quantity AS LineTotal
        FROM CustomerCartItems ci JOIN CustomerCarts cc ON cc.Id=ci.CartId
        JOIN Products p ON p.Id=ci.ProductId WHERE cc.CustomerId=? AND p.IsActive=1""",(uid,)).fetchall()

@app.context_processor
def common():
    u=user()
    count=sum(x["Quantity"] for x in cart_rows(u["Id"])) if u else 0
    return {"current_user":u,"cart_count":count}

@app.get("/")
def index():
    q=request.args.get("q","").strip()
    cat=request.args.get("category","")
    with db() as c:
        cats=c.execute("SELECT * FROM Categories ORDER BY Name").fetchall()
        sql="SELECT p.*,c.Name AS CategoryName FROM Products p JOIN Categories c ON c.Id=p.CategoryId WHERE p.IsActive=1"
        args=[]
        if q: sql+=" AND (p.Name LIKE ? OR p.Description LIKE ?)"; args += [f"%{q}%",f"%{q}%"]
        if cat: sql+=" AND p.CategoryId=?"; args.append(cat)
        products=c.execute(sql+" ORDER BY p.Name",args).fetchall()
    return render_template("index.html",products=products,categories=cats,q=q,category=cat)

@app.route("/register",methods=["GET","POST"])
def register():
    if request.method=="POST":
        name=request.form["name"].strip(); email=request.form["email"].strip().lower()
        password=request.form["password"]
        if len(password)<8: flash("Password must be at least 8 characters.","danger")
        else:
            try:
                with db() as c:
                    cur=c.execute("INSERT INTO Customers(Name,Email,PhoneNumber,Address,PasswordHash) VALUES(?,?,?,?,?)",
                                  (name,email,request.form.get("phone",""),request.form.get("address",""),generate_password_hash(password)))
                    uid=cur.lastrowid
                    c.execute("INSERT INTO CustomerCarts(CustomerId) VALUES(?)",(uid,))
                session["uid"]=uid; return redirect(url_for("index"))
            except sqlite3.IntegrityError: flash("An account with this email already exists.","danger")
    return render_template("auth.html",mode="register")

@app.route("/login",methods=["GET","POST"])
def login():
    if request.method=="POST":
        with db() as c: u=c.execute("SELECT * FROM Customers WHERE Email=? AND IsActive=1",(request.form["email"].strip().lower(),)).fetchone()
        if u and check_password_hash(u["PasswordHash"],request.form["password"]):
            session["uid"]=u["Id"]; return redirect(url_for("admin_dashboard" if u["Role"]=="Admin" else "index"))
        flash("Invalid email or password.","danger")
    return render_template("auth.html",mode="login")

@app.get("/logout")
def logout(): session.clear(); return redirect(url_for("index"))

@app.post("/cart/add/<product_id>")
@login_required
def add_cart(product_id):
    qty=max(1,int(request.form.get("quantity",1)))
    with db() as c:
        p=c.execute("SELECT * FROM Products WHERE Id=? AND IsActive=1",(product_id,)).fetchone()
        if not p: abort(404)
        cart=c.execute("SELECT Id FROM CustomerCarts WHERE CustomerId=?",(session["uid"],)).fetchone()
        if not cart:
            cur=c.execute("INSERT INTO CustomerCarts(CustomerId) VALUES(?)",(session["uid"],)); cart={"Id":cur.lastrowid}
        existing=c.execute("SELECT Quantity FROM CustomerCartItems WHERE CartId=? AND ProductId=?",(cart["Id"],product_id)).fetchone()
        total=qty+(existing["Quantity"] if existing else 0)
        if total>p["Stock"]: flash("Requested quantity exceeds available stock.","danger")
        elif existing: c.execute("UPDATE CustomerCartItems SET Quantity=? WHERE CartId=? AND ProductId=?",(total,cart["Id"],product_id))
        else: c.execute("INSERT INTO CustomerCartItems(CartId,ProductId,Quantity) VALUES(?,?,?)",(cart["Id"],product_id,qty))
    return redirect(request.referrer or url_for("index"))

@app.get("/cart")
@login_required
def cart():
    items=cart_rows(session["uid"]); total=sum(x["LineTotal"] for x in items)
    return render_template("cart.html",items=items,total=total)

@app.post("/cart/update/<product_id>")
@login_required
def update_cart(product_id):
    qty=int(request.form.get("quantity",0))
    with db() as c:
        cart=c.execute("SELECT Id FROM CustomerCarts WHERE CustomerId=?",(session["uid"],)).fetchone()
        if cart:
            if qty<=0: c.execute("DELETE FROM CustomerCartItems WHERE CartId=? AND ProductId=?",(cart["Id"],product_id))
            else:
                p=c.execute("SELECT Stock FROM Products WHERE Id=?",(product_id,)).fetchone()
                if p and qty<=p["Stock"]: c.execute("UPDATE CustomerCartItems SET Quantity=? WHERE CartId=? AND ProductId=?",(qty,cart["Id"],product_id))
                else: flash("Quantity exceeds available stock.","danger")
    return redirect(url_for("cart"))

@app.route("/checkout",methods=["GET","POST"])
@login_required
def checkout():
    items=cart_rows(session["uid"]); total=sum(x["LineTotal"] for x in items)
    if not items: return redirect(url_for("cart"))
    if request.method=="POST":
        address=request.form["address"].strip(); payment=request.form["payment"]
        if not address: flash("Delivery address is required.","danger")
        else:
            oid="FC-"+uuid.uuid4().hex[:10].upper()
            try:
                with db() as c:
                    for item in items:
                        stock=c.execute("SELECT Stock FROM Products WHERE Id=?",(item["Id"],)).fetchone()["Stock"]
                        if item["Quantity"]>stock: raise ValueError(f"Insufficient stock for {item['Name']}")
                    c.execute("INSERT INTO Orders VALUES(?,?,?,?,?,?,?)",(oid,session["uid"],address,payment,"Pending",datetime.now().isoformat(timespec="seconds"),total))
                    for item in items:
                        c.execute("INSERT INTO OrderItems(OrderId,ProductId,ProductName,UnitPrice,Quantity,LineTotal) VALUES(?,?,?,?,?,?)",
                                  (oid,item["Id"],item["Name"],item["Price"],item["Quantity"],item["LineTotal"]))
                        c.execute("UPDATE Products SET Stock=Stock-? WHERE Id=?",(item["Quantity"],item["Id"]))
                    c.execute("INSERT INTO Payments(OrderId,PaymentMethod,Amount,Status) VALUES(?,?,?,'Pending')",(oid,payment,total))
                    c.execute("DELETE FROM CustomerCartItems WHERE CartId=(SELECT Id FROM CustomerCarts WHERE CustomerId=?)",(session["uid"],))
                flash(f"Order {oid} placed successfully.","success"); return redirect(url_for("orders"))
            except ValueError as e: flash(str(e),"danger")
    return render_template("checkout.html",items=items,total=total)

@app.get("/orders")
@login_required
def orders():
    with db() as c:
        rows=c.execute("SELECT * FROM Orders WHERE CustomerId=? ORDER BY CreatedAt DESC",(session["uid"],)).fetchall()
        details={r["Id"]:c.execute("SELECT * FROM OrderItems WHERE OrderId=?",(r["Id"],)).fetchall() for r in rows}
    return render_template("orders.html",orders=rows,details=details)

@app.get("/profile")
@login_required
def profile():
    u=user()
    if request.method=="POST": pass
    return render_template("profile.html",u=u)

@app.route("/profile/update",methods=["POST"])
@login_required
def profile_update():
    with db() as c:
        c.execute("UPDATE Customers SET Name=?,PhoneNumber=?,Address=? WHERE Id=?",
                  (request.form["name"],request.form.get("phone",""),request.form.get("address",""),session["uid"]))
    flash("Profile updated.","success"); return redirect(url_for("profile"))

@app.get("/admin")
@admin_required
def admin_dashboard():
    with db() as c:
        stats={
          "products":c.execute("SELECT COUNT(*) FROM Products WHERE IsActive=1").fetchone()[0],
          "customers":c.execute("SELECT COUNT(*) FROM Customers WHERE Role='Customer'").fetchone()[0],
          "orders":c.execute("SELECT COUNT(*) FROM Orders").fetchone()[0],
          "revenue":c.execute("SELECT COALESCE(SUM(Total),0) FROM Orders WHERE Status!='Cancelled'").fetchone()[0],
          "lowstock":c.execute("SELECT COUNT(*) FROM Products WHERE IsActive=1 AND Stock<=LowStockThreshold").fetchone()[0]}
        recent=c.execute("SELECT o.*,cu.Name AS CustomerName FROM Orders o JOIN Customers cu ON cu.Id=o.CustomerId ORDER BY CreatedAt DESC LIMIT 8").fetchall()
    return render_template("admin.html",stats=stats,recent=recent)

@app.route("/admin/products",methods=["GET","POST"])
@admin_required
def admin_products():
    if request.method=="POST":
        pid=request.form.get("id") or "P"+uuid.uuid4().hex[:8].upper()
        name=request.form["name"].strip(); cat=request.form["category"]
        price=float(request.form["price"]); stock=int(request.form["stock"]); unit=request.form.get("unit","Piece")
        threshold=int(request.form.get("threshold",5)); desc=request.form.get("description","")
        with db() as c:
            c.execute("INSERT INTO Products(Id,Name,CategoryId,Price,UnitOfMeasure,Description,Stock,LowStockThreshold,IsActive) VALUES(?,?,?,?,?,?,?,?,1) ON CONFLICT(Id) DO UPDATE SET Name=excluded.Name,CategoryId=excluded.CategoryId,Price=excluded.Price,UnitOfMeasure=excluded.UnitOfMeasure,Description=excluded.Description,Stock=excluded.Stock,LowStockThreshold=excluded.LowStockThreshold,IsActive=1",
                      (pid,name,cat,price,unit,desc,stock,threshold))
        flash("Product saved.","success"); return redirect(url_for("admin_products"))
    with db() as c:
        products=c.execute("SELECT p.*,ca.Name AS CategoryName FROM Products p JOIN Categories ca ON ca.Id=p.CategoryId ORDER BY p.Name").fetchall()
        cats=c.execute("SELECT * FROM Categories ORDER BY Name").fetchall()
    return render_template("admin_products.html",products=products,categories=cats)

@app.post("/admin/products/delete/<pid>")
@admin_required
def admin_delete_product(pid):
    with db() as c: c.execute("UPDATE Products SET IsActive=0 WHERE Id=?",(pid,))
    flash("Product deactivated.","success"); return redirect(url_for("admin_products"))

@app.get("/admin/customers")
@admin_required
def admin_customers():
    with db() as c: customers=c.execute("SELECT Id,Name,Email,PhoneNumber,Address,IsActive FROM Customers WHERE Role='Customer' ORDER BY Name").fetchall()
    return render_template("admin_customers.html",customers=customers)

@app.post("/admin/customers/toggle/<int:cid>")
@admin_required
def admin_customer_toggle(cid):
    with db() as c: c.execute("UPDATE Customers SET IsActive=1-IsActive WHERE Id=? AND Role='Customer'",(cid,))
    return redirect(url_for("admin_customers"))

@app.get("/admin/orders")
@admin_required
def admin_orders():
    with db() as c: rows=c.execute("SELECT o.*,cu.Name AS CustomerName FROM Orders o JOIN Customers cu ON cu.Id=o.CustomerId ORDER BY CreatedAt DESC").fetchall()
    return render_template("admin_orders.html",orders=rows)

@app.post("/admin/orders/status/<oid>")
@admin_required
def admin_order_status(oid):
    status=request.form["status"]
    allowed={"Pending","Processing","Shipped","Delivered","Cancelled"}
    if status not in allowed: abort(400)
    with db() as c:
        old=c.execute("SELECT Status FROM Orders WHERE Id=?",(oid,)).fetchone()
        if old and old["Status"]!="Cancelled" and status=="Cancelled":
            for item in c.execute("SELECT ProductId,Quantity FROM OrderItems WHERE OrderId=?",(oid,)).fetchall():
                c.execute("UPDATE Products SET Stock=Stock+? WHERE Id=?",(item["Quantity"],item["ProductId"]))
        c.execute("UPDATE Orders SET Status=? WHERE Id=?",(status,oid))
    return redirect(url_for("admin_orders"))

@app.errorhandler(403)
def forbidden(e): return render_template("message.html",title="Access denied",message="Administrator access is required."),403

init_db()
if __name__=="__main__":
    app.run(host="0.0.0.0",port=int(os.environ.get("PORT",5000)),debug=True)
