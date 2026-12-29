// A stored snow pit (the JSON mirror written by pit.js toCaaml) as a CAAML v6.0.3 snow-profile XML
// document, for download (O-38). Element order, required children and uom attributes follow
// CAAMLv6_SnowProfileIACS.xsd 6.0.3 (https://github.com/caaml/caaml-snow-profile-iacs). Not yet run
// through a validator: check one file before sending them to a partner.
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
import { aspectName } from './terrain.js'

const NS = 'http://caaml.org/Schemas/SnowProfileIACS/v6.0.3'
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&apos;' })[c])
const has = (v) => v !== undefined && v !== null && v !== ''
const el = (name, body, attrs = '') => `<caaml:${name}${attrs}>${body}</caaml:${name}>`
const cm = (name, v) => (has(v) ? el(name, esc(v), ' uom="cm"') : '')

// Tests stored before 2026-12-10 kept the code in `result` and the taps in `testScore`.
function testParts(x) {
  const code = x.code ?? x.result ?? null
  const taps = x.taps ?? (typeof x.testScore === 'number' ? x.testScore : null)
  return { code, taps }
}

function failedLayer(x) {
  return el('Layer', cm('depthTop', x.depthTop ?? 0))
}

function test(x) {
  const { code, taps } = testParts(x)
  const fc = has(x.fractureCharacter) ? el('fractureCharacter', esc(x.fractureCharacter)) : ''
  const failed = (results) => el('failedOn', failedLayer(x) + el('Results', results))
  switch (x.type) {
    case 'ExtColumnTest': {
      if (code === 'ECTX') return el('ExtColumnTest', '<caaml:noFailure/>')
      const score = code === 'ECTV' || code === 'ECTPV' ? 'ECTPV' : has(taps) ? `${code}${taps}` : null
      return score ? el('ExtColumnTest', failed(el('testScore', score))) : '' // ECTP/ECTN without taps: no valid score
    }
    case 'ComprTest': {
      if (code === 'CTN') return el('ComprTest', '<caaml:noFailure/>')
      const score = code === 'CTV' ? 'CTV' : has(taps) ? taps : code
      return has(score) ? el('ComprTest', failed(fc + el('testScore', esc(score)))) : ''
    }
    case 'RBlockTest':
      if (code === 'RB7') return el('RBlockTest', '<caaml:noFailure/>')
      return has(code) ? el('RBlockTest', failed(fc + el('testScore', esc(code)))) : ''
    case 'PropSawTest': {
      const prop = x.fracturePropagation ?? code
      if (!has(prop) || !has(x.cutLength) || !has(x.columnLength)) return '' // all three are required
      return el('PropSawTest', failed(el('fracturePropagation', esc(prop)) + cm('cutLength', x.cutLength) + cm('columnLength', x.columnLength)))
    }
    default:
      return ''
  }
}

// o: a row of published_observations (pit JSON in o.pit)
export function toCaamlXml(o) {
  const r = o.pit?.snowProfileResults || {}
  const layers = r.stratProfile?.layers || []
  const temps = r.tempProfile?.obs || []
  const id = String(o.id).replace(/[^A-Za-z0-9_-]/g, '')
  const when = o.pit?.timeRef?.recordTime || o.observed_at

  const strat = layers.length ? el('stratProfile', '<caaml:stratMetaData/>' + layers.map((l) => el('Layer',
    cm('depthTop', l.depthTop ?? 0)
    + cm('thickness', l.thickness)
    + (has(l.grainFormPrimary) ? el('grainFormPrimary', esc(l.grainFormPrimary)) : '')
    + (has(l.grainFormSecondary) ? el('grainFormSecondary', esc(l.grainFormSecondary)) : '')
    + (has(l.grainSize?.avg) ? el('grainSize', el('Components', el('avg', esc(l.grainSize.avg))
      + (has(l.grainSize.avgMax) ? el('avgMax', esc(l.grainSize.avgMax)) : '')), ' uom="mm"') : '')
    + (has(l.hardness) ? el('hardness', esc(l.hardness), ' uom=""') : '')
    + (has(l.wetness) ? el('wetness', esc(l.wetness), ' uom=""') : ''))).join('')) : ''

  const temp = temps.length ? el('tempProfile', '<caaml:tempMetaData/>' + temps.map((x) =>
    el('Obs', cm('depth', x.depth) + el('snowTemp', esc(x.snowTemp), ' uom="degC"'))).join('')) : ''

  const dens = layers.filter((l) => has(l.density))
  const density = dens.length ? el('densityProfile', el('densityMetaData', el('methodOfMeas', 'other'))
    + dens.map((l) => el('Layer', cm('depthTop', l.depthTop ?? 0) + cm('thickness', l.thickness)
      + el('density', esc(l.density), ' uom="kgm-3"'))).join('')) : ''

  const tests = (r.stbTests || []).map(test).join('')
  const hs = r.hS ?? o.total_depth_cm
  const aspect = o.aspect_deg != null ? aspectName(o.aspect_deg) : null

  const notes = [
    'Rucksack field report, unverified, not a bulletin. CC BY 4.0',
    o.nickname ? `observer ${o.nickname}` : null,
    o.blur_location ? 'position rounded to about 1 km' : null,
  ].filter(Boolean).join('; ')

  return '<?xml version="1.0" encoding="UTF-8"?>\n'
    + `<caaml:SnowProfile gml:id="SP_${id}" xmlns:caaml="${NS}" xmlns:gml="http://www.opengis.net/gml">`
    + el('metaData', el('comment', esc(notes)))
    + el('timeRef', el('recordTime', el('TimeInstant', el('timePosition', esc(when)))))
    + el('srcRef', `<caaml:Operation gml:id="OP_rucksack">${el('name', 'Rucksack')}`
      + (o.nickname ? `<caaml:contactPerson gml:id="P_${id}">${el('name', esc(o.nickname))}</caaml:contactPerson>` : '')
      + '</caaml:Operation>')
    + `<caaml:locRef gml:id="LOC_${id}">`
      + el('name', esc(o.site_name || o.pit?.locRef?.name || `Rucksack ${id.slice(0, 8)}`))
      + el('obsPointSubType', 'snow profile location')
      + (o.elevation_m != null ? el('validElevation', el('ElevationPosition', el('position', Math.round(o.elevation_m)), ' uom="m"')) : '')
      + (aspect && aspect !== '–' ? el('validAspect', el('AspectPosition', el('position', esc(aspect)))) : '')
      + (o.slope_deg != null ? el('validSlopeAngle', el('SlopeAnglePosition', el('position', Math.round(o.slope_deg)), ' uom="deg"')) : '')
      + el('pointLocation', `<gml:Point gml:id="PT_${id}" srsName="urn:ogc:def:crs:OGC:1.3:CRS84" srsDimension="2">`
        + `<gml:pos>${Number(o.lon)} ${Number(o.lat)}</gml:pos></gml:Point>`)
    + '</caaml:locRef>'
    + el('snowProfileResultsOf', el('SnowProfileMeasurements',
      cm('profileDepth', r.profileDepth)
      + (has(hs) ? el('snowPackCond', el('hS', el('Components', cm('height', hs)))) : '')
      + strat + temp + density
      + (tests ? el('stbTests', tests) : ''), ' dir="top down"'))
    + el('application', 'Rucksack')
    + '</caaml:SnowProfile>\n'
}
