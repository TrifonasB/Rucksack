// The avalanche terrain, off the main thread (avyterrain.js).
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
import { terrainFromBlock } from './avyterrain.js'

self.onmessage = (e) => {
  const { id, raw, size, cell } = e.data
  const T = terrainFromBlock(raw, size, cell)
  self.postMessage({ id, T }, [T.slope.buffer, T.runSect.buffer, T.runTop.buffer])
}
