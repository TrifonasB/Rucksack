// The painted map layers, off the main thread (painters.js): one tile per message, answered with a
// ready ImageBitmap (MapLibre takes it as it is: no PNG to encode and decode). State messages
// ({ state }) update what the painters read; they arrive in order with the tiles.
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
import { paintTile, setPaintState } from './painters.js'

self.onmessage = async (e) => {
  const m = e.data
  if (m.state) { setPaintState(m.state); return }
  const { id, kind, h, size, z, x, y, query, T } = m
  try {
    const px = paintTile(kind, h, size, z, x, y, query, T)
    if (!px) { self.postMessage({ id, empty: true }); return }
    const bmp = await createImageBitmap(new ImageData(px, size, size))
    self.postMessage({ id, bmp }, [bmp])
  } catch (err) {
    self.postMessage({ id, error: String(err?.message || err) })
  }
}
