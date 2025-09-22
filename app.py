from flask import Flask, render_template, jsonify, request
from flask_socketio import SocketIO, emit
import random
import datetime
import json
from threading import Thread
import time
import uuid

app = Flask(__name__)
app.config["SECRET_KEY"] = "eess_dashboard_secret_key_2024"
socketio = SocketIO(app, cors_allowed_origins="*")


# Sistema de Gestión de Estación de Servicio de Combustible (EESS)
class EESSManager:
    def __init__(self):
        # Definición de combustibles disponibles
        self.fuel_types = {
            "premium": {
                "name": "Gasolina Premium",
                "price_per_liter": 5.45,
                "octanage": 95,
                "color": "#FFD700",
            },
            "regular": {
                "name": "Gasolina Regular",
                "price_per_liter": 5.15,
                "octanage": 84,
                "color": "#32CD32",
            },
            "diesel": {
                "name": "Diesel",
                "price_per_liter": 4.85,
                "octanage": 0,
                "color": "#FF6347",
            },
            "glp": {
                "name": "GLP (Gas Licuado)",
                "price_per_liter": 2.15,
                "octanage": 0,
                "color": "#4169E1",
            },
        }

        # Bombas de combustible (dispensadores)
        self.pumps = {
            "pump_1": {
                "name": "Bomba 1",
                "fuel_types": ["premium", "regular"],
                "status": "active",
                "current_transaction": None,
                "daily_sales": 0,
                "total_liters_dispensed": 0,
            },
            "pump_2": {
                "name": "Bomba 2",
                "fuel_types": ["premium", "regular"],
                "status": "active",
                "current_transaction": None,
                "daily_sales": 0,
                "total_liters_dispensed": 0,
            },
            "pump_3": {
                "name": "Bomba 3",
                "fuel_types": ["diesel"],
                "status": "active",
                "current_transaction": None,
                "daily_sales": 0,
                "total_liters_dispensed": 0,
            },
            "pump_4": {
                "name": "Bomba 4 (GLP)",
                "fuel_types": ["glp"],
                "status": "active",
                "current_transaction": None,
                "daily_sales": 0,
                "total_liters_dispensed": 0,
            },
        }

        # Tanques de almacenamiento
        self.tanks = {
            "tank_premium": {
                "fuel_type": "premium",
                "capacity": 10000,  # litros
                "current_level": 8500,
                "min_level": 1000,
                "last_refill": datetime.datetime.now() - datetime.timedelta(days=3),
            },
            "tank_regular": {
                "fuel_type": "regular",
                "capacity": 15000,
                "current_level": 12300,
                "min_level": 1500,
                "last_refill": datetime.datetime.now() - datetime.timedelta(days=2),
            },
            "tank_diesel": {
                "fuel_type": "diesel",
                "capacity": 8000,
                "current_level": 6750,
                "min_level": 800,
                "last_refill": datetime.datetime.now() - datetime.timedelta(days=4),
            },
            "tank_glp": {
                "fuel_type": "glp",
                "capacity": 5000,
                "current_level": 4200,
                "min_level": 500,
                "last_refill": datetime.datetime.now() - datetime.timedelta(days=1),
            },
        }

        # Historial de transacciones
        self.transactions = []
        self.daily_stats = {
            "total_sales": 0,
            "total_liters": 0,
            "transactions_count": 0,
            "average_sale": 0,
        }

        # Generar algunas transacciones de ejemplo para el día actual
        self._generate_sample_transactions()

    def _generate_sample_transactions(self):
        """Genera transacciones de ejemplo para simular actividad"""
        today = datetime.datetime.now().date()

        # Generar entre 20-50 transacciones del día
        num_transactions = random.randint(20, 50)

        for _ in range(num_transactions):
            fuel_type = random.choice(list(self.fuel_types.keys()))
            liters = round(random.uniform(10, 80), 2)
            price_per_liter = self.fuel_types[fuel_type]["price_per_liter"]
            total_amount = round(liters * price_per_liter, 2)

            # Hora aleatoria del día
            hour = random.randint(6, 22)
            minute = random.randint(0, 59)
            transaction_time = datetime.datetime.combine(
                today, datetime.time(hour, minute)
            )

            transaction = {
                "id": str(uuid.uuid4())[:8],
                "timestamp": transaction_time,
                "fuel_type": fuel_type,
                "liters": liters,
                "price_per_liter": price_per_liter,
                "total_amount": total_amount,
                "pump_id": random.choice(list(self.pumps.keys())),
                "payment_method": random.choice(["cash", "card", "mobile"]),
            }

            self.transactions.append(transaction)

            # Actualizar estadísticas diarias
            self.daily_stats["total_sales"] += total_amount
            self.daily_stats["total_liters"] += liters
            self.daily_stats["transactions_count"] += 1

            # Reducir nivel del tanque correspondiente
            for tank_id, tank in self.tanks.items():
                if tank["fuel_type"] == fuel_type:
                    tank["current_level"] -= liters
                    break

        # Calcular promedio de venta
        if self.daily_stats["transactions_count"] > 0:
            self.daily_stats["average_sale"] = round(
                self.daily_stats["total_sales"]
                / self.daily_stats["transactions_count"],
                2,
            )

    def get_current_status(self):
        """Obtiene el estado actual de la estación"""
        # Simular actividad en tiempo real
        active_pumps = 0
        for pump_id, pump in self.pumps.items():
            if pump["status"] == "active":
                active_pumps += 1
                # Simular transacción en curso ocasionalmente
                if random.random() < 0.15:  # 15% probabilidad
                    pump["current_transaction"] = {
                        "fuel_type": random.choice(pump["fuel_types"]),
                        "liters_dispensed": round(random.uniform(5, 40), 2),
                        "start_time": datetime.datetime.now()
                        - datetime.timedelta(minutes=random.randint(1, 5)),
                    }
                else:
                    pump["current_transaction"] = None

        return {
            "active_pumps": active_pumps,
            "total_pumps": len(self.pumps),
            "daily_stats": self.daily_stats,
            "tank_levels": self.get_tank_levels(),
            "fuel_prices": {
                k: v["price_per_liter"] for k, v in self.fuel_types.items()
            },
            "alerts": self.get_alerts(),
        }

    def get_tank_levels(self):
        """Obtiene los niveles actuales de los tanques"""
        tank_data = {}
        for tank_id, tank in self.tanks.items():
            percentage = round((tank["current_level"] / tank["capacity"]) * 100, 1)
            status = "normal"
            if tank["current_level"] <= tank["min_level"]:
                status = "critical"
            elif percentage < 25:
                status = "low"

            tank_data[tank_id] = {
                "fuel_type": tank["fuel_type"],
                "fuel_name": self.fuel_types[tank["fuel_type"]]["name"],
                "current_level": tank["current_level"],
                "capacity": tank["capacity"],
                "percentage": percentage,
                "status": status,
                "last_refill": tank["last_refill"].strftime("%d/%m/%Y"),
            }
        return tank_data

    def get_pump_status(self):
        """Obtiene el estado de todas las bombas"""
        pump_data = {}
        for pump_id, pump in self.pumps.items():
            pump_data[pump_id] = {
                "name": pump["name"],
                "fuel_types": [
                    self.fuel_types[ft]["name"] for ft in pump["fuel_types"]
                ],
                "status": pump["status"],
                "current_transaction": pump["current_transaction"],
                "daily_sales": pump["daily_sales"],
                "total_liters_dispensed": pump["total_liters_dispensed"],
            }
        return pump_data

    def get_alerts(self):
        """Genera alertas del sistema"""
        alerts = []

        # Verificar niveles críticos de tanques
        for tank_id, tank in self.tanks.items():
            if tank["current_level"] <= tank["min_level"]:
                alerts.append(
                    {
                        "type": "critical",
                        "message": f'Nivel crítico en {self.fuel_types[tank["fuel_type"]]["name"]} - {tank["current_level"]}L restantes',
                        "timestamp": datetime.datetime.now(),
                    }
                )

        # Verificar bombas inactivas
        inactive_pumps = [
            pump_id
            for pump_id, pump in self.pumps.items()
            if pump["status"] != "active"
        ]
        if inactive_pumps:
            alerts.append(
                {
                    "type": "warning",
                    "message": f'Bombas inactivas: {", ".join(inactive_pumps)}',
                    "timestamp": datetime.datetime.now(),
                }
            )

        return alerts

    def create_transaction(self, pump_id, fuel_type, liters):
        """Crea una nueva transacción de venta"""
        if pump_id not in self.pumps:
            return {"error": "Bomba no encontrada"}

        if fuel_type not in self.pumps[pump_id]["fuel_types"]:
            return {"error": "Combustible no disponible en esta bomba"}

        # Verificar disponibilidad en tanque
        tank_id = f"tank_{fuel_type}"
        if tank_id not in self.tanks:
            return {"error": "Tanque no encontrado"}

        if self.tanks[tank_id]["current_level"] < liters:
            return {"error": "Combustible insuficiente en tanque"}

        # Crear transacción
        price_per_liter = self.fuel_types[fuel_type]["price_per_liter"]
        total_amount = round(liters * price_per_liter, 2)

        transaction = {
            "id": str(uuid.uuid4())[:8],
            "timestamp": datetime.datetime.now(),
            "fuel_type": fuel_type,
            "liters": liters,
            "price_per_liter": price_per_liter,
            "total_amount": total_amount,
            "pump_id": pump_id,
            "payment_method": "pending",
        }

        # Actualizar inventario
        self.tanks[tank_id]["current_level"] -= liters
        self.pumps[pump_id]["daily_sales"] += total_amount
        self.pumps[pump_id]["total_liters_dispensed"] += liters

        # Actualizar estadísticas diarias
        self.daily_stats["total_sales"] += total_amount
        self.daily_stats["total_liters"] += liters
        self.daily_stats["transactions_count"] += 1
        self.daily_stats["average_sale"] = round(
            self.daily_stats["total_sales"] / self.daily_stats["transactions_count"], 2
        )

        self.transactions.append(transaction)

        return {"success": True, "transaction": transaction}


# Instancia del gestor EESS
eess_manager = EESSManager()


@app.route("/")
def dashboard():
    """Página principal del dashboard EESS"""
    return render_template("dashboard.html")


@app.route("/sales")
def sales():
    """Página de ventas y transacciones"""
    return render_template("sales.html")


@app.route("/inventory")
def inventory():
    """Página de gestión de inventario"""
    return render_template("inventory.html")


@app.route("/configuration")
def configuration():
    """Página de configuración"""
    return render_template("configuration.html")


@app.route("/reports")
def reports():
    """Página de reportes"""
    return render_template("reports.html")


# APIs para el sistema EESS
@app.route("/api/current-status")
def get_current_status():
    """API endpoint para obtener el estado actual de la estación"""
    status_data = eess_manager.get_current_status()
    status_data["timestamp"] = datetime.datetime.now().isoformat()
    return jsonify(status_data)


@app.route("/api/tanks")
def get_tank_levels():
    """API endpoint para obtener niveles de tanques"""
    return jsonify(eess_manager.get_tank_levels())


@app.route("/api/pumps")
def get_pump_status():
    """API endpoint para obtener estado de bombas"""
    return jsonify(eess_manager.get_pump_status())


@app.route("/api/fuel-prices")
def get_fuel_prices():
    """API endpoint para obtener precios de combustibles"""
    return jsonify(
        {k: v["price_per_liter"] for k, v in eess_manager.fuel_types.items()}
    )


@app.route("/api/transactions")
def get_transactions():
    """API endpoint para obtener transacciones recientes"""
    # Obtener las últimas 20 transacciones
    recent_transactions = sorted(
        eess_manager.transactions, key=lambda x: x["timestamp"], reverse=True
    )[:20]

    # Formatear timestamps para JSON
    formatted_transactions = []
    for t in recent_transactions:
        transaction = t.copy()
        transaction["timestamp"] = t["timestamp"].isoformat()
        transaction["fuel_name"] = eess_manager.fuel_types[t["fuel_type"]]["name"]
        formatted_transactions.append(transaction)

    return jsonify(formatted_transactions)


@app.route("/api/sales-history")
def get_sales_history():
    """API endpoint para obtener histórico de ventas por hora"""
    # Generar datos de ventas por hora del día actual
    today = datetime.datetime.now().date()
    hourly_sales = {}

    for transaction in eess_manager.transactions:
        if transaction["timestamp"].date() == today:
            hour = transaction["timestamp"].hour
            if hour not in hourly_sales:
                hourly_sales[hour] = {
                    "hour": hour,
                    "total_sales": 0,
                    "total_liters": 0,
                    "transactions": 0,
                }

            hourly_sales[hour]["total_sales"] += transaction["total_amount"]
            hourly_sales[hour]["total_liters"] += transaction["liters"]
            hourly_sales[hour]["transactions"] += 1

    # Convertir a lista ordenada por hora
    sales_data = [
        hourly_sales.get(
            i, {"hour": i, "total_sales": 0, "total_liters": 0, "transactions": 0}
        )
        for i in range(24)
    ]

    return jsonify(sales_data)


@app.route("/api/create-transaction", methods=["POST"])
def create_transaction():
    """API endpoint para crear una nueva transacción"""
    data = request.get_json()

    required_fields = ["pump_id", "fuel_type", "liters"]
    if not all(field in data for field in required_fields):
        return jsonify({"error": "Campos requeridos: pump_id, fuel_type, liters"}), 400

    try:
        liters = float(data["liters"])
        if liters <= 0:
            return jsonify({"error": "Los litros deben ser mayor a 0"}), 400
    except ValueError:
        return jsonify({"error": "Los litros deben ser un número válido"}), 400

    result = eess_manager.create_transaction(
        pump_id=data["pump_id"], fuel_type=data["fuel_type"], liters=liters
    )

    if "error" in result:
        return jsonify(result), 400

    # Formatear timestamp para JSON
    result["transaction"]["timestamp"] = result["transaction"]["timestamp"].isoformat()

    return jsonify(result)


@app.route("/api/update-price", methods=["POST"])
def update_fuel_price():
    """API endpoint para actualizar precio de combustible"""
    data = request.get_json()

    if "fuel_type" not in data or "new_price" not in data:
        return jsonify({"error": "Campos requeridos: fuel_type, new_price"}), 400

    fuel_type = data["fuel_type"]
    if fuel_type not in eess_manager.fuel_types:
        return jsonify({"error": "Tipo de combustible no válido"}), 400

    try:
        new_price = float(data["new_price"])
        if new_price <= 0:
            return jsonify({"error": "El precio debe ser mayor a 0"}), 400
    except ValueError:
        return jsonify({"error": "El precio debe ser un número válido"}), 400

    old_price = eess_manager.fuel_types[fuel_type]["price_per_liter"]
    eess_manager.fuel_types[fuel_type]["price_per_liter"] = new_price

    return jsonify(
        {
            "success": True,
            "fuel_type": fuel_type,
            "old_price": old_price,
            "new_price": new_price,
            "timestamp": datetime.datetime.now().isoformat(),
        }
    )


@socketio.on("connect")
def handle_connect():
    print("Cliente conectado al sistema EESS")
    emit(
        "status",
        {
            "msg": "Conectado al sistema EESS",
            "timestamp": datetime.datetime.now().isoformat(),
        },
    )


@socketio.on("disconnect")
def handle_disconnect():
    print("Cliente desconectado del sistema EESS")


@socketio.on("request_current_status")
def handle_status_request():
    """Maneja solicitud de estado actual"""
    status = eess_manager.get_current_status()
    status["timestamp"] = datetime.datetime.now().isoformat()
    emit("current_status", status)


@socketio.on("create_transaction")
def handle_create_transaction(data):
    """Maneja creación de transacción vía WebSocket"""
    try:
        result = eess_manager.create_transaction(
            pump_id=data["pump_id"],
            fuel_type=data["fuel_type"],
            liters=float(data["liters"]),
        )

        if "error" in result:
            emit("transaction_error", result)
        else:
            # Formatear timestamp para JSON
            result["transaction"]["timestamp"] = result["transaction"][
                "timestamp"
            ].isoformat()
            emit("transaction_success", result)

            # Notificar a todos los clientes sobre la nueva transacción
            socketio.emit("new_transaction", result["transaction"])

    except Exception as e:
        emit("transaction_error", {"error": str(e)})


def background_thread():
    """Thread en segundo plano para enviar datos en tiempo real del sistema EESS"""
    while True:
        time.sleep(10)  # Actualizar cada 10 segundos

        try:
            # Obtener estado actual de la estación
            current_status = eess_manager.get_current_status()
            current_status["timestamp"] = datetime.datetime.now().isoformat()

            # Obtener estado de bombas
            pump_status = eess_manager.get_pump_status()

            # Obtener niveles de tanques
            tank_levels = eess_manager.get_tank_levels()

            # Datos en tiempo real para enviar a todos los clientes
            real_time_data = {
                "timestamp": datetime.datetime.now().isoformat(),
                "status": current_status,
                "pumps": pump_status,
                "tanks": tank_levels,
                "fuel_prices": {
                    k: v["price_per_liter"] for k, v in eess_manager.fuel_types.items()
                },
            }

            socketio.emit("real_time_data", real_time_data)

        except Exception as e:
            print(f"Error en background thread: {e}")
            time.sleep(5)  # Esperar un poco más si hay error


if __name__ == "__main__":
    print("Iniciando Sistema de Gestión EESS...")
    print(f"Combustibles disponibles: {list(eess_manager.fuel_types.keys())}")
    print(
        f'Bombas activas: {len([p for p in eess_manager.pumps.values() if p["status"] == "active"])}'
    )
    print(f'Transacciones del día: {eess_manager.daily_stats["transactions_count"]}')
    print(f'Ventas del día: ${eess_manager.daily_stats["total_sales"]:.2f}')

    # Iniciar el thread en segundo plano
    thread = Thread(target=background_thread)
    thread.daemon = True
    thread.start()

    socketio.run(app, debug=True, host="0.0.0.0", port=8080)
