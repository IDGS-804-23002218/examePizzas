from pizzeria import pizzeria
from flask import render_template, request, redirect, url_for, flash, session
from models import db, Cliente, Pizza, Pedido, DetallePedido
import forms
import datetime

@pizzeria.route("/pizzeria", methods=["GET"])
def index():
    pizzas_temp = session.get('pizzas_temp', [])
    total = sum(p['subtotal'] for p in pizzas_temp)
    cliente = session.get('cliente', {})
    return render_template("pizzeria/index.html",
        pizzas=pizzas_temp,
        total=total,
        cliente=cliente
    )

@pizzeria.route("/pizzeria/agregar", methods=["GET", "POST"])
def agregar():
    cliente_form = forms.ClienteForm(request.form)
    pizza_form = forms.PizzaForm(request.form)

    if request.method == "GET":
        cliente = session.get('cliente', {})
        if cliente:
            cliente_form.nombre.data = cliente.get('nombre')
            cliente_form.direccion.data = cliente.get('direccion')
            cliente_form.telefono.data = cliente.get('telefono')
            if cliente.get('fecha'):
                cliente_form.fecha.data = datetime.datetime.strptime(cliente.get('fecha'), '%d-%m-%Y').date()

    if request.method == "POST":
        if cliente_form.validate() and pizza_form.validate():
            session['cliente'] = {
                'nombre': cliente_form.nombre.data,
                'direccion': cliente_form.direccion.data,
                'telefono': cliente_form.telefono.data,
                'fecha': cliente_form.fecha.data.strftime('%d-%m-%Y')
            }

            tamano = pizza_form.tamano.data
            num_pizzas = pizza_form.num_pizzas.data

            ingredientes = []
            if pizza_form.jamon.data:
                ingredientes.append("Jamón")
            if pizza_form.pina.data:
                ingredientes.append("Piña")
            if pizza_form.champinones.data:
                ingredientes.append("Champiñones")

            ingredientes_str = ", ".join(ingredientes) if ingredientes else "Sin ingredientes"

            precios = {'Chica': 40, 'Mediana': 80, 'Grande': 120}
            precio_base = precios[tamano]
            subtotal = (precio_base + len(ingredientes) * 10) * num_pizzas

            pizzas = session.get('pizzas_temp', [])
            pizzas.append({
                'tamano': tamano,
                'ingredientes': ingredientes_str,
                'cantidad': num_pizzas,
                'subtotal': subtotal
            })
            session['pizzas_temp'] = pizzas
            flash("Pizza agregada correctamente.", "success")
            return redirect(url_for('pizzeria.index'))
        else:
            flash("Por favor completa todos los campos correctamente.", "error")

    return render_template("pizzeria/agregar.html",
        cliente_form=cliente_form,
        pizza_form=pizza_form
    )

@pizzeria.route("/pizzeria/quitar/<int:index>", methods=["GET", "POST"])
def quitar(index):
    pizzas = session.get('pizzas_temp', [])

    if index < 0 or index >= len(pizzas):
        flash("Pizza no encontrada.", "error")
        return redirect(url_for('pizzeria.index'))

    pizza = pizzas[index]

    if request.method == "POST":
        pizzas.pop(index)
        session['pizzas_temp'] = pizzas
        flash("Pizza eliminada correctamente.", "success")
        return redirect(url_for('pizzeria.index'))

    return render_template("pizzeria/quitar.html", pizza=pizza, index=index)

@pizzeria.route("/pizzeria/terminar", methods=["POST"])
def terminar():
    pizzas = session.get('pizzas_temp', [])
    cliente_data = session.get('cliente', {})

    if not pizzas:
        flash("No hay pizzas en el pedido.", "error")
        return redirect(url_for('pizzeria.index'))

    if not cliente_data:
        flash("Faltan datos del cliente. Agrega una pizza primero.", "error")
        return redirect(url_for('pizzeria.index'))

    total = sum(p['subtotal'] for p in pizzas)

    cliente = Cliente(
        nombre=cliente_data['nombre'],
        direccion=cliente_data['direccion'],
        telefono=cliente_data['telefono']
    )
    db.session.add(cliente)
    db.session.flush()

    fecha = datetime.datetime.strptime(cliente_data['fecha'], '%d-%m-%Y').date()

    pedido = Pedido(
        id_cliente=cliente.id_cliente,
        fecha=fecha,
        total=total
    )
    db.session.add(pedido)
    db.session.flush()

    for p in pizzas:
        pizza = Pizza(
            tamano=p['tamano'],
            ingredientes=p['ingredientes'],
            precio=p['subtotal'] / p['cantidad']
        )
        db.session.add(pizza)
        db.session.flush()

        detalle = DetallePedido(
            id_pedido=pedido.id_pedido,
            id_pizza=pizza.id_pizza,
            cantidad=p['cantidad'],
            subtotal=p['subtotal']
        )
        db.session.add(detalle)

    db.session.commit()
    session.pop('pizzas_temp', None)
    session.pop('cliente', None)

    flash(f"Pedido registrado correctamente. Total a pagar: ${total}", "success")
    return redirect(url_for('pizzeria.index'))

@pizzeria.route("/pizzeria/consultas", methods=["GET", "POST"])
def consultas():
    resultados = []
    total_acumulado = 0
    tipo = None
    busqueda = None
    pedido_detalle = None

    if request.method == "POST" and 'consultar' in request.form:
        tipo = request.form.get('tipo')
        busqueda = request.form.get('busqueda', '').strip().lower()

        dias = {
            'lunes': 0, 'martes': 1, 'miércoles': 2, 'miercoles': 2,
            'jueves': 3, 'viernes': 4, 'sábado': 5, 'sabado': 5, 'domingo': 6
        }
        meses = {
            'enero': 1, 'febrero': 2, 'marzo': 3, 'abril': 4,
            'mayo': 5, 'junio': 6, 'julio': 7, 'agosto': 8,
            'septiembre': 9, 'octubre': 10, 'noviembre': 11, 'diciembre': 12
        }

        if tipo == 'dia':
            num_dia = dias.get(busqueda)
            if num_dia is None:
                flash("Día no válido. Ingresa: lunes, martes, etc.", "error")
            else:
                pedidos = Pedido.query.join(Cliente).all()
                resultados = [p for p in pedidos if p.fecha.weekday() == num_dia]
                total_acumulado = sum(float(p.total) for p in resultados)
                if not resultados:
                    flash(f"No hay pedidos registrados el día {busqueda}.", "error")

        elif tipo == 'mes':
            num_mes = meses.get(busqueda)
            if num_mes is None:
                flash("Mes no válido. Ingresa: enero, febrero, etc.", "error")
            else:
                pedidos = Pedido.query.join(Cliente).all()
                resultados = [p for p in pedidos if p.fecha.month == num_mes]
                total_acumulado = sum(float(p.total) for p in resultados)
                if not resultados:
                    flash(f"No hay pedidos registrados en el mes de {busqueda}.", "error")

    if request.method == "POST" and 'ver_detalle' in request.form:
        id_pedido = request.form.get('id_pedido')
        pedido_detalle = db.session.get(Pedido, int(id_pedido))
        tipo = request.form.get('tipo')
        busqueda = request.form.get('busqueda')

    return render_template("pizzeria/consultas.html",
        resultados=resultados,
        total_acumulado=total_acumulado,
        tipo=tipo,
        busqueda=busqueda,
        pedido_detalle=pedido_detalle
    )