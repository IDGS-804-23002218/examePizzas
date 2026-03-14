from flask_wtf import FlaskForm
from wtforms import StringField, RadioField, BooleanField, IntegerField, DateField
from wtforms import validators

class ClienteForm(FlaskForm):
    nombre = StringField('Nombre', [
        validators.DataRequired(message="El nombre es requerido"),
        validators.length(min=3, max=100)
    ])
    direccion = StringField('Dirección', [
        validators.DataRequired(message="La dirección es requerida"),
        validators.length(min=5, max=200)
    ])
    telefono = StringField('Teléfono', [
        validators.DataRequired(message="El teléfono es requerido")
    ])
    fecha = DateField('Fecha de compra', [
        validators.DataRequired(message="La fecha es requerida")
    ])

class PizzaForm(FlaskForm):
    tamano = RadioField('Tamaño de Pizza',
        choices=[('Chica', 'Chica $40'), ('Mediana', 'Mediana $80'), ('Grande', 'Grande $120')],
        validators=[validators.DataRequired(message="Seleccione un tamaño")]
    )
    jamon = BooleanField('Jamón $10')
    pina = BooleanField('Piña $10')
    champinones = BooleanField('Champiñones $10')
    num_pizzas = IntegerField('Num. de Pizzas', [
        validators.DataRequired(message="El número de pizzas es requerido"),
        validators.NumberRange(min=1, message="Ingrese un valor válido")
    ])