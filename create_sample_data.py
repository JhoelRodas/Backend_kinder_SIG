"""
Script para insertar datos de prueba en la base de datos.
Incluye un usuario, un niño, un área de monitoreo y ubicaciones de ejemplo.
"""

from app.database import SessionLocal, init_db
from app.models.user import User
from app.models.child import Child
from app.models.monitoring_area import MonitoringArea, ChildAreaAssignment
from app.models.location import Location
from app.utils.security import hash_password
from app.utils.spatial import create_polygon_wkt, create_point_wkt
from datetime import datetime, date
import uuid


def create_sample_data():
    """Create sample data for testing"""
    
    # Initialize database
    init_db()
    
    # Create database session
    db = SessionLocal()
    
    try:
        print("🚀 Creating sample data...")
        
        # 1. Create a parent/guardian user
        print("\n1️⃣ Creating user (parent)...")
        user = User(
            email="maria.perez@example.com",
            full_name="María Pérez",
            phone="+591 70000000",
            password_hash=hash_password("password123")
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        print(f"✅ User created: {user.email} (ID: {user.id})")
        
        # 2. Create a child
        print("\n2️⃣ Creating child...")
        child = Child(
            user_id=user.id,
            full_name="Pedrito Pérez",
            birth_date=date(2020, 5, 15),
            device_id="DEVICE_12345"  # Smartphone ID
        )
        db.add(child)
        db.commit()
        db.refresh(child)
        print(f"✅ Child created: {child.full_name} (ID: {child.id})")
        
        # 3. Create a monitoring area (kindergarten in Santa Cruz)
        print("\n3️⃣ Creating monitoring area (Kinder)...")
        
        # Example polygon coordinates for a kindergarten area
        # This is a small rectangular area in Santa Cruz, Bolivia
        # Coordinates: [longitude, latitude]
        polygon_coords = [
            [-63.18240, -17.78340],  # Northwest corner
            [-63.18210, -17.78340],  # Northeast corner
            [-63.18210, -17.78370],  # Southeast corner
            [-63.18240, -17.78370],  # Southwest corner
            [-63.18240, -17.78340]   # Close the polygon
        ]
        
        polygon_geom = create_polygon_wkt(polygon_coords)
        
        area = MonitoringArea(
            name="Kinder Los Angelitos - Santa Cruz",
            description="Jardín de infantes en la zona norte de Santa Cruz de la Sierra",
            address="Av. San Martín entre 3er y 4to Anillo",
            geometry=polygon_geom
        )
        db.add(area)
        db.commit()
        db.refresh(area)
        print(f"✅ Monitoring area created: {area.name} (ID: {area.id})")
        
        # 4. Assign child to area
        print("\n4️⃣ Assigning child to area...")
        assignment = ChildAreaAssignment(
            child_id=child.id,
            area_id=area.id,
            start_date=date.today(),
            is_active=True
        )
        db.add(assignment)
        db.commit()
        print(f"✅ Child assigned to area")
        
        # 5. Create sample locations
        print("\n5️⃣ Creating sample locations...")
        
        # Location 1: Inside the area (safe)
        location1_geom = create_point_wkt(-63.18225, -17.78355)  # Inside
        location1 = Location(
            child_id=child.id,
            location=location1_geom,
            accuracy=10.5,
            battery_level=85,
            timestamp=datetime.utcnow(),
            is_inside_area=True
        )
        db.add(location1)
        
        # Location 2: Outside the area (triggers alert)
        location2_geom = create_point_wkt(-63.18300, -17.78400)  # Outside
        location2 = Location(
            child_id=child.id,
            location=location2_geom,
            accuracy=12.0,
            battery_level=80,
            timestamp=datetime.utcnow(),
            is_inside_area=False
        )
        db.add(location2)
        
        db.commit()
        print(f"✅ Created 2 sample locations")
        
        # Print summary
        print("\n" + "="*60)
        print("✨ SAMPLE DATA CREATED SUCCESSFULLY!")
        print("="*60)
        print(f"\n📧 Login Credentials:")
        print(f"   Email: {user.email}")
        print(f"   Password: password123")
        print(f"\n👶 Child:")
        print(f"   Name: {child.full_name}")
        print(f"   Device ID: {child.device_id}")
        print(f"   Child ID: {child.id}")
        print(f"\n🏫 Monitoring Area:")
        print(f"   Name: {area.name}")
        print(f"   Address: {area.address}")
        print(f"   Area ID: {area.id}")
        print(f"\n📍 Sample Locations:")
        print(f"   Location 1: Inside area (safe)")
        print(f"   Location 2: Outside area (should trigger alert)")
        print("\n" + "="*60)
        print("\n🔗 Next steps:")
        print("1. Start the server: uvicorn app.main:app --reload")
        print("2. Open Swagger UI: http://localhost:8000/api/docs")
        print("3. Login with the credentials above")
        print("4. Test the geofencing by creating new locations")
        print("="*60 + "\n")
        
    except Exception as e:
        print(f"\n❌ Error creating sample data: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    create_sample_data()
