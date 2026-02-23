import trimesh
import numpy as np
from PIL import Image
from pathlib import Path
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class ThumbnailError(Exception):
    """Custom exception for thumbnail generation"""
    pass


class ThumbnailGenerator:
    """Generate thumbnails from STL files"""

    def __init__(self, size: int = 512):
        self.size = size

    def generate(self, stl_path: Path, output_path: Path) -> None:
        """
        Generate thumbnail from STL file using matplotlib for 2D projection

        Args:
            stl_path: Path to STL file
            output_path: Path where thumbnail should be saved
        """
        try:
            logger.info(f"Generating thumbnail for {stl_path}")

            # Load STL
            mesh = trimesh.load(str(stl_path))

            # Handle multi-body meshes
            if isinstance(mesh, trimesh.Scene):
                # Combine all geometries
                mesh = trimesh.util.concatenate(
                    [geom for geom in mesh.geometry.values() if isinstance(geom, trimesh.Trimesh)]
                )

            if not isinstance(mesh, trimesh.Trimesh):
                raise ThumbnailError("Failed to load mesh from STL")

            # Create a simple projection-based thumbnail instead of 3D rendering
            # This doesn't require pyglet or any windowing system

            # Get mesh bounds
            bounds = mesh.bounds
            center = mesh.centroid

            # Create an orthographic projection view (isometric-like)
            # Rotate mesh for better view angle
            rotation_matrix = trimesh.transformations.euler_matrix(
                np.radians(30),  # X rotation
                np.radians(45),  # Y rotation
                np.radians(0)    # Z rotation
            )

            # Apply rotation
            vertices = mesh.vertices.copy()
            vertices_homogeneous = np.column_stack([vertices, np.ones(len(vertices))])
            rotated_vertices = vertices_homogeneous @ rotation_matrix.T
            rotated_vertices = rotated_vertices[:, :3]

            # Project to 2D (remove Z coordinate)
            points_2d = rotated_vertices[:, :2]

            # Create image with PIL
            from PIL import ImageDraw

            img = Image.new('RGB', (self.size, self.size), color='white')
            draw = ImageDraw.Draw(img)

            # Normalize coordinates to fit image
            min_x, min_y = points_2d.min(axis=0)
            max_x, max_y = points_2d.max(axis=0)

            margin = 0.1  # 10% margin
            scale_x = self.size * (1 - 2 * margin) / (max_x - min_x) if max_x != min_x else 1
            scale_y = self.size * (1 - 2 * margin) / (max_y - min_y) if max_y != min_y else 1
            scale = min(scale_x, scale_y)

            offset_x = self.size / 2 - (max_x + min_x) / 2 * scale
            offset_y = self.size / 2 - (max_y + min_y) / 2 * scale

            # Calculate face normals for shading
            # Simple lighting from top-right-front direction
            light_direction = np.array([0.5, 0.5, 1.0])
            light_direction = light_direction / np.linalg.norm(light_direction)

            # Draw filled faces with shading
            for face_idx, face in enumerate(mesh.faces):
                # Get 3D vertices of the face
                v0, v1, v2 = rotated_vertices[face]

                # Calculate face normal in 3D
                edge1 = v1 - v0
                edge2 = v2 - v0
                normal = np.cross(edge1, edge2)
                normal_length = np.linalg.norm(normal)

                if normal_length > 0:
                    normal = normal / normal_length

                    # Calculate shading (dot product with light direction)
                    # Only render front-facing triangles (normal.z > 0)
                    if normal[2] > 0:
                        shade = max(0.2, abs(np.dot(normal, light_direction)))

                        # Convert shade to grayscale color (darker = more shade)
                        color_value = int(255 * shade)
                        fill_color = (color_value, color_value, color_value)

                        # Get 2D points for drawing
                        points = []
                        for vertex_idx in face:
                            x = points_2d[vertex_idx, 0] * scale + offset_x
                            # Flip Y axis (image coordinates start from top)
                            y = self.size - (points_2d[vertex_idx, 1] * scale + offset_y)
                            points.append((x, y))

                        # Draw filled triangle
                        draw.polygon(points, fill=fill_color, outline='black')

            # Save to file
            output_path.parent.mkdir(parents=True, exist_ok=True)
            img.save(str(output_path), format='PNG')

            logger.info(f"Thumbnail saved to {output_path}")

        except Exception as e:
            logger.error(f"Failed to generate thumbnail for {stl_path}: {e}")
            raise ThumbnailError(f"Thumbnail generation failed: {e}")

    def generate_from_bytes(self, stl_data: bytes, output_path: Path) -> None:
        """
        Generate thumbnail from STL file data in memory

        Args:
            stl_data: STL file content as bytes
            output_path: Path where thumbnail should be saved
        """
        # Write to temp file and process
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".stl", delete=False) as tmp:
            tmp.write(stl_data)
            tmp_path = Path(tmp.name)

        try:
            self.generate(tmp_path, output_path)
        finally:
            # Clean up temp file
            if tmp_path.exists():
                tmp_path.unlink()


def needs_thumbnail(item_thumb_path: Optional[str], cache_thumb_path: Path) -> bool:
    """
    Check if item needs thumbnail generation

    Args:
        item_thumb_path: Path to thumbnail in repo (if exists)
        cache_thumb_path: Path to cached thumbnail

    Returns:
        True if thumbnail should be generated
    """
    # If there's a thumbnail in the repo, we don't need to generate
    if item_thumb_path:
        return False

    # If cached thumbnail doesn't exist, we need to generate
    if not cache_thumb_path.exists():
        return True

    return False
