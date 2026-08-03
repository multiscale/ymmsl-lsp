from pathlib import Path

from config import GENERATED_DIR, LAUNCHER_PATH, TEMPLATES_DIR


def main() -> None:
    if not LAUNCHER_PATH.exists():
        raise FileNotFoundError(f"Launcher script not found: {LAUNCHER_PATH}")

    if not TEMPLATES_DIR.is_dir():
        raise FileNotFoundError(f"Templates directory not found: {TEMPLATES_DIR}")

    GENERATED_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 50)
    print("Generating Editor Configurations")
    print("=" * 50)
    print(f"Launcher Path: {LAUNCHER_PATH}")
    print()

    templates = list(TEMPLATES_DIR.glob("*.template"))

    if not templates:
        raise RuntimeError(f"No template files found in {TEMPLATES_DIR}")

    for template in templates:
        output_file = GENERATED_DIR / template.stem

        text = template.read_text()
        text = text.replace(
            "{{LAUNCHER_PATH}}",
            str(LAUNCHER_PATH),
        )

        output_file.write_text(text)

        print(f"[✓] Generated: editors/generated/{output_file.name}")

    print()
    print("Generation complete!")
    print("Output saved to editors/generated/")
    print("=" * 50)


if __name__ == "__main__":
    main()
