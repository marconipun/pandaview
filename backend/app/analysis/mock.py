"""Mock analysis provider: offline, free and repeatable, with the same contract as a real model.

Rooms: each photo is compared with the property's reference photos of each room (colour
histogram + a tiny downscaled image). The best match wins; confidence is how clearly it beat the
others. Without reference photos it can only guess, so it says so with a low confidence.

Findings: picked from a catalogue of typical issues per room type, chosen from the image's
fingerprint, so the same file always gives the same result (useful for demos and tests).
"""

import hashlib
import io
import math
import random

from PIL import Image

from app.analysis.types import Allocation, FindingDraft, RoomRef
from app.models import RoomKind, Severity

S = Severity
# (item/area, condition, severity, recommended action)
CATALOGUE: dict[RoomKind | None, list[tuple[str, str, Severity, str]]] = {
    RoomKind.kitchen: [
        ("Sink tap", "Tap drips steadily when fully closed", S.medium, "Replace the tap washer or cartridge (plumber)"),
        ("Extractor hood", "Grease build-up on the filter", S.low, "Clean or replace the extractor filter"),
        ("Worktop", "Burn mark and chipped edge beside the hob", S.medium, "Repair the worktop edge; note on inventory"),
        ("Oven door seal", "Seal perished and coming away", S.medium, "Replace the oven door seal"),
        ("Under-sink pipework", "Signs of a slow leak and swollen cupboard base", S.high, "Plumber to fix the leak; replace the base"),
        ("Sockets", "Socket above the worktop is loose in the wall", S.high, "Electrician to re-fix and test the socket"),
    ],
    RoomKind.bathroom: [
        ("Bath sealant", "Black mould along the sealant line", S.medium, "Remove and re-apply silicone sealant"),
        ("Extractor fan", "Fan not running; condensation on ceiling", S.high, "Electrician to repair or replace the fan"),
        ("Toilet cistern", "Cistern keeps running after flushing", S.medium, "Plumber to replace the fill valve"),
        ("Tiles", "Two cracked wall tiles near the shower", S.low, "Replace the cracked tiles and re-grout"),
        ("Shower screen", "Limescale build-up and stiff hinge", S.low, "Descale and adjust the hinge"),
    ],
    RoomKind.bedroom: [
        ("Window", "Condensation and black mould on the window reveal", S.medium, "Treat the mould; advise tenant on ventilation"),
        ("Carpet", "Stain near the bed, about 30 cm across", S.low, "Professional carpet clean"),
        ("Walls", "Scuffs and Blu-Tack marks on the paintwork", S.low, "Touch up the paintwork"),
        ("Wardrobe door", "Sliding door off its track", S.low, "Re-hang the door on its track"),
        ("Radiator", "Radiator cold at the top", S.medium, "Bleed the radiator; check the system pressure"),
    ],
    RoomKind.living: [
        ("Flooring", "Scratches across the wooden floor by the sofa", S.low, "Note on inventory; consider refinishing"),
        ("Walls", "Hairline crack above the door frame", S.medium, "Monitor; fill and repaint if it grows"),
        ("Light fitting", "Ceiling light flickers", S.medium, "Electrician to check the fitting and switch"),
        ("Window", "Window does not lock properly", S.high, "Repair or replace the lock mechanism"),
        ("Smoke alarm", "Smoke alarm missing from the ceiling mount", S.urgent, "Fit and test a smoke alarm before tenancy continues"),
    ],
    RoomKind.hallway: [
        ("Front door", "Draught around the door frame", S.low, "Replace the draught strip"),
        ("Smoke alarm", "Smoke alarm does not sound when tested", S.urgent, "Replace the smoke alarm battery or unit"),
        ("Stair carpet", "Worn and loose on the bottom stair", S.high, "Re-fix the carpet; trip hazard"),
    ],
    RoomKind.dining: [
        ("Walls", "Marks where furniture rubbed the paint", S.low, "Touch up the paintwork"),
        ("Light fitting", "Bulb holder cracked", S.medium, "Electrician to replace the fitting"),
    ],
    RoomKind.utility: [
        ("Washing machine hose", "Hose perished at the connector", S.high, "Replace the inlet hose"),
        ("Boiler", "Pressure gauge below 1 bar", S.medium, "Re-pressurise; book a boiler service"),
    ],
    RoomKind.exterior: [
        ("Fence", "Two fence panels leaning and loose", S.medium, "Re-fix or replace the panels"),
        ("Guttering", "Gutter overflowing; plants growing in it", S.medium, "Clear the gutters and downpipes"),
        ("Paving", "Uneven slabs by the path", S.high, "Re-lay the slabs; trip hazard"),
    ],
    None: [  # the property in general (outside, entrance)
        ("Brickwork", "Some mortar missing between bricks", S.low, "Repoint the affected area"),
        ("Windows (outside)", "Peeling paint on window frames", S.low, "Prepare and repaint the frames"),
        ("Bins area", "Bin store door broken", S.low, "Repair the bin store door"),
    ],
}
CATALOGUE[RoomKind.other] = CATALOGUE[RoomKind.living][:3]


def _features(image: bytes) -> tuple[list[float], list[float]]:
    """(normalised HSV histogram, tiny greyscale picture) of an image."""
    with Image.open(io.BytesIO(image)) as img:
        img = img.convert("RGB")
        hsv = img.resize((64, 48)).convert("HSV")
        hist = [0.0] * (8 * 4 * 4)
        for h, s, v in hsv.getdata():
            hist[(h * 8 // 256) * 16 + (s * 4 // 256) * 4 + (v * 4 // 256)] += 1
        total = sum(hist)
        tiny = [p / 255 for p in img.convert("L").resize((16, 12)).getdata()]
    return [x / total for x in hist], tiny


def _similarity(a: tuple[list[float], list[float]], b: tuple[list[float], list[float]]) -> float:
    hist = sum(min(x, y) for x, y in zip(a[0], b[0], strict=True))  # histogram intersection, 0..1
    layout = 1 - sum(abs(x - y) for x, y in zip(a[1], b[1], strict=True)) / len(a[1])
    return 0.6 * hist + 0.4 * layout


def _seed(image: bytes, salt: str = "") -> int:
    return int(hashlib.sha256(salt.encode() + image).hexdigest()[:16], 16)


class MockProvider:
    name = "mock"
    model = "mock-v1"
    prompt_version = "1"

    FINDING_CHANCE = 0.45
    TEMPERATURE = 0.03  # how sharply a better match turns into higher confidence

    def __init__(self) -> None:
        self._ref_features: dict[str, list[tuple[list[float], list[float]]]] = {}

    def _refs(self, room: RoomRef) -> list[tuple[list[float], list[float]]]:
        key = f"{room.id}:{room.reference_key}"
        if key not in self._ref_features:
            self._ref_features[key] = [_features(img) for img in room.reference_images]
        return self._ref_features[key]

    def allocate(self, image: bytes, rooms: list[RoomRef]) -> Allocation:
        candidates = [r for r in rooms if r.reference_images]
        real_rooms = [r for r in rooms if r.id is not None]
        if not candidates:
            # Nothing to compare with: a labelled guess, never confident.
            if not real_rooms:
                return Allocation(room_id=None, confidence=0.0)
            seed = _seed(image, "room")
            return Allocation(room_id=real_rooms[seed % len(real_rooms)].id, confidence=0.25 + (seed % 20) / 100)
        feats = _features(image)
        scores = [(max(_similarity(feats, ref) for ref in self._refs(r)), r) for r in candidates]
        scores.sort(key=lambda s: s[0], reverse=True)
        exps = [math.exp((s - scores[0][0]) / self.TEMPERATURE) for s, _ in scores]
        confidence = exps[0] / sum(exps)
        # A photo unlike every reference is a weak match even if it is the "best" one.
        confidence *= min(1.0, max(0.0, (scores[0][0] - 0.35) / 0.4))
        return Allocation(room_id=scores[0][1].id, confidence=round(max(0.05, min(0.99, confidence)), 2))

    def find_issues(self, image: bytes, room: RoomRef | None) -> list[FindingDraft]:
        rng = random.Random(_seed(image, f"issues:{room.kind.value if room else 'general'}"))
        if rng.random() > self.FINDING_CHANCE:
            return []
        options = CATALOGUE.get(room.kind if room and room.id is not None else None) or CATALOGUE[None]
        item, condition, severity, action = rng.choice(options)
        return [
            FindingDraft(
                item=item,
                condition=condition,
                severity=severity,
                recommended_action=action,
                confidence=round(rng.uniform(0.55, 0.92), 2),
            )
        ]
