# Rucksack — licences and notices

Copyright (C) 2026 the Rucksack contributors.

## Code

Rucksack's code is free software: you can redistribute it and/or modify it under the terms of the **GNU Affero General Public License** as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later version. See [LICENSE](LICENSE).

It is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU Affero General Public License for more details.

Anyone who runs a modified version of Rucksack for users over a network (a website, an app backend) must offer those users the source code of that version (AGPL section 13).

## Documents, rules and reasoning

Everything in `docs/` (the design records, the rules and their reasoning, the bibliography notes) is licensed under the **Creative Commons Attribution 4.0 International licence (CC BY 4.0)**: https://creativecommons.org/licenses/by/4.0/

## Gear catalog data

The user-built gear catalog (when it exists) is licensed under the **Open Database License (ODbL) 1.0**: https://opendatacommons.org/licenses/odbl/1-0/

## Third-party work Rucksack builds on

| Work | Licence | Use |
|---|---|---|
| AWSOME tools by the Tyrol avalanche warning service and contributors (`opensmeteo`, `openavy`, `snowpacktools`, `punstable`, `pwl`, `recipes`, `profsnow`), https://gitlab.com/avalanche-warning | AGPL-3.0 | Open-Meteo → SNOWPACK input, SNOWPACK run setup, avalanche problems and layer instability from the output, the Tirol operational settings |
| SNOWPACK and MeteoIO by the WSL Institute for Snow and Avalanche Research SLF, https://snowpack.slf.ch | LGPL-3.0 | Snow-cover model (installed separately, run as a program) |
| Weather data by Open-Meteo.com, https://open-meteo.com | CC BY 4.0 | Weather input |
| MapLibre GL JS, https://maplibre.org | BSD-3-Clause | The app's map |
| maplibre-contour by onthegomap, https://github.com/onthegomap/maplibre-contour | BSD-3-Clause | Contour lines made in the browser from elevation tiles |
| Map data: OpenFreeMap vector tiles (OpenMapTiles schema) of OpenStreetMap data, https://openfreemap.org | ODbL (data), shown with attribution on the map | Base map of the app |
| Elevation: Mapterhorn tiles of Copernicus GLO-30, https://mapterhorn.com | see https://mapterhorn.com/attribution, shown on the map | Relief, contours, slope and aspect overlays |

## Not covered

Rucksack is experimental and weather-model based. **It is not an avalanche bulletin and has no field observations. You are responsible for your own decisions in the mountains.**
