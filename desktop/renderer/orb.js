// Picks the orb renderer: 3D core when WebGL works, otherwise the 2D fallback.
// Both expose the same API: set({state, quality, reducedMotion}), setSpeech(level, available), start(), stop().
import { HolographicCore } from './core.js';
import { Orb2D } from './orb2d.js';

export function createOrb(canvas, { quality = 'Balanced', forceFallback = false } = {}) {
  if (!forceFallback) {
    try {
      return new HolographicCore(canvas, { quality });
    } catch (error) {
      console.warn('WebGL unavailable, using the 2D orb:', error?.message || error);
    }
  }
  // A canvas that has a WebGL context cannot hand out a 2D one, so swap in a fresh element.
  const fresh = document.createElement('canvas');
  fresh.id = canvas.id; fresh.setAttribute('aria-label', canvas.getAttribute('aria-label') || '');
  canvas.replaceWith(fresh);
  return new Orb2D(fresh, { quality });
}
