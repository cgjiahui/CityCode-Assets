"""Assemble the reduced scene and its independently loadable viewer."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
from PIL import Image

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def package(source, generated, ground_image, frontend, output):
    shutil.copytree(frontend, output)
    index = output / "index.html"
    index.write_text(index.read_text().replace("<head>", '<head><meta name="citycode-scene-profile" content="lite">'))
    city = output / "city"
    city.mkdir()
    shutil.copytree(generated / "districts", city / "districts")
    data = json.loads((source / "scene.json").read_bytes())
    districts = json.loads((generated / "districts.json").read_bytes())
    for item in districts:
        if digest(city / "districts" / item["path"]) != item["sha256"]:
            raise ValueError("District bytes differ from the generated catalog")
    ground = data["ground"]
    (city / "ground").mkdir()
    height = ground["height"]
    for name in [ground["land_mask"], height["path"]]:
        shutil.copyfile(source / name, city / name)
    overview = city / "ground/overview.jpg"
    with Image.open(ground_image) as im:
        im.thumbnail((1536, 1536), getattr(Image,"Resampling",Image).LANCZOS)
        im.convert("RGB").save(overview, quality=85, optimize=True)
    lite_ground = {k:ground[k] for k in ("land","land_mask","bounds","map_z_m","water_z_m")}
    lite_ground.update(height=height, overview="ground/overview.jpg", tiles=[], source_image_sha256=digest(overview))
    instances = [{k:r[k] for k in ("id","bounds","footprint","mesh")} for r in data["instances"]]
    if sorted(r["id"] for r in instances) != sorted(i for d in districts for i in d["instances"]):
        raise ValueError("District coverage does not match the city")
    scene = dict(schema=data["schema"], bounds=data["bounds"], instances=instances, districts=districts,
                 ground=lite_ground, models={}, walk_points=data["walk_points"], props=data["props"],
                 bridges=[], supports=[], stats={"instances":len(instances)},
                 presentation={"quality":"lightweight","source_revision":data["revision"]})
    scene["revision"] = hashlib.sha256(json.dumps(scene,sort_keys=True).encode()).hexdigest()[:16]
    (city / "scene.json").write_text(json.dumps(scene,separators=(",",":")))
    (output / ".nojekyll").touch()
    print(json.dumps({"revision":scene["revision"], "districts":len(districts),
        "placements":len(instances),"triangles":sum(d["faces"] for d in districts),
        "scene_bytes":sum(p.stat().st_size for p in city.rglob("*") if p.is_file()),
        "site_bytes":sum(p.stat().st_size for p in output.rglob("*") if p.is_file())}))

if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("source","generated","ground_image","frontend","output"):
        parser.add_argument(name,type=Path)
    package(**vars(parser.parse_args()))
