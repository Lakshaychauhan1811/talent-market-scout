(() => {
  "use strict";

  // Background 3D skyline for the result screen using Three.js r128.
  // Falls back silently to the CSS gradient if WebGL is unavailable or reduced motion is enabled.
  const canvas = document.getElementById("skyline-canvas");
  let renderer = null;
  let scene = null;
  let camera = null;
  let group = null;
  let frameId = null;
  let angle = 0;

  function canRunWebGL() {
    if (!canvas || !window.THREE) return false;
    if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      return false;
    }
    try {
      return Boolean(canvas.getContext("webgl") || canvas.getContext("experimental-webgl"));
    } catch (_err) {
      return false;
    }
  }

  // Initialize the Three.js renderer, scene, camera, and lights once.
  function initScene() {
    if (renderer) return true;
    if (!canRunWebGL()) return false;

    const THREE = window.THREE;
    renderer = new THREE.WebGLRenderer({ canvas: canvas, alpha: true, antialias: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(window.innerWidth, window.innerHeight, false);

    scene = new THREE.Scene();
    camera = new THREE.PerspectiveCamera(42, window.innerWidth / window.innerHeight, 0.1, 200);

    // Soft navy ambient light plus a warm amber key light from the dusk horizon.
    scene.add(new THREE.AmbientLight(0x6b8ab8, 0.75));
    const sun = new THREE.DirectionalLight(0xffc061, 1.15);
    sun.position.set(18, 24, 14);
    scene.add(sun);

    group = new THREE.Group();
    scene.add(group);

    window.addEventListener("resize", () => {
      if (!renderer || !camera) return;
      camera.aspect = window.innerWidth / window.innerHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(window.innerWidth, window.innerHeight, false);
    });
    return true;
  }

  // Rebuild the city block with one box-shaped building per relevant posting (capped at 150).
  function buildBuildings(postingsCount) {
    const THREE = window.THREE;
    while (group.children.length > 0) {
      const mesh = group.children.pop();
      mesh.geometry.dispose();
      mesh.material.dispose();
    }

    const count = Math.min(Math.max(Math.floor(Number(postingsCount) || 0), 0), 150);
    if (count === 0) return;

    const cols = Math.ceil(Math.sqrt(count));
    const spacing = 1.65;
    const offset = ((cols - 1) * spacing) / 2;

    for (let i = 0; i < count; i += 1) {
      const col = i % cols;
      const row = Math.floor(i / cols);
      // Vary building height deterministically so the skyline looks balanced.
      const height = 1.4 + ((i * 7) % 11) * 0.55;
      const geo = new THREE.BoxGeometry(1.05, height, 1.05);
      const mat = new THREE.MeshStandardMaterial({
        color: i % 5 === 0 ? 0xffc061 : 0x163659,
        roughness: 0.7,
        metalness: 0.15,
        transparent: true,
        opacity: 0.85
      });
      const box = new THREE.Mesh(geo, mat);
      box.position.set(col * spacing - offset, height / 2 - 4, row * spacing - offset);
      group.add(box);
    }
  }

  // Gently orbit the camera around the skyline.
  function animate() {
    frameId = window.requestAnimationFrame(animate);
    angle += 0.0022;
    const radius = 26;
    camera.position.set(Math.cos(angle) * radius, 8.5, Math.sin(angle) * radius);
    camera.lookAt(0, -1, 0);
    renderer.render(scene, camera);
  }

  window.TalentSkyline = {
    show(postingsCount) {
      if (!initScene()) return;
      buildBuildings(postingsCount);
      canvas.hidden = false;
      if (frameId === null) animate();
    },
    hide() {
      if (frameId !== null) {
        window.cancelAnimationFrame(frameId);
        frameId = null;
      }
      if (canvas) canvas.hidden = true;
    }
  };
})();
