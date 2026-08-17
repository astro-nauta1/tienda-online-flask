from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class Usuario(db.Model):
    __tablename__ = 'usuarios'
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    rol = db.Column(db.String(20), nullable=False, default='cliente')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Producto(db.Model):
    __tablename__ = 'productos'
    id = db.Column(db.Integer, primary_key=True)
    codigo = db.Column(db.String(20), unique=True, nullable=False)
    nombre = db.Column(db.String(100), nullable=False)
    precio_base = db.Column(db.Float, nullable=False)
    stock = db.Column(db.Integer, default=0)
    activo = db.Column(db.Boolean, default=True)
    tipo = db.Column(db.String(20), nullable=False)
    imagen_url = db.Column(db.String(255), nullable=True, default='default.png')

    __mapper_args__ = {
        'polymorphic_on': tipo,
        'polymorphic_identity': 'producto',
        'with_polymorphic': '*'
    }

    def precio_final(self):
        return self.precio_base

class ProductoFisico(Producto):
    __tablename__ = 'productos_fisicos'
    id = db.Column(db.Integer, db.ForeignKey('productos.id'), primary_key=True)
    peso_kg = db.Column(db.Float, nullable=False)
    costo_envio_por_kg = db.Column(db.Float, nullable=False)

    __mapper_args__ = {
        'polymorphic_identity': 'fisico'
    }

    def precio_final(self):
        return self.precio_base + (self.peso_kg * self.costo_envio_por_kg)

class ProductoDigital(Producto):
    __tablename__ = 'productos_digitales'
    id = db.Column(db.Integer, db.ForeignKey('productos.id'), primary_key=True)
    licencia = db.Column(db.String(50), nullable=False)

    __mapper_args__ = {
        'polymorphic_identity': 'digital'
    }

    def precio_final(self):
        if self.licencia == 'comercial':
            return self.precio_base * 1.5
        return self.precio_base

class ProductoPerecible(Producto):
    __tablename__ = 'productos_perecibles'
    id = db.Column(db.Integer, db.ForeignKey('productos.id'), primary_key=True)
    dias_para_vencer = db.Column(db.Integer, nullable=False)

    __mapper_args__ = {
        'polymorphic_identity': 'perecible'
    }

    def precio_final(self):
        if self.dias_para_vencer <= 3:
            return self.precio_base * 0.5
        elif self.dias_para_vencer <= 7:
            return self.precio_base * 0.8
        return self.precio_base