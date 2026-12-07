PRODUCTS = {
    "LED-IN-P15-10050": dict(width=1000, height=500, pitch=1.5, environment="Indoor", maintenance="Frontale", cost_m2=1700.0),
    "LED-OUT-P35-50100": dict(width=500, height=1000, pitch=3.5, environment="Outdoor", maintenance="Posteriore", cost_m2=1500.0),
}
MAINTENANCE = ["Da definire", "Frontale", "Posteriore", "Frontale e posteriore"]

def matching_product(width, height, pitch, environment):
    return next((code for code, p in PRODUCTS.items() if (width, height, pitch, environment) == (p["width"], p["height"], p["pitch"], p["environment"])), None)
