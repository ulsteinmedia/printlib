import { useEffect } from 'react';
import { Canvas, useLoader } from '@react-three/fiber';
import { OrbitControls, Stage } from '@react-three/drei';
import { STLLoader } from 'three/examples/jsm/loaders/STLLoader.js';
import * as THREE from 'three';
import { getDownloadURL } from '../lib/api';

interface STLModelProps {
  url: string;
}

function STLModel({ url }: STLModelProps) {
  const geometry = useLoader(STLLoader, url);

  // Center the geometry
  useEffect(() => {
    geometry.computeBoundingBox();
    const center = new THREE.Vector3();
    geometry.boundingBox?.getCenter(center);
    geometry.translate(-center.x, -center.y, -center.z);
  }, [geometry]);

  return (
    <mesh geometry={geometry}>
      <meshStandardMaterial color="#3b82f6" />
    </mesh>
  );
}

interface STLViewerProps {
  itemId: string;
}

export default function STLViewer({ itemId }: STLViewerProps) {
  const stlUrl = getDownloadURL(itemId, 'stl');

  return (
    <div className="w-full h-full bg-gray-800 rounded-lg overflow-hidden">
      <Canvas camera={{ position: [0, 0, 100], fov: 50 }}>
        <Stage environment="city" intensity={0.6}>
          <STLModel url={stlUrl} />
        </Stage>
        <OrbitControls makeDefault />
      </Canvas>
    </div>
  );
}
