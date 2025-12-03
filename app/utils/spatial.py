from typing import List, Tuple, Optional
from shapely.geometry import Point, Polygon
from geoalchemy2.shape import to_shape, from_shape
from geoalchemy2.elements import WKTElement
import json


def create_point_wkt(longitude: float, latitude: float, srid: int = 4326) -> WKTElement:
    """
    Create a PostGIS POINT from longitude and latitude.
    
    Args:
        longitude: Longitude coordinate
        latitude: Latitude coordinate
        srid: Spatial Reference System Identifier (default: 4326 for WGS84)
        
    Returns:
        WKTElement that can be stored in PostGIS POINT column
    """
    point = Point(longitude, latitude)
    return from_shape(point, srid=srid)


def create_polygon_wkt(coordinates: List[List[float]], srid: int = 4326) -> WKTElement:
    """
    Create a PostGIS POLYGON from a list of coordinate pairs.
    
    Args:
        coordinates: List of [longitude, latitude] pairs
        srid: Spatial Reference System Identifier (default: 4326 for WGS84)
        
    Returns:
        WKTElement that can be stored in PostGIS POLYGON column
    """
    # Shapely expects (x, y) which is (longitude, latitude)
    coords = [(coord[0], coord[1]) for coord in coordinates]
    
    # Ensure the polygon is closed (first point = last point)
    if coords[0] != coords[-1]:
        coords.append(coords[0])
    
    polygon = Polygon(coords)
    return from_shape(polygon, srid=srid)


def extract_coordinates_from_point(geom) -> Tuple[float, float]:
    """
    Extract longitude and latitude from a PostGIS POINT geometry.
    
    Args:
        geom: PostGIS geometry object
        
    Returns:
        Tuple of (longitude, latitude)
    """
    shape = to_shape(geom)
    return (shape.x, shape.y)


def extract_coordinates_from_polygon(geom) -> List[List[float]]:
    """
    Extract coordinates from a PostGIS POLYGON geometry.
    
    Args:
        geom: PostGIS geometry object
        
    Returns:
        List of [longitude, latitude] pairs
    """
    shape = to_shape(geom)
    coords = list(shape.exterior.coords)
    return [[coord[0], coord[1]] for coord in coords]


def geometry_to_geojson(geom) -> Optional[dict]:
    """
    Convert PostGIS geometry to GeoJSON format.
    
    Args:
        geom: PostGIS geometry object
        
    Returns:
        GeoJSON dict or None if conversion fails
    """
    if geom is None:
        return None
    
    try:
        shape = to_shape(geom)
        return json.loads(json.dumps(shape.__geo_interface__))
    except Exception as e:
        print(f"Error converting geometry to GeoJSON: {e}")
        return None


def point_in_polygon(point_lon: float, point_lat: float, polygon_coords: List[List[float]]) -> bool:
    """
    Check if a point is inside a polygon using Shapely (client-side check).
    Note: For production, prefer PostGIS ST_Contains for database-side checks.
    
    Args:
        point_lon: Point longitude
        point_lat: Point latitude
        polygon_coords: List of [longitude, latitude] pairs defining the polygon
        
    Returns:
        True if point is inside polygon, False otherwise
    """
    point = Point(point_lon, point_lat)
    
    # Ensure polygon is closed
    coords = [(coord[0], coord[1]) for coord in polygon_coords]
    if coords[0] != coords[-1]:
        coords.append(coords[0])
    
    polygon = Polygon(coords)
    return polygon.contains(point)


def calculate_distance(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    """
    Calculate approximate distance between two points in meters.
    Uses simple Euclidean distance for small distances.
    For accurate results, use PostGIS ST_Distance with geography type.
    
    Args:
        lon1, lat1: First point coordinates
        lon2, lat2: Second point coordinates
        
    Returns:
        Distance in meters (approximate)
    """
    # Simple approximation: 1 degree ≈ 111km at equator
    # For accurate calculations, use PostGIS ST_Distance
    from math import sqrt
    
    dx = (lon2 - lon1) * 111000 * abs(lat1) / 90  # Adjust for latitude
    dy = (lat2 - lat1) * 111000
    
    return sqrt(dx**2 + dy**2)
