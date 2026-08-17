import os
from werkzeug.utils import secure_filename
from flask import Flask, render_template, request, redirect, url_for, session, flash
from config import Config
from models import db, Producto, ProductoFisico, ProductoDigital, ProductoPerecible, Usuario
from auth import login_requerido, rol_requerido

app = Flask(__name__)
app.config.from_object(Config)

# Configuración para subida de imágenes
UPLOAD_FOLDER = os.path.join(app.root_path, 'static', 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

db.init_app(app)

def archivo_permitido(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def guardar_imagen(request_file):
    if request_file and archivo_permitido(request_file.filename):
        filename = secure_filename(request_file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        request_file.save(filepath)
        return filename
    return 'default.png'

@app.route("/")
def inicio():
    productos = Producto.query.filter_by(activo=True).all()
    return render_template("index.html", productos=productos)

@app.route("/producto/<int:producto_id>")
def detalle_producto(producto_id):
    producto = Producto.query.get_or_404(producto_id)
    return render_template("detalle.html", producto=producto)

# ── CRUD PRODUCTOS (CON SUBIDA DE IMAGEN) ────────────────────

@app.route("/productos/nuevo/fisico", methods=["GET", "POST"])
@rol_requerido("admin")
def nuevo_producto_fisico():
    if request.method == "POST":
        try:
            imagen = guardar_imagen(request.files.get("imagen"))
            producto = ProductoFisico(
                codigo=request.form["codigo"],
                nombre=request.form["nombre"],
                precio_base=float(request.form["precio_base"]),
                stock=int(request.form["stock"]),
                peso_kg=float(request.form["peso_kg"]),
                costo_envio_por_kg=float(request.form["costo_envio_por_kg"]),
                imagen_url=imagen,
            )
            db.session.add(producto)
            db.session.commit()
            flash(f"Producto '{producto.nombre}' creado con éxito.", "success")
            return redirect(url_for("inicio"))
        except Exception:
            db.session.rollback()
            flash("Error al crear el producto. Revisa los datos ingresados.", "danger")
    return render_template("nuevo_fisico.html")

@app.route("/productos/nuevo/digital", methods=["GET", "POST"])
@rol_requerido("admin")
def nuevo_producto_digital():
    if request.method == "POST":
        try:
            imagen = guardar_imagen(request.files.get("imagen"))
            producto = ProductoDigital(
                codigo=request.form["codigo"],
                nombre=request.form["nombre"],
                precio_base=float(request.form["precio_base"]),
                stock=int(request.form["stock"]),
                licencia=request.form["licencia"],
                imagen_url=imagen,
            )
            db.session.add(producto)
            db.session.commit()
            flash(f"Producto '{producto.nombre}' creado con éxito.", "success")
            return redirect(url_for("inicio"))
        except Exception:
            db.session.rollback()
            flash("Error al crear el producto digital.", "danger")
    return render_template("nuevo_digital.html")

@app.route("/productos/nuevo/perecible", methods=["GET", "POST"])
@rol_requerido("admin")
def nuevo_producto_perecible():
    if request.method == "POST":
        try:
            imagen = guardar_imagen(request.files.get("imagen"))
            producto = ProductoPerecible(
                codigo=request.form["codigo"],
                nombre=request.form["nombre"],
                precio_base=float(request.form["precio_base"]),
                stock=int(request.form["stock"]),
                dias_para_vencer=int(request.form["dias_para_vencer"]),
                imagen_url=imagen,
            )
            db.session.add(producto)
            db.session.commit()
            flash(f"Producto '{producto.nombre}' creado con éxito.", "success")
            return redirect(url_for("inicio"))
        except Exception:
            db.session.rollback()
            flash("Error al crear el producto perecible.", "danger")
    return render_template("nuevo_perecible.html")

@app.route("/productos/<int:producto_id>/editar", methods=["GET", "POST"])
@rol_requerido("admin")
def editar_producto(producto_id):
    producto = Producto.query.get_or_404(producto_id)
    if request.method == "POST":
        producto.nombre = request.form["nombre"]
        producto.precio_base = float(request.form["precio_base"])
        producto.stock = int(request.form["stock"])
        if request.files.get("imagen"):
            nueva_imagen = guardar_imagen(request.files.get("imagen"))
            if nueva_imagen != 'default.png':
                producto.imagen_url = nueva_imagen
        db.session.commit()
        flash("Producto actualizado correctamente.", "success")
        return redirect(url_for("detalle_producto", producto_id=producto.id))
    return render_template("editar.html", producto=producto)

@app.route("/productos/<int:producto_id>/eliminar", methods=["POST"])
@rol_requerido("admin")
def eliminar_producto(producto_id):
    producto = Producto.query.get_or_404(producto_id)
    producto.activo = False
    db.session.commit()
    flash("Producto desactivado correctamente.", "success")
    return redirect(url_for("inicio"))

# ── AUTENTICACIÓN Y USUARIOS ─────────────────────────────────

@app.route("/registro", methods=["GET", "POST"])
def registro():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        if Usuario.query.filter_by(email=email).first():
            flash("El correo electrónico ya está registrado.", "danger")
            return render_template("registro.html")
        
        usuario = Usuario(nombre=request.form["nombre"], email=email, rol="cliente")
        usuario.set_password(request.form["password"])
        db.session.add(usuario)
        db.session.commit()
        flash("Cuenta creada exitosamente. Ahora puedes iniciar sesión.", "success")
        return redirect(url_for("login"))
    return render_template("registro.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        usuario = Usuario.query.filter_by(email=email).first()
        if usuario and usuario.check_password(password):
            session["usuario_id"] = usuario.id
            session["usuario_nombre"] = usuario.nombre
            session["usuario_rol"] = usuario.rol
            flash(f"¡Bienvenido/a, {usuario.nombre}!", "success")
            return redirect(url_for("inicio"))
        flash("Correo o contraseña incorrectos.", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("Has cerrado sesión.", "success")
    return redirect(url_for("inicio"))

# ── CARRITO DE COMPRAS ───────────────────────────────────────

@app.route("/carrito/agregar/<int:producto_id>", methods=["POST"])
@login_requerido
def agregar_carrito(producto_id):
    producto = Producto.query.get_or_404(producto_id)
    carrito = session.get("carrito", {})
    clave = str(producto_id)
    carrito[clave] = carrito.get(clave, 0) + 1
    session["carrito"] = carrito
    flash(f"'{producto.nombre}' agregado al carrito.", "success")
    return redirect(request.referrer or url_for("inicio"))

@app.route("/carrito")
@login_requerido
def ver_carrito():
    carrito = session.get("carrito", {})
    items = []
    total = 0.0

    for clave, cantidad in carrito.items():
        producto = Producto.query.get(int(clave))
        if producto:
            subtotal = producto.precio_final() * cantidad
            total += subtotal
            items.append({"producto": producto, "cantidad": cantidad, "subtotal": subtotal})

    return render_template("carrito.html", items=items, total=total)

@app.route("/carrito/eliminar/<int:producto_id>", methods=["POST"])
@login_requerido
def eliminar_carrito(producto_id):
    carrito = session.get("carrito", {})
    clave = str(producto_id)

    if clave in carrito:
        del carrito[clave]
        session["carrito"] = carrito
        flash("Producto quitado del carrito.", "success")

    return redirect(url_for("ver_carrito"))

if __name__ == "__main__":
    app.run(debug=True)