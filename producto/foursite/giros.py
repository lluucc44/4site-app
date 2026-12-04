"""Perfiles de giro en lenguaje simple.

Cada giro define:
- tipos_google: tipos de Google Places (API New) que cuentan como competencia directa.
- palabras: palabras en el nombre que confirman que es competencia.
- excluir: palabras en el nombre que descartan un resultado (falsos positivos).
- modo: "paso"    -> vive de la gente que pasa por enfrente (conveniencia, impulso).
        "destino" -> el cliente lo busca a propósito (lo encuentra en Maps, recomendación).
        "mixto"   -> ambas cosas.
- atractores: qué lugares cercanos suelen traer clientes a este giro y cuánto pesan
  (puntos sobre 35). Son criterios de 4site, no estadísticas medidas.
- margen_ref: margen bruto de referencia para la calculadora (el cliente lo puede cambiar).
- ticket_ref: gasto típico por cliente de referencia (el cliente lo debe cambiar).
- revisar: qué comprobar en persona, específico del giro.
"""

GIROS = {
    "cafeteria": {
        "nombre": "Cafetería",
        "tipos_google": ["cafe", "coffee_shop"],
        "palabras": ["cafe", "café", "coffee", "espresso", "barista"],
        "excluir": ["internet", "oxxo", "pemex", "gasolin"],
        "modo": "mixto",
        "atractores": {"universidad": 12, "oficinas_bancos": 8, "transporte": 8, "escuela": 4,
                       "plaza_super": 6, "salud": 5, "parque": 4},
        "margen_ref": 65, "ticket_ref": 85,
        "revisar": [
            "Cuenta cuántas personas pasan frente al local entre 7:30 y 9:30 am: es el horario fuerte de una cafetería.",
            "Revisa si hay espacio para 4–8 lugares y si la banqueta permite sacar una mesa (y si la autoridad lo permite).",
            "Confirma que la instalación eléctrica soporte una máquina de espresso (normalmente requiere 220 V).",
        ],
    },
    "comida_rapida": {
        "nombre": "Comida rápida, tacos o antojitos",
        "tipos_google": ["fast_food_restaurant", "meal_takeaway", "mexican_restaurant", "hamburger_restaurant"],
        "palabras": ["taco", "taquer", "torta", "burger", "hamburgues", "antojit", "quesadill", "gordita",
                     "pizza", "alitas", "hot dog", "pollo", "tamal", "comida"],
        "excluir": [],
        "modo": "paso",
        "atractores": {"escuela": 8, "universidad": 9, "transporte": 10, "plaza_super": 6,
                       "gasolinera": 5, "oficinas_bancos": 6, "salud": 5},
        "margen_ref": 60, "ticket_ref": 90,
        "revisar": [
            "Visita a la hora de comida (1:30–3:30 pm) y en la noche: mira dónde come la gente de la zona y cuánto espera.",
            "Pregunta si el local permite salida de humo/campana y si tiene trampa de grasa o se puede instalar.",
            "Confirma el gas (estacionario o natural) y quién paga la adecuación.",
        ],
    },
    "restaurante": {
        "nombre": "Restaurante o fonda",
        "tipos_google": ["restaurant", "mexican_restaurant"],
        "palabras": ["restaurant", "fonda", "cocina", "comedor", "mariscos", "pozole", "comida", "bistro",
                     "trattoria", "parrilla", "sushi"],
        "excluir": ["hotel", "oxxo"],
        "modo": "mixto",
        "atractores": {"oficinas_bancos": 10, "plaza_super": 7, "salud": 6, "universidad": 6,
                       "transporte": 6, "parque": 4, "escuela": 3},
        "margen_ref": 60, "ticket_ref": 180,
        "revisar": [
            "Visita de lunes a viernes a la hora de comida y también un sábado: compara cuánta gente hay en los restaurantes vecinos.",
            "Pregunta por salida de humo, trampa de grasa, gas y capacidad eléctrica.",
            "Revisa si hay dónde estacionarse o si tus clientes llegarán caminando.",
        ],
    },
    "panaderia": {
        "nombre": "Panadería o repostería",
        "tipos_google": ["bakery"],
        "palabras": ["pan", "bakery", "reposter", "pastel", "bizcocher"],
        "excluir": [],
        "modo": "paso",
        "atractores": {"escuela": 7, "transporte": 8, "plaza_super": 5, "parque": 5,
                       "oficinas_bancos": 4, "salud": 3},
        "margen_ref": 55, "ticket_ref": 70,
        "revisar": [
            "Cuenta personas que pasan entre 7 y 9 am y entre 6 y 8 pm: son los horarios fuertes del pan.",
            "Si vas a hornear ahí, confirma gas, ventilación y que el reglamento permita horno en ese local.",
            "Observa si los vecinos compran pan en súper o en panadería de barrio.",
        ],
    },
    "abarrotes": {
        "nombre": "Abarrotes o minisúper",
        "tipos_google": ["convenience_store", "grocery_store"],
        "palabras": ["abarrot", "miscel", "minisuper", "mini super", "tienda", "oxxo", "7-eleven", "seven",
                     "six", "kiosko", "circle k", "extra"],
        "excluir": ["ropa", "celular", "zapat"],
        "modo": "paso",
        "atractores": {"escuela": 7, "transporte": 8, "parque": 4, "gasolinera": 3,
                       "salud": 4, "oficinas_bancos": 4},
        "margen_ref": 22, "ticket_ref": 75,
        "revisar": [
            "Ubica las tiendas de cadena (OXXO, 7-Eleven, Bodega Aurrera Express) a menos de 300 m: compiten por horario y precio.",
            "Cuenta cuántas casas o edificios hay en las 2–3 cuadras alrededor: tu cliente compra a pie.",
            "Pregunta si el local tiene espacio para bodega y si los proveedores pueden descargar enfrente.",
        ],
    },
    "farmacia": {
        "nombre": "Farmacia",
        "tipos_google": ["pharmacy", "drugstore"],
        "palabras": ["farmac", "botica", "similares", "benavides", "guadalajara", "del ahorro", "san pablo"],
        "excluir": ["veterin"],
        "modo": "mixto",
        "atractores": {"salud": 14, "transporte": 6, "plaza_super": 5, "escuela": 3,
                       "oficinas_bancos": 3, "parque": 2},
        "margen_ref": 28, "ticket_ref": 220,
        "revisar": [
            "Identifica consultorios, clínicas o laboratorios a menos de 300 m: son tu principal fuente de recetas.",
            "Revisa si hay farmacias de cadena con consultorio adjunto (cobran consulta muy barata).",
            "Si vas a vender antibióticos o controlados, consulta con COFEPRIS los requisitos del local y del responsable sanitario.",
        ],
    },
    "estetica": {
        "nombre": "Estética, barbería o uñas",
        "tipos_google": ["beauty_salon", "hair_care", "barber_shop", "nail_salon"],
        "palabras": ["estetic", "estétic", "barber", "salon", "salón", "uñas", "nails", "hair", "peluquer", "spa", "beauty"],
        "excluir": ["mascota", "canin", "pet"],
        "modo": "mixto",
        "atractores": {"plaza_super": 6, "transporte": 6, "oficinas_bancos": 6, "escuela": 3,
                       "universidad": 6, "parque": 3, "salud": 2},
        "margen_ref": 70, "ticket_ref": 180,
        "revisar": [
            "Pregunta en 2–3 estéticas vecinas cuánto cobran un corte y un servicio de uñas: te ubica en precio.",
            "Revisa toma de agua y desagüe para lavacabezas.",
            "Observa si la zona tiene clientela que regresa (vive o trabaja cerca) o solo gente de paso.",
        ],
    },
    "gimnasio": {
        "nombre": "Gimnasio o estudio de ejercicio",
        "tipos_google": ["gym", "fitness_center"],
        "palabras": ["gym", "gimnas", "fitness", "crossfit", "yoga", "pilates", "box", "spinning", "cycling"],
        "excluir": [],
        "modo": "destino",
        "atractores": {"universidad": 7, "oficinas_bancos": 6, "parque": 5, "plaza_super": 5,
                       "transporte": 4, "escuela": 2},
        "margen_ref": 75, "ticket_ref": 600,
        "revisar": [
            "Pregunta por la resistencia del piso y si los vecinos de arriba/abajo aceptan ruido y vibración.",
            "Visita entre 6 y 9 am y entre 6 y 9 pm: mira dónde se estaciona la gente y cuánto tarda en llegar.",
            "Pregunta precios y promociones de los gimnasios cercanos, incluidas cadenas de bajo costo.",
        ],
    },
    "consultorio": {
        "nombre": "Consultorio (médico, dental, nutrición, fisioterapia)",
        "tipos_google": ["doctor", "dentist", "physiotherapist"],
        "palabras": ["consult", "dental", "dentist", "odonto", "médic", "medic", "nutri", "fisio", "clínica", "clinica", "dr.", "dra."],
        "excluir": ["veterin", "farmac"],
        "modo": "destino",
        "atractores": {"salud": 10, "plaza_super": 5, "oficinas_bancos": 6, "transporte": 6,
                       "escuela": 3, "universidad": 3},
        "margen_ref": 75, "ticket_ref": 600,
        "revisar": [
            "Confirma que el uso de suelo permita servicios de salud y qué pide COFEPRIS o la secretaría estatal para tu especialidad.",
            "Revisa accesibilidad: planta baja o elevador, rampa y baño accesible.",
            "Pregunta si hay estacionamiento para pacientes; muchas consultas se pierden por no tener dónde dejar el auto.",
        ],
    },
    "guarderia": {
        "nombre": "Guardería o preescolar",
        "tipos_google": ["preschool", "child_care_agency"],
        "palabras": ["guarder", "kinder", "jardín de niños", "jardin de ninos", "preescolar", "estancia infantil",
                     "maternal", "daycare"],
        "excluir": [],
        "modo": "destino",
        "atractores": {"oficinas_bancos": 7, "escuela": 7, "parque": 6, "salud": 4,
                       "transporte": 5, "plaza_super": 4},
        "margen_ref": 45, "ticket_ref": 3500,
        "revisar": [
            "Antes de rentar, consulta los requisitos de Protección Civil y de la SEP o del DIF para el local (salidas, metros por niño, planta baja).",
            "Revisa que no haya bares, gasolineras o talleres colindantes que impidan el permiso.",
            "Mira a qué hora pasan las familias rumbo al trabajo y si pueden detenerse enfrente para dejar a los niños.",
        ],
    },
    "ferreteria": {
        "nombre": "Ferretería o tlapalería",
        "tipos_google": ["hardware_store"],
        "palabras": ["ferret", "tlapal", "material", "plomer", "electric", "pintura", "herramient"],
        "excluir": [],
        "modo": "destino",
        "atractores": {"plaza_super": 5, "gasolinera": 5, "transporte": 4, "escuela": 2,
                       "oficinas_bancos": 3, "parque": 2},
        "margen_ref": 30, "ticket_ref": 350,
        "revisar": [
            "Observa si hay construcciones o remodelaciones en la zona: son tus clientes de volumen.",
            "Confirma dónde pueden estacionarse o descargar los clientes con material pesado.",
            "Ubica las ferreterías grandes o de cadena en 2 km a la redonda: compites por surtido y precio.",
        ],
    },
    "veterinaria": {
        "nombre": "Veterinaria o tienda de mascotas",
        "tipos_google": ["veterinary_care", "pet_store"],
        "palabras": ["veterin", "mascota", "pet", "canin", "felin", "groom", "estetica canina"],
        "excluir": [],
        "modo": "destino",
        "atractores": {"parque": 9, "plaza_super": 6, "oficinas_bancos": 3, "transporte": 4,
                       "escuela": 2, "salud": 2},
        "margen_ref": 50, "ticket_ref": 350,
        "revisar": [
            "Da una vuelta por el parque más cercano en la mañana o en la tarde y cuenta cuántas personas pasean perro.",
            "Si vas a dar consulta o cirugía, confirma los permisos sanitarios y el manejo de residuos.",
            "Pregunta si los vecinos aceptan ladridos y si hay ventilación suficiente.",
        ],
    },
    "lavanderia": {
        "nombre": "Lavandería o tintorería",
        "tipos_google": ["laundry"],
        "palabras": ["lavander", "tintorer", "laundry", "planchad"],
        "excluir": [],
        "modo": "mixto",
        "atractores": {"universidad": 9, "transporte": 6, "plaza_super": 6, "oficinas_bancos": 5,
                       "escuela": 2, "parque": 2},
        "margen_ref": 55, "ticket_ref": 120,
        "revisar": [
            "Observa si hay edificios de departamentos pequeños o casas de huéspedes: es tu cliente principal.",
            "Confirma toma de agua, drenaje y capacidad eléctrica o de gas para lavadoras y secadoras industriales.",
            "Pregunta si se permite el ruido de las máquinas y en qué horario.",
        ],
    },
    "ropa": {
        "nombre": "Tienda de ropa, calzado o accesorios",
        "tipos_google": ["clothing_store", "shoe_store"],
        "palabras": ["ropa", "boutique", "moda", "zapat", "calzado", "fashion", "tenis", "accesorio"],
        "excluir": [],
        "modo": "mixto",
        "atractores": {"plaza_super": 10, "transporte": 8, "oficinas_bancos": 5, "universidad": 5,
                       "escuela": 2, "parque": 2},
        "margen_ref": 50, "ticket_ref": 450,
        "revisar": [
            "Cuenta personas que pasan un sábado al mediodía y un día entre semana por la tarde.",
            "Revisa si el aparador se ve desde la banqueta de enfrente y desde los autos.",
            "Pregunta qué negocios de ropa han abierto y cerrado en esa calle en el último año.",
        ],
    },
    "neveria": {
        "nombre": "Nevería, paletería o postres",
        "tipos_google": ["ice_cream_shop"],
        "palabras": ["nieve", "never", "paleter", "helad", "ice cream", "michoacana", "frappe", "postre", "crepa"],
        "excluir": [],
        "modo": "paso",
        "atractores": {"parque": 9, "escuela": 8, "plaza_super": 6, "transporte": 6,
                       "universidad": 5, "oficinas_bancos": 2},
        "margen_ref": 60, "ticket_ref": 55,
        "revisar": [
            "Visita una tarde de fin de semana: es cuando más se vende. Mira si hay familias caminando.",
            "Considera la temporada: en meses fríos las ventas bajan; pregunta a vecinos cómo les va en invierno.",
            "Revisa la capacidad eléctrica para congeladores y si el local recibe sol directo.",
        ],
    },
}

MODO_EXPLICACION = {
    "paso": ("Vive de la gente que pasa por enfrente. Importa mucho cuántas personas caminan o "
             "se detienen ahí, y tener pocos competidores muy cerca."),
    "destino": ("El cliente lo busca a propósito (en Google Maps o por recomendación). Importa más que "
                "sea fácil llegar y estacionarse que el paso de gente. Que existan algunos competidores "
                "puede ser buena señal: indica que en la zona sí se busca este servicio."),
    "mixto": ("Combina gente que pasa con clientes que llegan a propósito. Importan tanto la visibilidad "
              "como tener una razón clara para elegirte frente a los vecinos."),
}

# Categorías de lugares que atraen gente. Tipos de Google Places (API New).
ATRACTORES = {
    "escuela":        {"nombre": "Escuelas",                  "tipos": ["school", "primary_school", "secondary_school", "preschool"]},
    "universidad":    {"nombre": "Universidades",             "tipos": ["university"]},
    "salud":          {"nombre": "Hospitales y clínicas",     "tipos": ["hospital", "medical_lab"]},
    "transporte":     {"nombre": "Transporte público",        "tipos": ["transit_station", "bus_station", "subway_station", "train_station", "light_rail_station"]},
    "plaza_super":    {"nombre": "Plazas y supermercados",    "tipos": ["shopping_mall", "supermarket", "department_store"]},
    "gasolinera":     {"nombre": "Gasolineras",               "tipos": ["gas_station"]},
    "parque":         {"nombre": "Parques",                   "tipos": ["park"]},
    "oficinas_bancos":{"nombre": "Bancos y oficinas públicas", "tipos": ["bank", "city_hall", "local_government_office", "post_office"]},
}

# Tipos que sabemos válidos en la API New como respaldo si alguno de arriba es rechazado.
TIPOS_SEGUROS_ATRACTORES = ["school", "university", "hospital", "transit_station", "bus_station",
                            "subway_station", "shopping_mall", "supermarket", "gas_station", "park", "bank"]


def opciones_giro():
    return list(GIROS.keys())


def nombre_giro(key):
    return GIROS[key]["nombre"]
