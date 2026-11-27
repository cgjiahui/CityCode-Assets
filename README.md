# CityCode lightweight scene

[Explore the lightweight city](https://cgjiahui.github.io/CityCode-Assets/) · [Open the standard demo](https://cgjiahui.github.io/CityCode/) · [Paper](https://arxiv.org/abs/2610.18342)

The lightweight viewer includes all 560 building placements in 33 districts, simplified generated meshes, a baked ground overview and procedural street objects. Both orbit and street navigation are available. The standard demo offers additional building detail, terrain materials and elevated roads.

GitHub Actions restores the pinned public archive in `site-release.json`, verifies its checksum and publishes the viewer and scene together. Visitors fetch both from this Pages site. The standard viewer opens the lightweight site when a required scene resource fails or the initial scene stops making progress. Visitors can also switch manually.

The geometry preparation tools use meshoptimizer 0.25 and the glTF Transform dependencies from the CityCode homepage. Compile `tools/simplify-building.cpp` with meshoptimizer's `src/simplifier.cpp` and its include directory, then set `CITYCODE_SIMPLIFIER` to the executable. Run `node tools/build-districts.mjs INPUT_CITY OUTPUT_CITY` and `python tools/package_scene.py INPUT_CITY OUTPUT_CITY GROUND_OVERVIEW_JPG COMPILED_HOMEPAGE OUTPUT_SITE`.

MIT applies to project-owned source code. Runtime library notices ship with the viewer. Asset and image rights are separate from the code license. City Sample content © Epic Games.
