"""Record the game data the fitting tests use, from EVE Ref, into
tests/fixtures/dogma.json. The tests then run offline.

Only needed when a test wants an item that isn't recorded yet. Add its name
to ITEMS or SKILLS and run, with the project's Python:

    .venv/bin/python tests/record_fixtures.py          (Linux/macOS)
    .venv\\Scripts\\python tests\\record_fixtures.py     (Windows)
"""

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from eve_common import esi_post  # noqa: E402
from fitdata import GameData  # noqa: E402

ITEMS = [
    "Pioneer", "Kestrel", "Buzzard", "Miner II", "Mining Laser Upgrade I",
    "Small F-S9 Regolith Compact Shield Extender",
    "Multispectrum Shield Hardener I", "1MN Y-S8 Compact Afterburner",
    "Small Core Defense Field Extender I", "Medium Core Defense Field Extender I",
    "Hobgoblin II", "Co-Processor I", "Micro Auxiliary Power Core I",
    "Small Ancillary Current Router I", "Small Processor Overclocking Unit I",
    "Light Missile Launcher II", "Covert Ops Cloaking Device II",
    "Core Probe Launcher II", "Damage Control II", "Nanite Repair Paste",
    "Micro Auxiliary Power Core II", "Nanofiber Internal Structure II",
    "Inertial Stabilizers II", "5MN Y-T8 Compact Microwarpdrive",
    "Relic Analyzer II", "Data Analyzer II", "Cargo Scanner I",
    "Scan Rangefinding Array I", "Interdiction Nullifier I",
    "Small Polycarbon Engine Housing I", "Small Gravity Capacitor Upgrade II",
    "Sisters Core Scanner Probe", "Expanded Probe Launcher I",
    "Hawk", "Ballistic Control System II", "Damage Control I",
    "1MN Afterburner II", "Small Shield Booster II", "Small Shield Extender II",
    "Cap Recharger II", "Arbalest Compact Light Missile Launcher",
    "Small Kinetic Shield Reinforcer I", "Scourge Light Missile",
    "Inferno Light Missile", "Mjolnir Light Missile",
    "Stratios", "Imperial Navy 1600mm Steel Plates",
    "Centum C-Type Medium Armor Repairer", "Centii A-Type Multispectrum Coating",
    "Thukker Large Cap Battery", "Cargo Scanner II",
    "50MN Y-T8 Compact Microwarpdrive", "Omnidirectional Tracking Link II",
    "Zeugma Integrated Analyzer", "Sisters Core Probe Launcher",
    "Medium Explosive Armor Reinforcer I", "Medium Auxiliary Nano Pump II",
    "Hammerhead II", "Ogre II", "Warrior II", "Vespa EC-600", "Hornet EC-300",
    "Imperial Navy Curator", "'Integrated' Ogre", "Sisters Core Scanner Probe",
    "Tracking Speed Script", "Optimal Range Script",
    "Salvager I", "Tengu", "Procurer", "Mining Survey Chipset II", "Multispectrum Shield Hardener II",
    "Strip Miner I", "Medium EM Shield Reinforcer I", "Hornet I",
    "Tengu Core - Electronic Efficiency Gate", "Tengu Defensive - Amplification Node",
    "Tengu Defensive - Covert Reconfiguration",
    "Tengu Offensive - Accelerated Ejection Bay", "Tengu Offensive - Magnetic Infusion Basin",
    "Tengu Propulsion - Fuel Catalyst", "Loki Core - Immobility Drivers",
    "Heavy Missile Launcher II", "Medium Shield Extender II", "10MN Afterburner II",
    "Caldari Navy Ballistic Control System", "Large Shield Extender II",
    "Missile Guidance Computer II", "Heavy Assault Missile Launcher II",
    "Medium Core Defense Field Extender II", "Medium EM Shield Reinforcer II",
    "Tengu Core - Augmented Graviton Reactor", "Tengu Propulsion - Chassis Optimization",
    "Federation Navy 10MN Afterburner", "Large Shield Booster II",
    "Copasetic Compact Shield Boost Amplifier", "Medium Capacitor Booster II",
    "Compact Multispectrum Shield Hardener", "Medium Ancillary Current Router I",
    "Medium Warhead Rigor Catalyst II",
    "Loki", "Legion", "Proteus",
    "Loki Core - Augmented Nuclear Reactor", "Loki Defensive - Augmented Durability",
    "Loki Offensive - Launcher Efficiency Configuration",
    "Loki Propulsion - Intercalated Nanofibers",
    "Legion Core - Augmented Antimatter Reactor", "Legion Defensive - Augmented Plating",
    "Legion Offensive - Assault Optimization", "Legion Propulsion - Intercalated Nanofibers",
    "Proteus Core - Augmented Fusion Reactor", "Proteus Defensive - Augmented Plating",
    "Proteus Offensive - Drone Synthesis Projector",
    "Proteus Propulsion - Hyperspatial Optimization",
]
SKILLS = [
    "CPU Management", "Power Grid Management", "Mining Upgrades",
    "Shield Upgrades", "Weapon Upgrades", "Advanced Weapon Upgrades",
    "Mining", "Gunnery", "Missile Launcher Operation", "Mining Destroyer",
    "Covert Ops", "Caldari Frigate", "Cloaking", "Energy Grid Upgrades",
    "Caldari Strategic Cruiser", "Caldari Core Systems", "Caldari Defensive Systems",
    "Caldari Offensive Systems", "Caldari Propulsion Systems",
    *[f"{race} {part}" for race in ("Amarr", "Gallente", "Minmatar")
      for part in ("Strategic Cruiser", "Core Systems", "Defensive Systems",
                   "Offensive Systems", "Propulsion Systems")],
]
OUT = Path(__file__).resolve().parent / "fixtures" / "dogma.json"


def main():
    wanted = list(dict.fromkeys(ITEMS + SKILLS))  # ESI refuses repeats
    found = esi_post("/universe/ids/", wanted).get("inventory_types", [])
    ids = {r["name"].lower(): r["id"] for r in found}
    for name in wanted:
        if name.lower() not in ids:
            sys.exit(f"EVE doesn't know {name!r}")
    with tempfile.TemporaryDirectory() as tmp:
        data = GameData(Path(tmp) / "record.sqlite")
        data.preload(ids.values())
        attributes = set()
        for effect_id in {e for i in ids.values() for e in data.type(i)["effects"]}:
            for m in data.effect(effect_id)["modifiers"]:
                attributes |= {m["modified_attribute_id"], m["modifying_attribute_id"]}
        for attribute in attributes:
            data.attribute(attribute)
        rows = data.db.execute("SELECT kind, id, body FROM data").fetchall()
        data.db.close()
    out = {"ids": ids}
    for kind, record_id, body in rows:
        out.setdefault(kind, {})[str(record_id)] = json.loads(body)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(out, separators=(",", ":"), sort_keys=True))
    print(f"Wrote {OUT.name}: {len(ids)} items, {len(out['dogma_effects'])} "
          f"effects, {len(out['dogma_attributes'])} attributes.")


if __name__ == "__main__":
    main()
