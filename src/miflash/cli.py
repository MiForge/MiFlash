import argparse
from pathlib import Path

from miflash.system import console
from miflash.fastboot import get_fastboot
from miflash.rom import default_scan_root, find_roms, extract_rom
from miflash.flash import select_script, wait_for_device, run_flash_script


def prompt_rom_choice(candidates):
    for i, path in enumerate(candidates, start=1):
        console.print(f"\n [green]{i}[/green] - {path}")

    while True:
        choice = console.input("\nEnter your [green]choice[/green]: ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(candidates):
            return candidates[int(choice) - 1]
        console.print("\n[red]Invalid choice![/red]")


def run(path_argument):
    fastboot_path = get_fastboot()

    root = Path(path_argument) if path_argument else default_scan_root()
    if not root.exists():
        console.print(f"\n[red]✗ '{root}' does not exist[/red]\n")
        raise SystemExit(1)

    candidates = find_roms(root)
    if not candidates:
        console.print(f"\n[red]No ROMs found under '{root}'[/red]")
        console.print("\n   Please download or transfer a ROM there.\n")
        raise SystemExit(1)

    selected = prompt_rom_choice(candidates)
    rom_dir = extract_rom(selected) if selected.suffix == ".tgz" else selected

    script_path = select_script(rom_dir)

    console.print("\nEnsure you're in Fastboot mode\n")
    wait_for_device(fastboot_path)
    run_flash_script(script_path, fastboot_path)


def main():
    parser = argparse.ArgumentParser(prog="miflash", description="Flash Xiaomi fastboot ROMs")
    parser.add_argument(
        "path",
        nargs="?",
        help="folder to scan for ROMs (default: shared storage on Termux, current directory otherwise)",
    )
    args = parser.parse_args()

    try:
        run(args.path)
    except Exception as e:
        console.print(f"\n[red]✗ {e}[/red]\n")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
