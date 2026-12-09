from flask import Flask,render_template,request,redirect,session,flash
import sqlite3,os,hashlib
from datetime import date,datetime,timedelta
app=Flask(__name__);app.secret_key="replace-this-secret"
DB=os.path.join(os.path.dirname(__file__),"beauty.db")
SERVICES=[("Haircut",30,350),("Facial",60,900),("Hair Spa",60,1200),("Manicure",45,550),("Pedicure",45,650),("Bridal Makeup",120,6500),("Waxing",30,500),("Threading",15,100),("Skin Consultation",30,700)]
PRODUCTS=[("Skin Care","Cetaphil Gentle Skin Cleanser","Nykaa/Amazon",599,"https://www.nykaa.com/search/result/?q=Cetaphil+Cleanser"),("Skin Care","Minimalist Vitamin C Serum","Nykaa/Amazon",699,"https://www.nykaa.com/search/result/?q=Minimalist+Vitamin+C"),("Skin Care","Dot & Key Sunscreen SPF 50","Nykaa/Amazon",499,"https://www.nykaa.com/search/result/?q=Dot+Key+Sunscreen"),("Hair Care","L'Oreal Shampoo","Nykaa/Amazon",499,"https://www.amazon.in/s?k=loreal+shampoo"),("Hair Care","TRESemmé Conditioner","Nykaa/Amazon",399,"https://www.nykaa.com/search/result/?q=Tresemme+conditioner"),("Makeup","Lakme Foundation","Nykaa/Amazon",550,"https://www.nykaa.com/search/result/?q=Lakme+foundation"),("Salon Professional","O3+ Facial Kit","Online stores",899,"https://www.amazon.in/s?k=O3%2B+facial+kit"),("Salon Professional","Raaga Manicure Pedicure Kit","Online stores",299,"https://www.amazon.in/s?k=Raaga+manicure+pedicure+kit"),("Tools & Equipment","Professional Facial Steamer","Online stores",1999,"https://www.amazon.in/s?k=facial+steamer"),("Tools & Equipment","Salon Beauty Trolley","Online stores",2499,"https://www.amazon.in/s?k=beauty+salon+trolley")]
def db():
 c=sqlite3.connect(DB);c.row_factory=sqlite3.Row;return c
def init():
 c=db()
 c.execute("CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT,email TEXT UNIQUE,password TEXT,role TEXT,phone TEXT)")
 c.execute("CREATE TABLE IF NOT EXISTS bookings(id INTEGER PRIMARY KEY,customer_id INTEGER,customer TEXT,phone TEXT,service TEXT,price INTEGER,day TEXT,slot TEXT,staff TEXT,status TEXT DEFAULT 'Booked')")
 c.execute("CREATE TABLE IF NOT EXISTS purchases(id INTEGER PRIMARY KEY,user_id INTEGER,product TEXT,store TEXT,price REAL,day TEXT DEFAULT CURRENT_DATE,link TEXT)")
 c.execute("CREATE TABLE IF NOT EXISTS chats(id INTEGER PRIMARY KEY,user_id INTEGER,specialist TEXT,message TEXT,reply TEXT,created TEXT DEFAULT CURRENT_TIMESTAMP)")
 c.execute("CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY,user_id INTEGER,skin_type TEXT,concerns TEXT,routine TEXT)")
 c.commit();c.close()
@app.route("/")
def home():
 c=db();rows=c.execute("SELECT * FROM bookings ORDER BY day,slot LIMIT 15").fetchall();c.close()
 slots=[(datetime.strptime("10:00","%H:%M")+timedelta(minutes=30*i)).strftime("%I:%M %p") for i in range(20)]
 return render_template("home.html",services=SERVICES,bookings=rows,slots=slots,today=date.today().isoformat(),user=session.get("user"))
@app.route("/register",methods=["GET","POST"])
def register():
 if request.method=="POST":
  c=db()
  try:
   c.execute("INSERT INTO users(name,email,password,role,phone) VALUES(?,?,?,?,?)",(request.form["name"],request.form["email"].lower(),hashlib.sha256(request.form["password"].encode()).hexdigest(),request.form.get("role","customer"),request.form.get("phone","")));c.commit();flash("Account created! Log in.")
  except:flash("Email already exists.")
  c.close();return redirect("/login")
 return render_template("auth.html",mode="register",user=session.get("user"))
@app.route("/login",methods=["GET","POST"])
def login():
 if request.method=="POST":
  c=db();u=c.execute("SELECT * FROM users WHERE email=? AND password=?",(request.form["email"].lower(),hashlib.sha256(request.form["password"].encode()).hexdigest())).fetchone();c.close()
  if u:session["user"]={"id":u["id"],"name":u["name"],"role":u["role"]};return redirect("/")
  flash("Login details incorrect.")
 return render_template("auth.html",mode="login",user=session.get("user"))
@app.route("/logout")
def logout():session.clear();return redirect("/")
@app.route("/book",methods=["POST"])
def book():
 service=request.form["service"];day=request.form["day"];slot=request.form["slot"];staff=request.form["staff"];price={x[0]:x[2] for x in SERVICES}.get(service,0);u=session.get("user")
 c=db();busy=c.execute("SELECT id FROM bookings WHERE day=? AND slot=? AND staff=? AND status='Booked'",(day,slot,staff)).fetchone()
 if busy:flash("This specialist/time slot is already booked.")
 else:
  c.execute("INSERT INTO bookings(customer_id,customer,phone,service,price,day,slot,staff) VALUES(?,?,?,?,?,?,?,?)",(u["id"] if u else None,request.form["customer"] if not u else u["name"],request.form.get("phone",""),service,price,day,slot,staff));c.commit();flash("Appointment booked successfully!")
 c.close();return redirect("/")
@app.route("/products")
def products():
 q=request.args.get("q","").lower();cat=request.args.get("cat","All");sort=request.args.get("sort","low")
 items=[p for p in PRODUCTS if (cat=="All" or p[0]==cat) and (q in p[1].lower() or q in p[0].lower())];items.sort(key=lambda p:p[3],reverse=sort=="high")
 return render_template("products.html",products=items,cats=sorted(set(p[0] for p in PRODUCTS)),cat=cat,q=q,sort=sort,user=session.get("user"))
@app.route("/savebuy/<int:i>",methods=["POST"])
def savebuy(i):
 if not session.get("user"):return redirect("/login")
 p=PRODUCTS[i];c=db();c.execute("INSERT INTO purchases(user_id,product,store,price,link) VALUES(?,?,?,?,?)",(session["user"]["id"],p[1],p[2],p[3],p[4]));c.commit();c.close();flash("Saved in your purchase history.");return redirect("/products")
@app.route("/profile",methods=["GET","POST"])
def profile():
 if not session.get("user"):return redirect("/login")
 c=db()
 if request.method=="POST":c.execute("INSERT INTO notes(user_id,skin_type,concerns,routine) VALUES(?,?,?,?)",(session["user"]["id"],request.form["skin"],request.form["concerns"],request.form["routine"]));c.commit();flash("Skin profile saved.")
 notes=c.execute("SELECT * FROM notes WHERE user_id=? ORDER BY id DESC",(session["user"]["id"],)).fetchall();buys=c.execute("SELECT * FROM purchases WHERE user_id=? ORDER BY day DESC",(session["user"]["id"],)).fetchall();books=c.execute("SELECT * FROM bookings WHERE customer_id=? ORDER BY day DESC",(session["user"]["id"],)).fetchall();c.close()
 return render_template("profile.html",notes=notes,buys=buys,bookings=books,user=session.get("user"))
@app.route("/consult",methods=["GET","POST"])
def consult():
 if not session.get("user"):return redirect("/login")
 c=db()
 if request.method=="POST":c.execute("INSERT INTO chats(user_id,specialist,message) VALUES(?,?,?)",(session["user"]["id"],request.form["specialist"],request.form["message"]));c.commit();flash("Consultation sent.")
 rows=c.execute("SELECT * FROM chats WHERE user_id=? ORDER BY created DESC",(session["user"]["id"],)).fetchall();c.close()
 return render_template("consult.html",rows=rows,user=session.get("user"))
@app.route("/specialist")
def specialist():
 if not session.get("user") or session["user"]["role"]!="specialist":return redirect("/login")
 c=db();rows=c.execute("SELECT chats.*,users.name,users.email FROM chats JOIN users ON users.id=chats.user_id ORDER BY created DESC").fetchall();c.close()
 return render_template("specialist.html",rows=rows,user=session.get("user"))
@app.route("/reply/<int:i>",methods=["POST"])
def reply(i):
 if not session.get("user") or session["user"]["role"]!="specialist":return redirect("/login")
 c=db();c.execute("UPDATE chats SET reply=? WHERE id=?",(request.form["reply"],i));c.commit();c.close();return redirect("/specialist")
if __name__=="__main__":init();app.run(host="0.0.0.0",port=5000,debug=True)
