

from flask import Flask, render_template, request, redirect, session, url_for, flash
import sqlite3, os, hashlib, uuid
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY","devkey")
def db():
    con = sqlite3.connect("app.db")
    con.row_factory = sqlite3.Row
    return con
def init():
    con = db()
    con.execute("create table if not exists users(id integer primary key, name text, email text unique, password text, role text default 'user')")
    con.commit()
    return con
def hash_pwd(p):
    salt = "s1"
    return hashlib.sha256((salt+p).encode()).hexdigest()
@app.before_request
def ensure():
    init()
@app.route("/register", methods=["GET","POST"])
def register():
    if request.method=="POST":
        name = request.form.get("name")
        email = request.form.get("email")
        password = hash_pwd(request.form.get("password"))
        try:
            con = db()
            con.execute("insert into users(name,email,password) values(?,?,?)",(name,email,password))
            con.commit()
            flash("Registered")
            return redirect(url_for("login"))
        except:
            flash("Email exists")
    return render_template("register.html", title="Register", brand=BRAND, nav=NAV)
@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        email = request.form.get("email")
        password = hash_pwd(request.form.get("password"))
        con = db()
        cur = con.execute("select id,role from users where email=? and password=?", (email,password))
        row = cur.fetchone()
        if row:
            session["user_id"]=row["id"]
            session["role"]=row["role"]
            flash("Welcome")
            return redirect(url_for("index"))
        flash("Invalid")
    return render_template("login.html", title="Login", brand=BRAND, nav=NAV)
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))
def require_admin():
    return session.get("role")=="admin"

BRAND="E-Store"
NAV=[("Products","index"),("Admin","admin")]
def seed():
    con = db()
    con.execute("create table if not exists products(id integer primary key, name text, price integer)")
    con.execute("create table if not exists carts(user_id integer, product_id integer, qty integer)")
    con.execute("create table if not exists orders(id integer primary key, user_id integer, total integer, created_at text)")
    if con.execute("select count(*) c from products").fetchone()[0]==0:
        con.executemany("insert into products(name,price) values(?,?)",[("Notebook",199),("Backpack",899),("Pen Set",149),("Mouse",499),("Keyboard",1299)])
        con.commit()
@app.route("/")
def index():
    seed()
    con = db()
    products = con.execute("select id,name,price from products").fetchall()
    cart = []
    uid = session.get("user_id")
    if uid:
        cur = con.execute("select p.name,p.price,c.qty from carts c join products p on p.id=c.product_id where c.user_id=?", (uid,))
        cart = cur.fetchall()
    return render_template("index.html", title="Products", products=products, cart=cart, brand=BRAND, nav=NAV)
@app.route("/add/<int:pid>", methods=["POST"])
def add_to_cart(pid):
    if not session.get("user_id"):
        return redirect(url_for("login"))
    con = db()
    cur = con.execute("select qty from carts where user_id=? and product_id=?", (session["user_id"], pid)).fetchone()
    if cur:
        con.execute("update carts set qty=qty+1 where user_id=? and product_id=?", (session["user_id"], pid))
    else:
        con.execute("insert into carts(user_id,product_id,qty) values(?,?,1)", (session["user_id"], pid))
    con.commit()
    return redirect(url_for("index"))
@app.route("/order", methods=["POST"])
def place_order():
    if not session.get("user_id"):
        return redirect(url_for("login"))
    con = db()
    rows = con.execute("select p.price,c.qty from carts c join products p on p.id=c.product_id where c.user_id=?", (session["user_id"],)).fetchall()
    total = sum([r["price"]*r["qty"] for r in rows])
    if total>0:
        con.execute("insert into orders(user_id,total,created_at) values(?,?,datetime('now'))", (session["user_id"], total))
        con.execute("delete from carts where user_id=?", (session["user_id"],))
        con.commit()
    return redirect(url_for("index"))
@app.route("/admin", methods=["GET","POST"])
def admin():
    if not session.get("user_id"):
        return redirect(url_for("login"))
    if request.method=="POST":
        name = request.form.get("name")
        price = int(request.form.get("price") or 0)
        con = db()
        con.execute("insert into products(name,price) values(?,?)", (name,price))
        con.commit()
        return redirect(url_for("admin"))
    con = db()
    products = con.execute("select id,name,price from products order by id desc").fetchall()
    return render_template("admin.html", title="Admin", products=products, brand=BRAND, nav=NAV)
if __name__=="__main__":
    app.run()
