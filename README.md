# Backend - Sistema GIS de Monitoreo Infantil

Backend para el sistema de monitoreo en tiempo real de niños preescolares usando FastAPI, PostgreSQL con PostGIS y Firebase Cloud Messaging.

## 📋 Requisitos Previos

- **Python 3.10+**
- **PostgreSQL 14+** con extensión **PostGIS**
- **Firebase** proyecto configurado para Cloud Messaging
- **Google Maps API** key (para el frontend móvil)

## 🚀 Instalación

### 1. Crear entorno virtual

```bash
# Windows
python -m venv venv
.\venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

### 2. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 3. Configurar PostgreSQL + PostGIS

#### Instalar PostgreSQL y PostGIS

**Windows:**
- Descargar PostgreSQL desde https://www.postgresql.org/download/windows/
- Durante la instalación, seleccionar la extensión PostGIS en Stack Builder

**Linux (Ubuntu):**
```bash
sudo apt update
sudo apt install postgresql postgresql-contrib postgis
```

#### Crear base de datos

```sql
-- Conectarse a PostgreSQL
psql -U postgres

-- Crear base de datos
CREATE DATABASE sig_monitoreo;

-- Conectarse a la base de datos
\c sig_monitoreo

-- Crear extensión PostGIS
CREATE EXTENSION postgis;

-- Verificar instalación de PostGIS
SELECT PostGIS_Version();
```

### 4. Configurar variables de entorno

Copiar el archivo `.env.example` a `.env` y configurar:

```bash
cp .env.example .env
```

Editar `.env`:

```ini
# Database Configuration
DATABASE_URL=postgresql://postgres:tu_password@localhost:5432/sig_monitoreo

# JWT Configuration (generar una clave secreta segura)
SECRET_KEY=tu-clave-secreta-muy-segura-aqui

# Firebase Configuration
FIREBASE_CREDENTIALS_PATH=./firebase-credentials.json

# Google Maps API
GOOGLE_MAPS_API_KEY=tu-api-key-de-google-maps
```

### 5. Configurar Firebase

1. Ir a [Firebase Console](https://console.firebase.google.com/)
2. Crear un nuevo proyecto o seleccionar uno existente
3. Ir a **Project Settings** > **Service Accounts**
4. Click en **Generate new private key**
5. Guardar el archivo JSON como `firebase-credentials.json` en el directorio `backend/`

### 6. Inicializar la base de datos

El backend creará automáticamente las tablas al iniciar:

```bash
python -m app.main
```

## 🏃 Ejecutar el Servidor

### Modo desarrollo

```bash
# Desde el directorio backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

O directamente:

```bash
python -m app.main
```

El servidor estará disponible en: `http://localhost:8000`

### Documentación API

- **Swagger UI**: http://localhost:8000/api/docs
- **ReDoc**: http://localhost:8000/api/redoc

## 📊 Estructura del Proyecto

```
backend/
├── app/
│   ├── main.py              # Entry point de FastAPI
│   ├── config.py            # Configuración
│   ├── database.py          # Conexión PostgreSQL + PostGIS
│   ├── models/              # Modelos SQLAlchemy
│   │   ├── user.py
│   │   ├── child.py
│   │   ├── monitoring_area.py
│   │   ├── location.py
│   │   ├── alert.py
│   │   └── notification_token.py
│   ├── schemas/             # Schemas Pydantic
│   │   ├── user.py
│   │   ├── child.py
│   │   ├── monitoring_area.py
│   │   ├── location.py
│   │   └── alert.py
│   ├── api/                 # Endpoints/Routers
│   │   ├── auth.py         # Autenticación
│   │   └── locations.py    # Tracking
│   ├── services/            # Lógica de negocio
│   │   ├── geofencing.py   # Análisis espacial
│   │   └── notification.py # Push notifications
│   └── utils/               # Utilidades
│       ├── security.py      # JWT, hashing
│       └── spatial.py       # PostGIS helpers
├── requirements.txt
├── .env.example
└── README.md
```

## 🔧 Características Implementadas

### ✅ Autenticación
- Registro de usuarios (padres/tutores)
- Login con JWT tokens
- Protección de endpoints

### ✅ Geofencing
- Creación de áreas de monitoreo (polígonos PostGIS)
- Verificación en tiempo real usando `ST_Contains`
- Alertas automáticas cuando el niño sale del área

### ✅ Tracking de Ubicaciones
- Registro de ubicación GPS desde smartphone
- Historial de ubicaciones
- Batch upload para sincronización offline

### ✅ Notificaciones Push
- Firebase Cloud Messaging
- Alertas automáticas a padres
- Gestión de tokens FCM

## 🧪 Pruebas con API

### 1. Registrar un usuario

```bash
curl -X POST "http://localhost:8000/api/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "padre@example.com",
    "password": "password123",
    "full_name": "Juan Pérez",
    "phone": "+591 70000000"
  }'
```

### 2. Login

```bash
curl -X POST "http://localhost:8000/api/auth/login-json" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "padre@example.com",
    "password": "password123"
  }'
```

Respuesta:
```json
{
  "access_token": "eyJhbGc...",
  "token_type": "bearer",
  "expires_in": 1800
}
```

### 3. Registrar ubicación (requiere token)

```bash
curl -X POST "http://localhost:8000/api/locations/" \
  -H "Authorization: Bearer {tu_token}" \
  -H "Content-Type: application/json" \
  -d '{
    "child_id": "uuid-del-niño",
    "latitude": -17.7833,
    "longitude": -63.1821,
    "accuracy": 10.5,
    "battery_level": 85
  }'
```

## 🗺️ Operaciones PostGIS

### Consulta de ejemplo: Verificar si un punto está en un área

```sql
SELECT 
  child.full_name,
  area.name as area_name,
  ST_Contains(
    area.geometry,
    ST_SetSRID(ST_MakePoint(-63.1821, -17.7833), 4326)
  ) AS is_inside
FROM children child
JOIN child_area_assignments assignment ON child.id = assignment.child_id
JOIN monitoring_areas area ON assignment.area_id = area.id
WHERE child.id = 'uuid-del-niño';
```

### Crear un área de monitoreo (polígono)

```sql
INSERT INTO monitoring_areas (id, name, description, address, geometry)
VALUES (
  gen_random_uuid(),
  'Kinder Santa Cruz',
  'Jardín de infantes en la zona norte',
  'Av. Ejemplo 123',
  ST_GeomFromText(
    'POLYGON((-63.1821 -17.7833, -63.1820 -17.7833, -63.1820 -17.7832, -63.1821 -17.7832, -63.1821 -17.7833))',
    4326
  )
);
```

## 📱 Integración con App Móvil

El smartphone del niño debe:

1. **Obtener ubicación GPS** periódicamente (cada 30-60 segundos)
2. **Enviar al endpoint** `/api/locations/` con el token JWT del padre
3. **Recibir notificaciones** vía Firebase cuando se generen alertas

## 🔐 Seguridad

- **Contraseñas**: Hasheadas con bcrypt
- **Autenticación**: JWT con expiración configurable
- **Autorización**: Cada endpoint verifica que el usuario tenga acceso a los datos
- **CORS**: Configurado para permitir solo orígenes específicos

## ⚠️ Próximos Pasos

Endpoints pendientes de implementación:

- [ ] `/api/users/*` - Gestión de usuarios
- [ ] `/api/children/*` - Gestión de niños
- [ ] `/api/areas/*` - Gestión de áreas de monitoreo
- [ ] `/api/alerts/*` - Gestión de alertas
- [ ] WebSocket para tracking en tiempo real

## 📝 Notas

- El sistema usa **WGS84** (SRID 4326) para todas las geometrías
- Las coordenadas se almacenan como **(longitud, latitud)**
- Para producción, configurar HTTPS y actualizar SECRET_KEY
- Considerar rate limiting para endpoints de ubicación

## 🐛 Troubleshooting

### Error: "PostGIS extension not found"
```bash
# En PostgreSQL
CREATE EXTENSION postgis;
```

### Error: "Firebase credentials not found"
Verificar que `firebase-credentials.json` exista en el directorio backend

### Error de conexión a base de datos
Verificar que PostgreSQL esté corriendo y que la URL en `.env` sea correcta

## 📧 Soporte

Para problemas o preguntas: Ing. Franklin Calderon Flores
Materia: INF442-SA (2025)
