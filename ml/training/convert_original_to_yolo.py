
from pathlib import Path
import xml.etree.ElementTree as ET


# ============================================================
# PATHS
# ============================================================

OLD_ANNOTATIONS = Path(
    r"C:\Users\L470\Music\steel-defect-intelligent-inspection\ml\datasets\raw\annotations"
)

IMAGE_DIR = Path("data/original/images")
LABEL_DIR = Path("data/original/labels")


# ============================================================
# CLASSES
# ============================================================

CLASSES = [
    "crazing",
    "inclusion",
    "patches",
    "pitted_surface",
    "rolled-in_scale",
    "scratches",
]

CLASS_MAP = {
    class_name: class_id
    for class_id, class_name in enumerate(CLASSES)
}


# ============================================================
# CREATE LABEL DIRECTORY
# ============================================================

LABEL_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# FIND XML FILES
# ============================================================

xml_files = list(OLD_ANNOTATIONS.glob("*.xml"))


# ============================================================
# COUNTERS
# ============================================================

converted = 0
missing_images = 0
unknown_classes = 0


# ============================================================
# CONVERT XML → YOLO
# ============================================================

for xml_file in xml_files:

    root = ET.parse(xml_file).getroot()

    filename = root.findtext("filename")

    if not filename:
        continue

    # --------------------------------------------------------
    # Find corresponding image
    # --------------------------------------------------------

    image_path = IMAGE_DIR / filename

    # Some XML files contain:
    # patches_104
    #
    # while the actual image is:
    # patches_104.jpg
    #
    # So try .jpg if the first path does not exist.

    if not image_path.exists():
        image_path = IMAGE_DIR / f"{filename}.jpg"

    if not image_path.exists():
        missing_images += 1
        continue

    # --------------------------------------------------------
    # Image dimensions
    # --------------------------------------------------------

    size = root.find("size")

    if size is None:
        continue

    image_width = int(size.findtext("width"))
    image_height = int(size.findtext("height"))

    yolo_lines = []

    # --------------------------------------------------------
    # Process objects
    # --------------------------------------------------------

    for obj in root.findall("object"):

        class_name = obj.findtext("name")

        if class_name not in CLASS_MAP:
            unknown_classes += 1
            continue

        bbox = obj.find("bndbox")

        if bbox is None:
            continue

        xmin = float(bbox.findtext("xmin"))
        ymin = float(bbox.findtext("ymin"))
        xmax = float(bbox.findtext("xmax"))
        ymax = float(bbox.findtext("ymax"))

        # ----------------------------------------------------
        # Convert Pascal VOC → YOLO format
        # ----------------------------------------------------

        center_x = ((xmin + xmax) / 2) / image_width
        center_y = ((ymin + ymax) / 2) / image_height

        width = (xmax - xmin) / image_width
        height = (ymax - ymin) / image_height

        class_id = CLASS_MAP[class_name]

        yolo_lines.append(
            f"{class_id} "
            f"{center_x:.6f} "
            f"{center_y:.6f} "
            f"{width:.6f} "
            f"{height:.6f}"
        )

    # --------------------------------------------------------
    # Create YOLO label file
    # --------------------------------------------------------

    label_path = LABEL_DIR / f"{Path(filename).stem}.txt"

    label_path.write_text(
        "\n".join(yolo_lines),
        encoding="utf-8"
    )

    converted += 1


# ============================================================
# FINAL REPORT
# ============================================================

print("=" * 55)
print("YOLO CONVERSION COMPLETE")
print("=" * 55)

print(f"XML files found:       {len(xml_files)}")
print(f"Labels converted:      {converted}")
print(f"Missing images:        {missing_images}")
print(f"Unknown classes:       {unknown_classes}")

image_count = len(list(IMAGE_DIR.glob("*")))
label_count = len(list(LABEL_DIR.glob("*.txt")))

print(f"Images available:      {image_count}")
print(f"Labels created:        {label_count}")

print("=" * 55)

print("\nClasses:")

for class_id, class_name in enumerate(CLASSES):
    print(f"{class_id}: {class_name}")

print("=" * 55)
